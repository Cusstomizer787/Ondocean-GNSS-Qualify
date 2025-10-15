#!/usr/bin/env python3
"""
Extracteur de caractéristiques GNSS avancées pour machine learning.
Génère des features sophistiquées pour améliorer la classification.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple
from scipy import signal, stats
import warnings


class AdvancedGNSSFeatureExtractor:
    """
    Extracteur de caractéristiques GNSS avancées pour ML.
    """
    
    def __init__(self):
        """Initialise l'extracteur."""
        pass
    
    def extract_all_features(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Extrait toutes les caractéristiques avancées.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec toutes les features
        """
        features = {}
        
        # Features temporelles
        features.update(self.extract_temporal_signatures(df))
        
        # Features de multitrajets
        features.update(self.extract_multipath_patterns(df))
        
        # Features SNR
        features.update(self.extract_snr_dynamics(df))
        
        # Features géométriques
        features.update(self.extract_geometric_features(df))
        
        # Features contextuelles
        features.update(self.extract_contextual_ratios(df))
        
        return features
    
    def extract_temporal_signatures(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Extrait les signatures temporelles (FFT, autocorrélation, périodicité).
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec features temporelles
        """
        features = {}
        
        if len(df) < 10:
            return self._get_default_temporal_features()
        
        # Analyse des variations de position
        if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
            # Calcul des déplacements
            lat_diff = df['latitude_deg'].diff().fillna(0) * 111000  # en mètres
            lon_diff = df['longitude_deg'].diff().fillna(0) * 111000 * np.cos(np.radians(df['latitude_deg'].mean()))
            
            position_changes = np.sqrt(lat_diff**2 + lon_diff**2)
            
            # Analyse spectrale (FFT)
            try:
                fft_result = np.fft.fft(position_changes.values)
                power_spectrum = np.abs(fft_result)**2
                freqs = np.fft.fftfreq(len(position_changes))
                
                # Pic dominant
                dominant_freq_idx = np.argmax(power_spectrum[1:len(power_spectrum)//2]) + 1
                features['dominant_frequency'] = abs(freqs[dominant_freq_idx])
                features['dominant_power'] = power_spectrum[dominant_freq_idx]
                
                # Ratio pic/bruit
                mean_power = np.mean(power_spectrum[1:len(power_spectrum)//2])
                features['peak_to_noise_ratio'] = features['dominant_power'] / (mean_power + 1e-10)
                
                # Entropie spectrale
                normalized_power = power_spectrum / (np.sum(power_spectrum) + 1e-10)
                features['spectral_entropy'] = -np.sum(normalized_power * np.log(normalized_power + 1e-10))
                
            except:
                features['dominant_frequency'] = 0.0
                features['dominant_power'] = 0.0
                features['peak_to_noise_ratio'] = 0.0
                features['spectral_entropy'] = 0.0
            
            # Autocorrélation
            try:
                autocorr = np.correlate(position_changes, position_changes, mode='full')
                autocorr = autocorr[autocorr.size // 2:]
                autocorr = autocorr / autocorr[0]  # Normalisation
                
                # Première valeur significative (>0.5)
                significant_lags = np.where(autocorr[1:] > 0.5)[0]
                features['first_significant_lag'] = significant_lags[0] + 1 if len(significant_lags) > 0 else 0
                
                # Décroissance autocorrélation
                features['autocorr_decay_rate'] = np.mean(np.diff(autocorr[:min(10, len(autocorr))]))
                
            except:
                features['first_significant_lag'] = 0.0
                features['autocorr_decay_rate'] = 0.0
            
            # Périodicité
            features['position_periodicity'] = self._detect_periodicity(position_changes)
            
        else:
            features.update(self._get_default_temporal_features())
        
        return features
    
    def extract_multipath_patterns(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Extrait les patterns de multitrajets (chaos vs régularité, entropie).
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec features multitrajets
        """
        features = {}
        
        if len(df) < 10:
            return self._get_default_multipath_features()
        
        # Variations de position
        if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
            lat_diff = df['latitude_deg'].diff().fillna(0) * 111000
            lon_diff = df['longitude_deg'].diff().fillna(0) * 111000 * np.cos(np.radians(df['latitude_deg'].mean()))
            position_changes = np.sqrt(lat_diff**2 + lon_diff**2)
            
            # Chaos vs régularité
            features['position_chaos_index'] = self._compute_chaos_index(position_changes)
            features['position_regularity_index'] = 1.0 - features['position_chaos_index']
            
            # Entropie des variations
            features['position_entropy'] = self._compute_entropy(position_changes)
            
            # Détection de patterns périodiques
            features['periodic_pattern_strength'] = self._detect_periodic_strength(position_changes)
            
            # Analyse des sauts
            jump_threshold = np.percentile(position_changes, 90)
            jumps = position_changes > jump_threshold
            features['jump_frequency'] = jumps.sum() / len(df)
            features['jump_clustering'] = self._compute_jump_clustering(jumps)
            
        else:
            features.update(self._get_default_multipath_features())
        
        # Variations SNR (si disponible)
        if 'snr_avg' in df.columns:
            snr_diff = df['snr_avg'].diff().fillna(0)
            features['snr_chaos_index'] = self._compute_chaos_index(snr_diff)
            features['snr_entropy'] = self._compute_entropy(df['snr_avg'])
        else:
            features['snr_chaos_index'] = 0.0
            features['snr_entropy'] = 0.0
        
        return features
    
    def extract_snr_dynamics(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Extrait les dynamiques SNR (variations, stabilité, tendances).
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec features SNR
        """
        features = {}
        
        if 'snr_avg' not in df.columns or len(df) < 10:
            return self._get_default_snr_features()
        
        snr = df['snr_avg'].dropna()
        
        # Statistiques de base
        features['snr_mean'] = snr.mean()
        features['snr_std'] = snr.std()
        features['snr_min'] = snr.min()
        features['snr_max'] = snr.max()
        features['snr_range'] = features['snr_max'] - features['snr_min']
        
        # Percentiles
        features['snr_p10'] = np.percentile(snr, 10)
        features['snr_p90'] = np.percentile(snr, 90)
        features['snr_iqr'] = np.percentile(snr, 75) - np.percentile(snr, 25)
        
        # Tendance temporelle
        if len(snr) > 5:
            x = np.arange(len(snr))
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, snr)
            features['snr_trend_slope'] = slope
            features['snr_trend_r2'] = r_value**2
        else:
            features['snr_trend_slope'] = 0.0
            features['snr_trend_r2'] = 0.0
        
        # Stabilité
        features['snr_coefficient_variation'] = features['snr_std'] / (features['snr_mean'] + 1e-10)
        
        # Détection d'atténuation
        features['attenuation_events'] = self._detect_attenuation_events(snr)
        
        # Variations haute fréquence
        snr_diff = snr.diff().dropna()
        features['snr_high_freq_variation'] = snr_diff.std()
        
        return features
    
    def extract_geometric_features(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Extrait les features géométriques (HDOP/VDOP ratios, stabilité satellites).
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec features géométriques
        """
        features = {}
        
        # HDOP
        if 'hdop' in df.columns:
            hdop = df['hdop'].dropna()
            features['hdop_mean'] = hdop.mean()
            features['hdop_std'] = hdop.std()
            features['hdop_stability'] = 1.0 / (1.0 + features['hdop_std'])
        else:
            features['hdop_mean'] = 999.0
            features['hdop_std'] = 0.0
            features['hdop_stability'] = 0.0
        
        # VDOP
        if 'vdop' in df.columns:
            vdop = df['vdop'].dropna()
            features['vdop_mean'] = vdop.mean()
            features['vdop_std'] = vdop.std()
            
            # Ratio VDOP/HDOP
            if 'hdop' in df.columns and features['hdop_mean'] > 0:
                features['vdop_hdop_ratio'] = features['vdop_mean'] / features['hdop_mean']
            else:
                features['vdop_hdop_ratio'] = 1.5  # Valeur typique
        else:
            features['vdop_mean'] = 999.0
            features['vdop_std'] = 0.0
            features['vdop_hdop_ratio'] = 1.5
        
        # Satellites
        if 'num_sats_used' in df.columns:
            sats_used = df['num_sats_used'].dropna()
            features['sats_used_mean'] = sats_used.mean()
            features['sats_used_std'] = sats_used.std()
            features['sats_used_stability'] = 1.0 / (1.0 + features['sats_used_std'])
        else:
            features['sats_used_mean'] = 0.0
            features['sats_used_std'] = 0.0
            features['sats_used_stability'] = 0.0
        
        if 'num_sats_in_view' in df.columns:
            sats_view = df['num_sats_in_view'].dropna()
            features['sats_view_mean'] = sats_view.mean()
            
            # Ratio utilisés/visibles
            if features['sats_view_mean'] > 0:
                features['sats_usage_ratio'] = features['sats_used_mean'] / features['sats_view_mean']
            else:
                features['sats_usage_ratio'] = 0.0
        else:
            features['sats_view_mean'] = 0.0
            features['sats_usage_ratio'] = 0.0
        
        return features
    
    def extract_contextual_ratios(self, df: pd.DataFrame) -> Dict[str, float]:
        """
        Extrait les ratios contextuels (SNR/HDOP, précision/satellites).
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Dictionnaire avec ratios contextuels
        """
        features = {}
        
        # Ratio SNR/HDOP
        if 'snr_avg' in df.columns and 'hdop' in df.columns:
            snr_mean = df['snr_avg'].mean()
            hdop_mean = df['hdop'].mean()
            if hdop_mean > 0:
                features['snr_hdop_ratio'] = snr_mean / hdop_mean
            else:
                features['snr_hdop_ratio'] = 0.0
        else:
            features['snr_hdop_ratio'] = 0.0
        
        # Ratio précision/satellites
        if 'accuracy_m' in df.columns and 'num_sats_used' in df.columns:
            accuracy_mean = df['accuracy_m'].mean()
            sats_mean = df['num_sats_used'].mean()
            if sats_mean > 0:
                features['accuracy_sats_ratio'] = accuracy_mean / sats_mean
            else:
                features['accuracy_sats_ratio'] = 999.0
        else:
            features['accuracy_sats_ratio'] = 999.0
        
        # Index de qualité globale
        if all(col in df.columns for col in ['snr_avg', 'hdop', 'accuracy_m']):
            snr_norm = np.clip(df['snr_avg'].mean() / 50.0, 0, 1)  # Normalisation SNR
            hdop_norm = np.clip(2.0 / (df['hdop'].mean() + 1e-10), 0, 1)  # Inverse HDOP
            acc_norm = np.clip(10.0 / (df['accuracy_m'].mean() + 1e-10), 0, 1)  # Inverse précision
            
            features['global_quality_index'] = (snr_norm + hdop_norm + acc_norm) / 3.0
        else:
            features['global_quality_index'] = 0.0
        
        return features
    
    def _detect_periodicity(self, signal_data: pd.Series) -> float:
        """Détecte la périodicité dans un signal (0=non périodique, 1=très périodique)."""
        try:
            # Autocorrélation
            autocorr = np.correlate(signal_data, signal_data, mode='full')
            autocorr = autocorr[autocorr.size // 2:]
            autocorr = autocorr / autocorr[0]
            
            # Recherche de pics
            peaks, _ = signal.find_peaks(autocorr[1:], height=0.3)
            
            if len(peaks) > 0:
                # Régularité des pics
                if len(peaks) > 1:
                    peak_intervals = np.diff(peaks)
                    interval_std = np.std(peak_intervals)
                    interval_mean = np.mean(peak_intervals)
                    regularity = 1.0 / (1.0 + interval_std / (interval_mean + 1e-10))
                else:
                    regularity = 0.5
                
                # Force du premier pic
                peak_strength = autocorr[peaks[0] + 1]
                
                return min(1.0, regularity * peak_strength)
            else:
                return 0.0
        except:
            return 0.0
    
    def _compute_chaos_index(self, signal_data: pd.Series) -> float:
        """Calcule un index de chaos (0=régulier, 1=chaotique)."""
        try:
            # Coefficient de variation
            cv = signal_data.std() / (signal_data.mean() + 1e-10)
            
            # Entropie approximative
            entropy = self._compute_entropy(signal_data)
            
            # Combinaison
            chaos_index = min(1.0, (cv + entropy) / 2.0)
            return chaos_index
        except:
            return 0.0
    
    def _compute_entropy(self, signal_data: pd.Series) -> float:
        """Calcule l'entropie d'un signal."""
        try:
            # Histogramme
            hist, _ = np.histogram(signal_data, bins=min(20, len(signal_data)//2))
            hist = hist / np.sum(hist)  # Normalisation
            
            # Entropie de Shannon
            entropy = -np.sum(hist * np.log(hist + 1e-10))
            return entropy / np.log(len(hist))  # Normalisation
        except:
            return 0.0
    
    def _detect_periodic_strength(self, signal_data: pd.Series) -> float:
        """Détecte la force des patterns périodiques."""
        try:
            # FFT
            fft_result = np.fft.fft(signal_data.values)
            power_spectrum = np.abs(fft_result)**2
            
            # Pic dominant vs moyenne
            max_power = np.max(power_spectrum[1:len(power_spectrum)//2])
            mean_power = np.mean(power_spectrum[1:len(power_spectrum)//2])
            
            if mean_power > 0:
                return min(1.0, max_power / (mean_power * 5))
            else:
                return 0.0
        except:
            return 0.0
    
    def _compute_jump_clustering(self, jumps: pd.Series) -> float:
        """Calcule le clustering des sauts de position."""
        try:
            if jumps.sum() < 2:
                return 0.0
            
            # Positions des sauts
            jump_positions = np.where(jumps)[0]
            
            # Distances entre sauts consécutifs
            distances = np.diff(jump_positions)
            
            # Index de clustering (distances courtes = clustering élevé)
            mean_distance = np.mean(distances)
            clustering = 1.0 / (1.0 + mean_distance / 10.0)
            
            return clustering
        except:
            return 0.0
    
    def _detect_attenuation_events(self, snr: pd.Series) -> float:
        """Détecte les événements d'atténuation du SNR."""
        try:
            # Seuil d'atténuation (chute >5 dB)
            snr_diff = snr.diff()
            attenuation_events = (snr_diff < -5).sum()
            
            return attenuation_events / len(snr)
        except:
            return 0.0
    
    def _get_default_temporal_features(self) -> Dict[str, float]:
        """Features temporelles par défaut."""
        return {
            'dominant_frequency': 0.0,
            'dominant_power': 0.0,
            'peak_to_noise_ratio': 0.0,
            'spectral_entropy': 0.0,
            'first_significant_lag': 0.0,
            'autocorr_decay_rate': 0.0,
            'position_periodicity': 0.0
        }
    
    def _get_default_multipath_features(self) -> Dict[str, float]:
        """Features multitrajets par défaut."""
        return {
            'position_chaos_index': 0.0,
            'position_regularity_index': 0.0,
            'position_entropy': 0.0,
            'periodic_pattern_strength': 0.0,
            'jump_frequency': 0.0,
            'jump_clustering': 0.0,
            'snr_chaos_index': 0.0,
            'snr_entropy': 0.0
        }
    
    def _get_default_snr_features(self) -> Dict[str, float]:
        """Features SNR par défaut."""
        return {
            'snr_mean': 0.0,
            'snr_std': 0.0,
            'snr_min': 0.0,
            'snr_max': 0.0,
            'snr_range': 0.0,
            'snr_p10': 0.0,
            'snr_p90': 0.0,
            'snr_iqr': 0.0,
            'snr_trend_slope': 0.0,
            'snr_trend_r2': 0.0,
            'snr_coefficient_variation': 0.0,
            'attenuation_events': 0.0,
            'snr_high_freq_variation': 0.0
        }
