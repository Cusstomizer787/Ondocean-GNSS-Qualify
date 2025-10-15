#!/usr/bin/env python3
"""
Extracteur de caractéristiques GNSS pour classification automatique des environnements.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
import warnings

from scripts.multipath_analyzer import detect_rapid_variations, analyze_periodic_oscillations, compute_snr_statistics
from scripts.agps_analyzer import analyze_agps_complete


class GNSSFeatureExtractor:
    """
    Extracteur de caractéristiques GNSS pour classification d'environnements.
    """
    
    def __init__(self):
        """Initialise l'extracteur de caractéristiques."""
        pass
    
    def extract_all_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait toutes les caractéristiques GNSS d'un DataFrame.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec toutes les caractéristiques extraites
        """
        if len(df) < 5:
            return {
                'error': 'insufficient_data',
                'num_points': len(df)
            }
        
        features = {}
        
        try:
            features['multipath'] = self.extract_multipath_features(df)
        except Exception as e:
            warnings.warn(f"Multipath feature extraction failed: {e}")
            features['multipath'] = {}
        
        try:
            features['snr'] = self.extract_snr_features(df)
        except Exception as e:
            warnings.warn(f"SNR feature extraction failed: {e}")
            features['snr'] = {}
        
        try:
            features['accuracy'] = self.extract_accuracy_features(df)
        except Exception as e:
            warnings.warn(f"Accuracy feature extraction failed: {e}")
            features['accuracy'] = {}
        
        try:
            features['agps'] = self.extract_agps_features(df)
        except Exception as e:
            warnings.warn(f"A-GPS feature extraction failed: {e}")
            features['agps'] = {}
        
        try:
            features['temporal'] = self.extract_temporal_features(df)
        except Exception as e:
            warnings.warn(f"Temporal feature extraction failed: {e}")
            features['temporal'] = {}
        
        return features
    
    def extract_multipath_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait les caractéristiques liées aux multitrajets.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec caractéristiques multitrajets
        """
        features = {}
        
        # Analyse des variations rapides
        rapid_analysis = detect_rapid_variations(df)
        features['severity_score'] = self._map_severity_to_score(
            rapid_analysis.get('multipath_severity', 'none')
        )
        features['position_jumps_percent'] = (
            rapid_analysis.get('num_position_jumps', 0) / len(df) * 100
        )
        
        # Analyse des oscillations périodiques
        oscillations = analyze_periodic_oscillations(df)
        features['oscillations_detected'] = oscillations.get('oscillations_detected', False)
        features['dominant_periods'] = oscillations.get('dominant_periods_seconds', [])
        
        # Signature réflexions eau (périodes 10-60s)
        features['water_reflection_signature'] = self._detect_water_reflection_periods(oscillations)
        
        # Signature réflexions métalliques
        features['metallic_reflection_signature'] = self._detect_metallic_reflections(df)
        
        # Variabilité position
        if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
            features['position_variability'] = self._compute_position_variability(df)
        
        return features
    
    def extract_snr_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait les caractéristiques liées au SNR.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec caractéristiques SNR
        """
        features = {}
        
        # Statistiques SNR de base
        snr_stats = compute_snr_statistics(df)
        features['avg_snr'] = snr_stats.get('avg_snr', 0)
        features['snr_variability_index'] = snr_stats.get('snr_variability_index', 0)
        features['low_snr_percentage'] = snr_stats.get('low_snr_percentage', 0)
        
        # Stabilité SNR
        features['snr_stability_score'] = self._compute_snr_stability(df)
        
        # Signature atténuation végétation
        features['attenuation_signature'] = self._detect_vegetation_attenuation(df)
        
        # Analyse distribution SNR
        if 'snr_avg' in df.columns and not df['snr_avg'].isna().all():
            snr_values = df['snr_avg'].dropna()
            if len(snr_values) > 0:
                features['snr_distribution'] = {
                    'mean': float(snr_values.mean()),
                    'std': float(snr_values.std()),
                    'min': float(snr_values.min()),
                    'max': float(snr_values.max()),
                    'percentile_25': float(snr_values.quantile(0.25)),
                    'percentile_75': float(snr_values.quantile(0.75))
                }
        
        return features
    
    def extract_accuracy_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait les caractéristiques liées à la précision.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec caractéristiques précision
        """
        features = {}
        
        if 'accuracy_m' in df.columns and not df['accuracy_m'].isna().all():
            accuracy_values = df['accuracy_m'].dropna()
            
            if len(accuracy_values) > 0:
                features['mean_error_m'] = float(accuracy_values.mean())
                features['std_error_m'] = float(accuracy_values.std())
                features['max_error_m'] = float(accuracy_values.max())
                features['min_error_m'] = float(accuracy_values.min())
                
                # Pourcentage de mesures précises (<5m)
                features['high_accuracy_percentage'] = (
                    (accuracy_values <= 5).sum() / len(accuracy_values) * 100
                )
                
                # Pourcentage de mesures imprécises (>15m)
                features['low_accuracy_percentage'] = (
                    (accuracy_values > 15).sum() / len(accuracy_values) * 100
                )
                
                # Stabilité de la précision
                features['accuracy_stability'] = self._compute_accuracy_stability(accuracy_values)
        
        # DOP (Dilution of Precision)
        features['dop_features'] = self._extract_dop_features(df)
        
        return features
    
    def extract_agps_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait les caractéristiques liées à l'A-GPS.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec caractéristiques A-GPS
        """
        features = {}
        
        try:
            agps_analysis = analyze_agps_complete(df)
            
            features['agps_detected'] = agps_analysis.get('agps_detected', False)
            features['ttff_fast'] = agps_analysis.get('ttff_seconds', 999) < 5
            features['initial_accuracy_good'] = agps_analysis.get('initial_accuracy_m', 999) < 30
            features['assistance_quality'] = agps_analysis.get('assistance_quality', 'unknown')
            
            # Signature urbaine (A-GPS + bonne assistance)
            features['urban_signature'] = (
                features['agps_detected'] and 
                features['assistance_quality'] in ['good', 'excellent']
            )
            
            # Amélioration de précision
            features['accuracy_improvement'] = agps_analysis.get('accuracy_improvement_percent', 0)
            
        except Exception as e:
            warnings.warn(f"A-GPS analysis failed: {e}")
            features = {
                'agps_detected': False,
                'ttff_fast': False,
                'initial_accuracy_good': False,
                'urban_signature': False
            }
        
        return features
    
    def extract_temporal_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait les caractéristiques temporelles.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec caractéristiques temporelles
        """
        features = {}
        
        if 'datetime' in df.columns:
            # Durée de mesure
            if len(df) > 1:
                duration = df['datetime'].max() - df['datetime'].min()
                features['duration_minutes'] = duration.total_seconds() / 60.0
            
            # Fréquence d'échantillonnage
            features['sampling_frequency'] = self._estimate_sampling_frequency(df)
            
            # Continuité temporelle
            features['temporal_continuity'] = self._assess_temporal_continuity(df)
        
        # Nombre de satellites
        if 'num_sats_used' in df.columns:
            sat_values = df['num_sats_used'].dropna()
            if len(sat_values) > 0:
                features['satellite_stats'] = {
                    'mean_sats': float(sat_values.mean()),
                    'min_sats': int(sat_values.min()),
                    'max_sats': int(sat_values.max()),
                    'sat_stability': float(sat_values.std())
                }
        
        return features
    
    def _map_severity_to_score(self, severity: str) -> float:
        """Convertit la sévérité multitrajet en score numérique."""
        severity_map = {
            'none': 0.0,
            'mild': 0.25,
            'moderate': 0.5,
            'severe': 1.0
        }
        return severity_map.get(severity, 0.0)
    
    def _detect_water_reflection_periods(self, oscillations: Dict) -> bool:
        """Détecte les signatures de réflexions sur l'eau."""
        if not oscillations.get('oscillations_detected', False):
            return False
        
        periods = oscillations.get('dominant_periods_seconds', [])
        water_periods = [p for p in periods if 10 <= p <= 60]
        
        return len(water_periods) > 0
    
    def _detect_metallic_reflections(self, df: pd.DataFrame) -> bool:
        """Détecte les signatures de réflexions métalliques."""
        # Réflexions métalliques = variations SNR rapides et importantes
        if 'snr_avg' not in df.columns or df['snr_avg'].isna().all():
            return False
        
        snr_values = df['snr_avg'].dropna()
        if len(snr_values) < 10:
            return False
        
        # Calcul variations rapides SNR
        snr_diff = snr_values.diff().abs()
        rapid_variations = (snr_diff > snr_values.std() * 2).sum()
        
        return rapid_variations > len(snr_values) * 0.1  # >10% variations rapides
    
    def _compute_position_variability(self, df: pd.DataFrame) -> float:
        """Calcule la variabilité de position."""
        lat_std = df['latitude_deg'].std()
        lon_std = df['longitude_deg'].std()
        
        # Convertir en mètres approximativement
        lat_var_m = lat_std * 111000  # 1 degré ≈ 111 km
        lon_var_m = lon_std * 111000 * np.cos(np.radians(df['latitude_deg'].mean()))
        
        return np.sqrt(lat_var_m**2 + lon_var_m**2)
    
    def _compute_snr_stability(self, df: pd.DataFrame) -> float:
        """Calcule un score de stabilité SNR (0-1)."""
        if 'snr_avg' not in df.columns or df['snr_avg'].isna().all():
            return 0.0
        
        snr_values = df['snr_avg'].dropna()
        if len(snr_values) < 5:
            return 0.0
        
        # Coefficient de variation inversé
        cv = snr_values.std() / snr_values.mean() if snr_values.mean() > 0 else 1
        stability = max(0, 1 - cv)
        
        return min(stability, 1.0)
    
    def _detect_vegetation_attenuation(self, df: pd.DataFrame) -> bool:
        """Détecte les signatures d'atténuation par végétation."""
        if 'snr_avg' not in df.columns or df['snr_avg'].isna().all():
            return False
        
        snr_values = df['snr_avg'].dropna()
        if len(snr_values) < 10:
            return False
        
        # Végétation = SNR globalement faible + variations graduelles
        low_snr = (snr_values < 35).sum() / len(snr_values) > 0.3
        gradual_variations = snr_values.rolling(window=5).std().mean() < snr_values.std() * 0.5
        
        return low_snr and gradual_variations
    
    def _compute_accuracy_stability(self, accuracy_values: pd.Series) -> float:
        """Calcule la stabilité de la précision."""
        if len(accuracy_values) < 5:
            return 0.0
        
        # Stabilité = inverse du coefficient de variation
        cv = accuracy_values.std() / accuracy_values.mean() if accuracy_values.mean() > 0 else 1
        stability = max(0, 1 - cv / 2)  # Normalisation
        
        return min(stability, 1.0)
    
    def _extract_dop_features(self, df: pd.DataFrame) -> Dict[str, float]:
        """Extrait les caractéristiques DOP."""
        dop_features = {}
        
        for dop_col in ['hdop', 'vdop']:
            if dop_col in df.columns and not df[dop_col].isna().all():
                dop_values = df[dop_col].dropna()
                if len(dop_values) > 0:
                    dop_features[f'{dop_col}_mean'] = float(dop_values.mean())
                    dop_features[f'{dop_col}_max'] = float(dop_values.max())
                    dop_features[f'{dop_col}_stability'] = self._compute_accuracy_stability(dop_values)
        
        return dop_features
    
    def _estimate_sampling_frequency(self, df: pd.DataFrame) -> float:
        """Estime la fréquence d'échantillonnage."""
        if 'datetime' not in df.columns or len(df) < 3:
            return 0.0
        
        time_diffs = df['datetime'].diff().dropna()
        if len(time_diffs) == 0:
            return 0.0
        
        median_interval = time_diffs.median().total_seconds()
        if median_interval > 0:
            return 1.0 / median_interval
        
        return 0.0
    
    def _assess_temporal_continuity(self, df: pd.DataFrame) -> float:
        """Évalue la continuité temporelle (0-1)."""
        if 'datetime' not in df.columns or len(df) < 3:
            return 0.0
        
        time_diffs = df['datetime'].diff().dropna()
        if len(time_diffs) == 0:
            return 0.0
        
        # Détection de gaps temporels
        median_interval = time_diffs.median()
        large_gaps = (time_diffs > median_interval * 3).sum()
        
        continuity = max(0, 1 - large_gaps / len(time_diffs))
        return continuity


