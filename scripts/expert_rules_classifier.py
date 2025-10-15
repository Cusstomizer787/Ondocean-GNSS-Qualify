#!/usr/bin/env python3
"""
Classificateur basé sur des règles expertes pour les environnements GNSS.
Traite les cas évidents avec haute confiance.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional, List
from pathlib import Path
import yaml


class ExpertRulesClassifier:
    """
    Classificateur utilisant des règles expertes pour les cas évidents.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialise le classificateur avec les règles expertes.
        
        Args:
            config_path: Chemin vers la configuration des règles
        """
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self.rules = config.get('expert_rules', {})
        else:
            self.rules = self._get_default_rules()
    
    def _get_default_rules(self) -> Dict[str, Any]:
        """Règles expertes par défaut."""
        return {
            'ref_open_obvious': {
                'snr_min': 40.0,
                'hdop_max': 2.0,
                'multipath_max': 0.2,
                'accuracy_max': 5.0,
                'confidence': 0.95
            },
            'canopy_obvious': {
                'snr_max': 25.0,
                'signal_blockage_min': 0.6,
                'low_snr_percentage_min': 60.0,
                'confidence': 0.90
            },
            'plateau_obvious': {
                'altitude_min': 180.0,
                'snr_min': 35.0,
                'hdop_max': 2.5,
                'accuracy_max': 6.0,
                'confidence': 0.85
            },
            'port_metal_exclusions': {
                'no_metal_structures_radius': 500,  # mètres
                'oscillation_regularity_min': 0.7,
                'confidence_penalty': 0.5
            },
            'urban_canyon_obvious': {
                'multipath_min': 0.8,
                'position_jumps_min': 15.0,  # pourcentage
                'accuracy_min': 12.0,
                'hdop_min': 5.0,
                'confidence': 0.85
            }
        }
    
    def classify_obvious_cases(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
        """
        Classifie les cas évidents avec haute confiance.
        
        Args:
            df: DataFrame avec données GNSS
            lat: Latitude moyenne
            lon: Longitude moyenne
            
        Returns:
            Résultat de classification ou None si cas non évident
        """
        if len(df) < 10:
            return {
                'type': 'INSUFFICIENT_DATA',
                'confidence': 0.0,
                'method': 'expert_rules',
                'reason': 'Not enough data points'
            }
        
        # Calcul des métriques de base
        metrics = self._compute_basic_metrics(df)
        
        # Test des règles dans l'ordre de priorité
        
        # 1. REF_OPEN évident (conditions optimales)
        ref_result = self._test_ref_open_obvious(metrics)
        if ref_result:
            return ref_result
        
        # 2. CANOPY évident (forte atténuation)
        canopy_result = self._test_canopy_obvious(metrics)
        if canopy_result:
            return canopy_result
        
        # 3. PLATEAU_DRY évident (altitude + conditions bonnes)
        plateau_result = self._test_plateau_obvious(metrics, lat, lon)
        if plateau_result:
            return plateau_result
        
        # 4. URBAN_CANYON évident (multitrajets sévères)
        urban_canyon_result = self._test_urban_canyon_obvious(metrics)
        if urban_canyon_result:
            return urban_canyon_result
        
        # Aucun cas évident détecté
        return {
            'type': 'AMBIGUOUS',
            'confidence': 0.0,
            'method': 'expert_rules',
            'reason': 'No obvious pattern detected',
            'metrics': metrics
        }
    
    def exclude_port_metal_false_positives(self, df: pd.DataFrame, 
                                         classification: Dict[str, Any],
                                         geo_context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Applique les règles d'exclusion pour éviter les faux positifs PORT_METAL.
        
        Args:
            df: DataFrame avec données GNSS
            classification: Classification proposée
            geo_context: Contexte géographique
            
        Returns:
            Classification ajustée
        """
        if classification['type'] != 'PORT_METAL':
            return classification
        
        # Vérifier absence de structures métalliques
        if geo_context and not geo_context.get('metal_structures_nearby', True):
            classification['confidence'] *= self.rules['port_metal_exclusions']['confidence_penalty']
            classification['warning'] = 'No metal structures detected in area'
        
        # Vérifier régularité des oscillations
        metrics = self._compute_basic_metrics(df)
        oscillation_regularity = metrics.get('oscillation_regularity', 0.0)
        
        if oscillation_regularity < self.rules['port_metal_exclusions']['oscillation_regularity_min']:
            classification['confidence'] *= 0.7
            classification['warning'] = 'Oscillations not sufficiently regular for PORT_METAL'
        
        return classification
    
    def _compute_basic_metrics(self, df: pd.DataFrame) -> Dict[str, float]:
        """Calcule les métriques de base pour les règles expertes."""
        metrics = {}
        
        # SNR
        if 'snr_avg' in df.columns:
            metrics['snr_mean'] = df['snr_avg'].mean()
            metrics['snr_std'] = df['snr_avg'].std()
            metrics['low_snr_percentage'] = (df['snr_avg'] < 25).sum() / len(df) * 100
        else:
            metrics['snr_mean'] = 0.0
            metrics['snr_std'] = 0.0
            metrics['low_snr_percentage'] = 0.0
        
        # HDOP
        if 'hdop' in df.columns:
            metrics['hdop_mean'] = df['hdop'].mean()
            metrics['hdop_std'] = df['hdop'].std()
        else:
            metrics['hdop_mean'] = 999.0
            metrics['hdop_std'] = 0.0
        
        # Précision
        if 'accuracy_m' in df.columns:
            metrics['accuracy_mean'] = df['accuracy_m'].mean()
            metrics['accuracy_std'] = df['accuracy_m'].std()
        else:
            metrics['accuracy_mean'] = 999.0
            metrics['accuracy_std'] = 0.0
        
        # Altitude
        if 'altitude_m' in df.columns:
            metrics['altitude_mean'] = df['altitude_m'].mean()
            metrics['altitude_std'] = df['altitude_m'].std()
        else:
            metrics['altitude_mean'] = 0.0
            metrics['altitude_std'] = 0.0
        
        # Multitrajets (approximation basique)
        if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
            # Calcul variations de position
            lat_diff = df['latitude_deg'].diff().abs()
            lon_diff = df['longitude_deg'].diff().abs()
            
            # Conversion approximative en mètres
            lat_m = lat_diff * 111000
            lon_m = lon_diff * 111000 * np.cos(np.radians(df['latitude_deg'].mean()))
            
            position_changes = np.sqrt(lat_m**2 + lon_m**2)
            
            # Seuil pour détecter sauts de position (>10m)
            position_jumps = (position_changes > 10).sum()
            metrics['position_jumps_percentage'] = position_jumps / len(df) * 100
            
            # Estimation sévérité multitrajets
            metrics['multipath_severity'] = min(1.0, position_changes.std() / 10.0)
            
            # Détection oscillations (analyse spectrale simple)
            metrics['oscillation_regularity'] = self._detect_oscillation_regularity(position_changes)
        else:
            metrics['position_jumps_percentage'] = 0.0
            metrics['multipath_severity'] = 0.0
            metrics['oscillation_regularity'] = 0.0
        
        return metrics
    
    def _detect_oscillation_regularity(self, position_changes: pd.Series) -> float:
        """Détecte la régularité des oscillations (0=chaotique, 1=très régulier)."""
        try:
            # Analyse spectrale simple
            fft = np.fft.fft(position_changes.fillna(0).values)
            power = np.abs(fft)**2
            
            # Ratio du pic principal vs bruit de fond
            max_power = np.max(power[1:len(power)//2])  # Exclure DC
            mean_power = np.mean(power[1:len(power)//2])
            
            if mean_power > 0:
                regularity = min(1.0, max_power / (mean_power * 10))
            else:
                regularity = 0.0
            
            return regularity
        except:
            return 0.0
    
    def _test_ref_open_obvious(self, metrics: Dict[str, float]) -> Optional[Dict[str, Any]]:
        """Test pour REF_OPEN évident."""
        rules = self.rules['ref_open_obvious']
        
        conditions = [
            metrics['snr_mean'] >= rules['snr_min'],
            metrics['hdop_mean'] <= rules['hdop_max'],
            metrics['multipath_severity'] <= rules['multipath_max'],
            metrics['accuracy_mean'] <= rules['accuracy_max']
        ]
        
        if all(conditions):
            return {
                'type': 'REF_OPEN',
                'confidence': rules['confidence'],
                'method': 'expert_rules_obvious',
                'reason': 'Optimal GNSS conditions detected',
                'metrics_used': {
                    'snr_mean': metrics['snr_mean'],
                    'hdop_mean': metrics['hdop_mean'],
                    'multipath_severity': metrics['multipath_severity'],
                    'accuracy_mean': metrics['accuracy_mean']
                }
            }
        return None
    
    def _test_canopy_obvious(self, metrics: Dict[str, float]) -> Optional[Dict[str, Any]]:
        """Test pour CANOPY évident."""
        rules = self.rules['canopy_obvious']
        
        conditions = [
            metrics['snr_mean'] <= rules['snr_max'],
            metrics['low_snr_percentage'] >= rules['low_snr_percentage_min']
        ]
        
        if all(conditions):
            return {
                'type': 'CANOPY',
                'confidence': rules['confidence'],
                'method': 'expert_rules_obvious',
                'reason': 'Strong signal attenuation detected',
                'metrics_used': {
                    'snr_mean': metrics['snr_mean'],
                    'low_snr_percentage': metrics['low_snr_percentage']
                }
            }
        return None
    
    def _test_plateau_obvious(self, metrics: Dict[str, float], lat: float, lon: float) -> Optional[Dict[str, Any]]:
        """Test pour PLATEAU_DRY évident."""
        rules = self.rules['plateau_obvious']
        
        conditions = [
            metrics['altitude_mean'] >= rules['altitude_min'],
            metrics['snr_mean'] >= rules['snr_min'],
            metrics['hdop_mean'] <= rules['hdop_max'],
            metrics['accuracy_mean'] <= rules['accuracy_max']
        ]
        
        if all(conditions):
            return {
                'type': 'PLATEAU_DRY',
                'confidence': rules['confidence'],
                'method': 'expert_rules_obvious',
                'reason': 'High altitude with good GNSS conditions',
                'metrics_used': {
                    'altitude_mean': metrics['altitude_mean'],
                    'snr_mean': metrics['snr_mean'],
                    'hdop_mean': metrics['hdop_mean'],
                    'accuracy_mean': metrics['accuracy_mean']
                }
            }
        return None
    
    def _test_urban_canyon_obvious(self, metrics: Dict[str, float]) -> Optional[Dict[str, Any]]:
        """Test pour URBAN_CANYON évident."""
        rules = self.rules['urban_canyon_obvious']
        
        conditions = [
            metrics['multipath_severity'] >= rules['multipath_min'],
            metrics['position_jumps_percentage'] >= rules['position_jumps_min'],
            metrics['accuracy_mean'] >= rules['accuracy_min'],
            metrics['hdop_mean'] >= rules['hdop_min']
        ]
        
        if all(conditions):
            return {
                'type': 'URBAN_CANYON',
                'confidence': rules['confidence'],
                'method': 'expert_rules_obvious',
                'reason': 'Severe multipath and poor accuracy detected',
                'metrics_used': {
                    'multipath_severity': metrics['multipath_severity'],
                    'position_jumps_percentage': metrics['position_jumps_percentage'],
                    'accuracy_mean': metrics['accuracy_mean'],
                    'hdop_mean': metrics['hdop_mean']
                }
            }
        return None
