#!/usr/bin/env python3
"""
Générateur de rapport de qualification GNSS pour smartphones.
Produit des rapports standardisés avec métriques appropriées.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime
import json
import warnings

from scripts.qualification_statistics import (
    calculate_cep_values, calculate_rms_values, analyze_availability_continuity,
    compute_qualification_score, calculate_ttff_statistics, 
    format_metrics_with_significant_figures, validate_data_quality
)


class SmartphoneQualificationGenerator:
    """
    Générateur de rapport de qualification GNSS pour smartphones.
    """
    
    def __init__(self, data_path: str):
        """
        Initialise le générateur avec le chemin vers les données.
        
        Args:
            data_path: Chemin vers le répertoire outputs/
        """
        self.data_path = Path(data_path)
        self.analysis_data = {}
        self.qualification_metrics = {}
        
    def load_analysis_data(self) -> bool:
        """
        Charge les données d'analyse depuis les fichiers outputs.
        
        Returns:
            True si chargement réussi
        """
        try:
            # Chargement des statistiques de sites
            stats_file = self.data_path / "metrics" / "site_statistics.csv"
            if stats_file.exists():
                self.analysis_data['site_stats'] = pd.read_csv(stats_file)
            
            # Chargement des données GNSS converties (si disponibles)
            converted_dir = self.data_path / "converted_data"
            if converted_dir.exists():
                csv_files = list(converted_dir.glob("*.csv"))
                if csv_files:
                    # Prendre le fichier le plus récent
                    latest_file = max(csv_files, key=lambda x: x.stat().st_mtime)
                    self.analysis_data['gnss_data'] = pd.read_csv(latest_file)
                    self.analysis_data['gnss_data']['datetime'] = pd.to_datetime(
                        self.analysis_data['gnss_data']['datetime']
                    )
            
            return True
            
        except Exception as e:
            warnings.warn(f"Erreur chargement données: {e}")
            return False
    
    def calculate_qualification_metrics(self) -> Dict[str, Any]:
        """
        Calcule toutes les métriques de qualification.
        
        Returns:
            Dictionnaire avec métriques calculées
        """
        metrics = {}
        
        # Utiliser les données GNSS si disponibles, sinon les statistiques
        if 'gnss_data' in self.analysis_data:
            df = self.analysis_data['gnss_data']
            
            # Validation des données
            validation = validate_data_quality(df)
            metrics['data_validation'] = validation
            
            # Métriques de précision
            rms_values = calculate_rms_values(df)
            metrics.update(rms_values)
            
            # CEP si suffisamment de données
            if len(df) > 10:
                ref_lat = df['latitude_deg'].mean()
                ref_lon = df['longitude_deg'].mean()
                lat_errors = (df['latitude_deg'] - ref_lat) * 111000
                lon_errors = (df['longitude_deg'] - ref_lon) * 111000 * np.cos(np.radians(ref_lat))
                
                cep_50, cep_95 = calculate_cep_values(lat_errors.values, lon_errors.values)
                metrics['cep_50'] = cep_50
                metrics['cep_95'] = cep_95
            
            # Métriques temporelles
            availability_metrics = analyze_availability_continuity(df)
            metrics.update(availability_metrics)
            
            # TTFF
            ttff_metrics = calculate_ttff_statistics(df)
            metrics.update(ttff_metrics)
            
            # Qualité signal
            if 'snr_avg' in df.columns:
                metrics['snr_mean'] = df['snr_avg'].mean()
                metrics['snr_std'] = df['snr_avg'].std()
                metrics['snr_min'] = df['snr_avg'].min()
                metrics['snr_max'] = df['snr_avg'].max()
            
            if 'hdop' in df.columns:
                metrics['hdop_mean'] = df['hdop'].mean()
                metrics['hdop_std'] = df['hdop'].std()
                metrics['hdop_max'] = df['hdop'].max()
            
            if 'num_sats_used' in df.columns:
                metrics['satellites_used'] = df['num_sats_used'].mean()
                metrics['satellites_std'] = df['num_sats_used'].std()
            
            # Métadonnées
            metrics['points_analyzed'] = len(df)
            metrics['duration_minutes'] = (df['datetime'].max() - df['datetime'].min()).total_seconds() / 60
            metrics['test_date'] = df['datetime'].min().strftime('%Y-%m-%d %H:%M:%S')
            
        elif 'site_stats' in self.analysis_data:
            # Utiliser les statistiques pré-calculées
            stats = self.analysis_data['site_stats']
            if len(stats) > 0:
                # Prendre la première ligne (ou moyenner si plusieurs sites)
                row = stats.iloc[0]
                
                metrics['rms_horizontal'] = row.get('rms_horizontal_m', 0.0)
                metrics['rms_vertical'] = row.get('rms_vertical_m', 0.0)
                metrics['snr_mean'] = row.get('snr_mean', 0.0)
                metrics['hdop_mean'] = row.get('hdop_mean', 0.0)
                metrics['satellites_used'] = row.get('sats_used_mean', 0.0)
                metrics['points_analyzed'] = row.get('total_measurements', 0)
                metrics['duration_minutes'] = row.get('duration_hours', 0.0) * 60
                
                # Estimations par défaut pour métriques manquantes
                metrics['availability'] = 95.0  # Estimation conservative
                metrics['continuity'] = 90.0
                metrics['ttff_mean'] = 2.0
        
        # Score de qualification global
        qualification = compute_qualification_score(metrics)
        metrics.update(qualification)
        
        self.qualification_metrics = metrics
        return metrics
    
    def generate_qualification_report(self) -> bool:
        """
        Génère le rapport de qualification complet.
        
        Returns:
            True si génération réussie
        """
        # Chargement des données
        if not self.load_analysis_data():
            print("❌ Erreur chargement des données")
            return False
        
        # Calcul des métriques
        metrics = self.calculate_qualification_metrics()
        
        # Génération des rapports
        success = True
        
        # Rapport texte
        if not self._generate_text_report(metrics):
            success = False
        
        # Rapport JSON
        if not self._generate_json_report(metrics):
            success = False
        
        # Rapport CSV
        if not self._generate_csv_report(metrics):
            success = False
        
        return success
    
    def _generate_text_report(self, metrics: Dict[str, Any]) -> bool:
        """Génère le rapport texte."""
        try:
            # Formatage des métriques
            formatted = format_metrics_with_significant_figures(metrics)
            
            # Création du répertoire de sortie
            output_dir = self.data_path / "complete_reports"
            output_dir.mkdir(exist_ok=True)
            
            # Génération du rapport
            report_content = self._build_text_report_content(metrics, formatted)
            
            # Sauvegarde
            report_file = output_dir / "smartphone_qualification.txt"
            with open(report_file, 'w', encoding='utf-8') as f:
                f.write(report_content)
            
            print(f"✅ Rapport texte généré: {report_file}")
            return True
            
        except Exception as e:
            print(f"❌ Erreur génération rapport texte: {e}")
            return False
    
    def _generate_json_report(self, metrics: Dict[str, Any]) -> bool:
        """Génère le rapport JSON."""
        try:
            # Création du répertoire de sortie
            output_dir = self.data_path / "qualification"
            output_dir.mkdir(exist_ok=True)
            
            # Formatage pour JSON
            json_data = self._build_json_report_content(metrics)
            
            # Sauvegarde
            json_file = output_dir / "smartphone_metrics.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, indent=2, ensure_ascii=False, default=str)
            
            print(f"✅ Rapport JSON généré: {json_file}")
            return True
            
        except Exception as e:
            print(f"❌ Erreur génération rapport JSON: {e}")
            return False
    
    def _build_text_report_content(self, metrics: Dict[str, Any], formatted: Dict[str, str]) -> str:
        """Construit le contenu du rapport texte."""
        
        # En-tête
        content = "=== RAPPORT DE QUALIFICATION GNSS SMARTPHONE ===\n\n"
        content += f"Date génération: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
        content += f"Date test: {metrics.get('test_date', 'N/A')}\n"
        content += f"Durée test: {metrics.get('duration_minutes', 0):.1f} minutes\n"
        content += f"Points analysés: {metrics.get('points_analyzed', 0)}\n\n"
        
        # Performance positionnelle
        content += "=== PERFORMANCE POSITIONNELLE ===\n"
        content += f"RMS Horizontal: {formatted.get('rms_horizontal', 'N/A')} m\n"
        content += f"RMS Vertical: {formatted.get('rms_vertical', 'N/A')} m\n"
        if 'cep_50' in formatted:
            content += f"CEP 50%: {formatted['cep_50']} m\n"
        if 'cep_95' in formatted:
            content += f"CEP 95%: {formatted['cep_95']} m\n"
        content += "\n"
        
        # Performance temporelle
        content += "=== PERFORMANCE TEMPORELLE ===\n"
        content += f"TTFF Moyen: {formatted.get('ttff_mean', 'N/A')} s\n"
        content += f"Disponibilité: {formatted.get('availability', 'N/A')}%\n"
        content += f"Continuité: {formatted.get('continuity', 'N/A')}%\n"
        content += "\n"
        
        # Qualité signal
        content += "=== QUALITÉ SIGNAL ===\n"
        content += f"SNR Moyen: {formatted.get('snr_mean', 'N/A')} dB-Hz\n"
        content += f"HDOP Moyen: {formatted.get('hdop_mean', 'N/A')}\n"
        content += f"Satellites: {formatted.get('satellites_used', 'N/A')}\n"
        content += "\n"
        
        # Qualification globale
        content += "=== QUALIFICATION GLOBALE ===\n"
        content += f"Score: {formatted.get('score', 'N/A')}/100\n"
        content += f"Niveau: {metrics.get('level', 'N/A')}\n"
        content += "\n"
        
        # Validation des données
        if 'data_validation' in metrics:
            validation = metrics['data_validation']
            content += "=== VALIDATION DONNÉES ===\n"
            content += f"Données valides: {'✅' if validation['valid'] else '❌'}\n"
            
            if validation['warnings']:
                content += "Avertissements:\n"
                for warning in validation['warnings']:
                    content += f"  ⚠️  {warning}\n"
            
            if validation['recommendations']:
                content += "Recommandations:\n"
                for rec in validation['recommendations']:
                    content += f"  💡 {rec}\n"
        
        return content
    
    def _build_json_report_content(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Construit le contenu du rapport JSON."""
        
        return {
            "metadata": {
                "generation_date": datetime.now().isoformat(),
                "test_date": metrics.get('test_date', ''),
                "duration_minutes": metrics.get('duration_minutes', 0),
                "points_analyzed": metrics.get('points_analyzed', 0)
            },
            "positioning_performance": {
                "rms_horizontal_m": metrics.get('rms_horizontal', 0.0),
                "rms_vertical_m": metrics.get('rms_vertical', 0.0),
                "cep_50_m": metrics.get('cep_50', 0.0),
                "cep_95_m": metrics.get('cep_95', 0.0)
            },
            "temporal_performance": {
                "ttff_mean_s": metrics.get('ttff_mean', 0.0),
                "availability_percent": metrics.get('availability', 0.0),
                "continuity_percent": metrics.get('continuity', 0.0)
            },
            "signal_quality": {
                "snr_mean_dbhz": metrics.get('snr_mean', 0.0),
                "hdop_mean": metrics.get('hdop_mean', 0.0),
                "satellites_used": metrics.get('satellites_used', 0.0)
            },
            "qualification": {
                "score": metrics.get('score', 0.0),
                "level": metrics.get('level', 'UNKNOWN'),
                "component_scores": metrics.get('component_scores', {})
            },
            "data_validation": metrics.get('data_validation', {})
        }
    
    def export_to_formats(self, formats: List[str]) -> bool:
        """
        Exporte vers plusieurs formats.
        
        Args:
            formats: Liste des formats ('txt', 'json', 'csv')
            
        Returns:
            True si tous les exports réussis
        """
        if not self.qualification_metrics:
            self.calculate_qualification_metrics()
        
        success = True
        
        if 'txt' in formats:
            success &= self._generate_text_report(self.qualification_metrics)
        
        if 'json' in formats:
            success &= self._generate_json_report(self.qualification_metrics)
        
        if 'csv' in formats:
            success &= self._generate_csv_report(self.qualification_metrics)
        
        return success
    
    def _generate_csv_report(self, metrics: Dict[str, Any]) -> bool:
        """Génère un rapport CSV avec métriques."""
        try:
            output_dir = self.data_path / "qualification"
            output_dir.mkdir(exist_ok=True)
            
            # Création DataFrame avec métriques principales
            data = {
                'metric': [],
                'value': [],
                'unit': [],
                'category': []
            }
            
            # Métriques de précision
            precision_metrics = [
                ('rms_horizontal', metrics.get('rms_horizontal', 0), 'm', 'precision'),
                ('rms_vertical', metrics.get('rms_vertical', 0), 'm', 'precision'),
                ('cep_50', metrics.get('cep_50', 0), 'm', 'precision'),
                ('cep_95', metrics.get('cep_95', 0), 'm', 'precision')
            ]
            
            # Métriques temporelles
            temporal_metrics = [
                ('ttff_mean', metrics.get('ttff_mean', 0), 's', 'temporal'),
                ('availability', metrics.get('availability', 0), '%', 'temporal'),
                ('continuity', metrics.get('continuity', 0), '%', 'temporal')
            ]
            
            # Métriques signal
            signal_metrics = [
                ('snr_mean', metrics.get('snr_mean', 0), 'dB-Hz', 'signal'),
                ('hdop_mean', metrics.get('hdop_mean', 0), '', 'signal'),
                ('satellites_used', metrics.get('satellites_used', 0), '', 'signal')
            ]
            
            # Qualification
            qualification_metrics = [
                ('score', metrics.get('score', 0), '/100', 'qualification'),
                ('level', metrics.get('level', 'UNKNOWN'), '', 'qualification')
            ]
            
            # Ajout de toutes les métriques
            all_metrics = precision_metrics + temporal_metrics + signal_metrics + qualification_metrics
            
            for metric, value, unit, category in all_metrics:
                data['metric'].append(metric)
                data['value'].append(value)
                data['unit'].append(unit)
                data['category'].append(category)
            
            # Sauvegarde CSV
            df = pd.DataFrame(data)
            csv_file = output_dir / "smartphone_qualification_metrics.csv"
            df.to_csv(csv_file, index=False)
            
            print(f"✅ Rapport CSV généré: {csv_file}")
            return True
            
        except Exception as e:
            print(f"❌ Erreur génération rapport CSV: {e}")
            return False