def extract_feature_vector(df: pd.DataFrame) -> List[float]:
    """
    Extrait un vecteur de caractéristiques numériques pour ML.
    
    Args:
        df: DataFrame avec données GNSS
        
    Returns:
        Liste de valeurs numériques pour algorithmes ML
    """
    extractor = GNSSFeatureExtractor()
    features = extractor.extract_all_features(df)
    
    # Convertir en vecteur numérique
    vector = []
    
    # Caractéristiques multipath
    multipath = features.get('multipath', {})
    vector.extend([
        multipath.get('severity_score', 0),
        multipath.get('position_jumps_percent', 0),
        1.0 if multipath.get('oscillations_detected', False) else 0.0,
        1.0 if multipath.get('water_reflection_signature', False) else 0.0,
        multipath.get('position_variability', 0)
    ])
    
    # Caractéristiques SNR
    snr = features.get('snr', {})
    vector.extend([
        snr.get('avg_snr', 0),
        snr.get('snr_variability_index', 0),
        snr.get('low_snr_percentage', 0),
        snr.get('snr_stability_score', 0),
        1.0 if snr.get('attenuation_signature', False) else 0.0
    ])
    
    # Caractéristiques précision
    accuracy = features.get('accuracy', {})
    vector.extend([
        accuracy.get('mean_error_m', 0),
        accuracy.get('std_error_m', 0),
        accuracy.get('high_accuracy_percentage', 0),
        accuracy.get('accuracy_stability', 0)
    ])
    
    # Caractéristiques A-GPS
    agps = features.get('agps', {})
    vector.extend([
        1.0 if agps.get('agps_detected', False) else 0.0,
        1.0 if agps.get('ttff_fast', False) else 0.0,
        1.0 if agps.get('urban_signature', False) else 0.0
    ])
    
    # Caractéristiques temporelles
    temporal = features.get('temporal', {})
    satellite_stats = temporal.get('satellite_stats', {})
    vector.extend([
        temporal.get('duration_minutes', 0),
        temporal.get('sampling_frequency', 0),
        satellite_stats.get('mean_sats', 0),
        satellite_stats.get('sat_stability', 0)
    ])
    
    return vector
