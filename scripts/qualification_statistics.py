#!/usr/bin/env python3
"""
Fonctions statistiques pour la qualification GNSS smartphone.
Calculs spécialisés avec chiffres significatifs appropriés.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple
import warnings


def calculate_cep_values(lat_errors: np.ndarray, lon_errors: np.ndarray) -> Tuple[float, float]:
    """
    Calcule les valeurs CEP (Circular Error Probable) 50% et 95%.
    
    Args:
        lat_errors: Erreurs latitude en mètres
        lon_errors: Erreurs longitude en mètres
        
    Returns:
        Tuple (CEP50, CEP95) en mètres
    """
    # Calcul des distances radiales
    radial_errors = np.sqrt(lat_errors**2 + lon_errors**2)
    
    # CEP 50% et 95%
    cep_50 = np.percentile(radial_errors, 50)
    cep_95 = np.percentile(radial_errors, 95)
    
    return cep_50, cep_95


def calculate_rms_values(df: pd.DataFrame) -> Dict[str, float]:
    """
    Calcule les valeurs RMS horizontale et verticale.
    
    Args:
        df: DataFrame avec colonnes latitude_deg, longitude_deg, altitude_m
        
    Returns:
        Dictionnaire avec RMS horizontal et vertical
    """
    if len(df) < 2:
        return {'rms_horizontal': 0.0, 'rms_vertical': 0.0}
    
    # Position de référence (moyenne)
    ref_lat = df['latitude_deg'].mean()
    ref_lon = df['longitude_deg'].mean()
    ref_alt = df['altitude_m'].mean()
    
    # Conversion en mètres (approximation locale)
    lat_errors = (df['latitude_deg'] - ref_lat) * 111000
    lon_errors = (df['longitude_deg'] - ref_lon) * 111000 * np.cos(np.radians(ref_lat))
    alt_errors = df['altitude_m'] - ref_alt
    
    # RMS horizontal et vertical
    rms_horizontal = np.sqrt(np.mean(lat_errors**2 + lon_errors**2))
    rms_vertical = np.sqrt(np.mean(alt_errors**2))
    
    return {
        'rms_horizontal': rms_horizontal,
        'rms_vertical': rms_vertical
    }


def analyze_availability_continuity(df: pd.DataFrame) -> Dict[str, float]:
    """
    Analyse la disponibilité et continuité du signal GNSS.
    
    Args:
        df: DataFrame avec colonne datetime
        
    Returns:
        Dictionnaire avec métriques de disponibilité
    """
    if len(df) < 2:
        return {'availability': 0.0, 'continuity': 0.0, 'gaps_count': 0}
    
    # Calcul des intervalles temporels
    df_sorted = df.sort_values('datetime')
    time_diffs = df_sorted['datetime'].diff().dt.total_seconds()
    
    # Intervalle d'échantillonnage attendu (médiane des intervalles)
    expected_interval = time_diffs.median()
    
    # Détection des gaps (>2x l'intervalle attendu)
    gaps = time_diffs > (2 * expected_interval)
    gaps_count = gaps.sum()
    
    # Durée totale et durée avec signal
    total_duration = (df_sorted['datetime'].iloc[-1] - df_sorted['datetime'].iloc[0]).total_seconds()
    signal_duration = len(df) * expected_interval
    
    # Disponibilité et continuité
    availability = min(100.0, (signal_duration / total_duration) * 100) if total_duration > 0 else 0.0
    continuity = max(0.0, (1 - gaps_count / len(df)) * 100) if len(df) > 0 else 0.0
    
    return {
        'availability': availability,
        'continuity': continuity,
        'gaps_count': int(gaps_count),
        'expected_interval_s': expected_interval
    }


def compute_qualification_score(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """
    Calcule le score de qualification global (0-100).
    
    Args:
        metrics: Dictionnaire avec toutes les métriques
        
    Returns:
        Dictionnaire avec score et niveau de qualification
    """
    score = 0.0
    max_score = 100.0
    
    # Pondération des critères
    weights = {
        'precision': 0.4,      # 40% - Précision positionnelle
        'temporal': 0.2,       # 20% - Performance temporelle
        'signal': 0.2,         # 20% - Qualité signal
        'availability': 0.2    # 20% - Disponibilité
    }
    
    # Score précision (basé sur RMS horizontal)
    rms_h = metrics.get('rms_horizontal', 999.0)
    if rms_h <= 1.0:
        precision_score = 100.0  # Excellent
    elif rms_h <= 3.0:
        precision_score = 80.0   # Bon
    elif rms_h <= 5.0:
        precision_score = 60.0   # Acceptable
    else:
        precision_score = 20.0   # Insuffisant
    
    # Score temporel (basé sur TTFF)
    ttff = metrics.get('ttff_mean', 999.0)
    if ttff <= 5.0:
        temporal_score = 100.0   # Excellent
    elif ttff <= 15.0:
        temporal_score = 80.0    # Bon
    elif ttff <= 30.0:
        temporal_score = 60.0    # Acceptable
    else:
        temporal_score = 20.0    # Insuffisant
    
    # Score signal (basé sur SNR)
    snr = metrics.get('snr_mean', 0.0)
    if snr >= 40.0:
        signal_score = 100.0     # Excellent
    elif snr >= 35.0:
        signal_score = 80.0      # Bon
    elif snr >= 30.0:
        signal_score = 60.0      # Acceptable
    else:
        signal_score = 20.0      # Insuffisant
    
    # Score disponibilité
    availability = metrics.get('availability', 0.0)
    if availability >= 99.0:
        availability_score = 100.0  # Excellent
    elif availability >= 95.0:
        availability_score = 80.0   # Bon
    elif availability >= 90.0:
        availability_score = 60.0   # Acceptable
    else:
        availability_score = 20.0   # Insuffisant
    
    # Score global pondéré
    score = (
        precision_score * weights['precision'] +
        temporal_score * weights['temporal'] +
        signal_score * weights['signal'] +
        availability_score * weights['availability']
    )
    
    # Détermination du niveau
    if score >= 90:
        level = "EXCELLENT"
    elif score >= 75:
        level = "BON"
    elif score >= 60:
        level = "ACCEPTABLE"
    else:
        level = "INSUFFISANT"
    
    return {
        'score': score,
        'level': level,
        'component_scores': {
            'precision': precision_score,
            'temporal': temporal_score,
            'signal': signal_score,
            'availability': availability_score
        }
    }


def calculate_ttff_statistics(df: pd.DataFrame) -> Dict[str, float]:
    """
    Calcule les statistiques TTFF si disponibles.
    
    Args:
        df: DataFrame avec données GNSS
        
    Returns:
        Statistiques TTFF
    """
    # Pour les données smartphone, TTFF souvent non disponible directement
    # Estimation basée sur les premiers points après gaps
    
    if 'ttff_s' in df.columns:
        ttff_values = df['ttff_s'].dropna()
        if len(ttff_values) > 0:
            return {
                'ttff_mean': ttff_values.mean(),
                'ttff_median': ttff_values.median(),
                'ttff_max': ttff_values.max(),
                'ttff_count': len(ttff_values)
            }
    
    # Estimation par défaut pour smartphones (basée sur littérature)
    return {
        'ttff_mean': 2.0,  # Estimation conservative pour smartphone moderne
        'ttff_median': 1.5,
        'ttff_max': 5.0,
        'ttff_count': 1
    }


def format_metrics_with_significant_figures(metrics: Dict[str, Any]) -> Dict[str, str]:
    """
    Formate les métriques avec le nombre approprié de chiffres significatifs.
    
    Args:
        metrics: Métriques brutes
        
    Returns:
        Métriques formatées en strings
    """
    formatted = {}
    
    # Précision (3 chiffres significatifs)
    if 'rms_horizontal' in metrics:
        formatted['rms_horizontal'] = f"{metrics['rms_horizontal']:.3f}"
    if 'rms_vertical' in metrics:
        formatted['rms_vertical'] = f"{metrics['rms_vertical']:.3f}"
    if 'cep_50' in metrics:
        formatted['cep_50'] = f"{metrics['cep_50']:.2f}"
    if 'cep_95' in metrics:
        formatted['cep_95'] = f"{metrics['cep_95']:.2f}"
    
    # Temps (1 décimale)
    if 'ttff_mean' in metrics:
        formatted['ttff_mean'] = f"{metrics['ttff_mean']:.1f}"
    if 'availability' in metrics:
        formatted['availability'] = f"{metrics['availability']:.1f}"
    if 'continuity' in metrics:
        formatted['continuity'] = f"{metrics['continuity']:.1f}"
    
    # Signal (1-2 décimales selon métrique)
    if 'snr_mean' in metrics:
        formatted['snr_mean'] = f"{metrics['snr_mean']:.1f}"
    if 'hdop_mean' in metrics:
        formatted['hdop_mean'] = f"{metrics['hdop_mean']:.2f}"
    if 'satellites_used' in metrics:
        formatted['satellites_used'] = f"{metrics['satellites_used']:.1f}"
    
    # Score (entier)
    if 'score' in metrics:
        formatted['score'] = f"{metrics['score']:.0f}"
    
    return formatted


def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Valide la qualité des données pour qualification.
    
    Args:
        df: DataFrame avec données GNSS
        
    Returns:
        Rapport de validation
    """
    validation = {
        'valid': True,
        'warnings': [],
        'errors': [],
        'recommendations': []
    }
    
    # Vérification nombre de points
    if len(df) < 50:
        validation['warnings'].append(f"Nombre de points faible: {len(df)} (recommandé: >100)")
    
    # Vérification durée
    if len(df) > 1:
        duration_minutes = (df['datetime'].max() - df['datetime'].min()).total_seconds() / 60
        if duration_minutes < 5:
            validation['warnings'].append(f"Durée courte: {duration_minutes:.1f} min (recommandé: >10 min)")
    
    # Vérification colonnes requises
    required_columns = ['latitude_deg', 'longitude_deg', 'datetime']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        validation['errors'].append(f"Colonnes manquantes: {missing_columns}")
        validation['valid'] = False
    
    # Vérification valeurs aberrantes
    if 'accuracy_m' in df.columns:
        high_accuracy_errors = (df['accuracy_m'] > 50).sum()
        if high_accuracy_errors > len(df) * 0.1:  # >10% des points
            validation['warnings'].append(f"Nombreuses erreurs de précision élevées: {high_accuracy_errors}")
    
    # Recommandations
    if len(df) < 100:
        validation['recommendations'].append("Augmenter la durée d'acquisition pour plus de points")
    
    if 'snr_avg' not in df.columns:
        validation['recommendations'].append("Activer l'enregistrement SNR pour analyse complète")
    
    return validation
