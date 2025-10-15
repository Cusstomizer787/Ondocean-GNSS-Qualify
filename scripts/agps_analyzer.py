"""
A-GPS (Assisted GPS) analyzer module for GNSS campaign analysis.
Detects and analyzes A-GPS usage patterns in smartphone GNSS data.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
from datetime import timedelta

def detect_agps_usage(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Detect A-GPS usage patterns in GNSS data.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with A-GPS analysis results
    """
    results = {
        'agps_likely_used': False,
        'cold_start_detected': False,
        'ttff_seconds': None,  # Time To First Fix
        'initial_accuracy_m': None,
        'accuracy_improvement_rate': 0.0,
        'agps_indicators': [],
        'assistance_data_quality': 'unknown'
    }
    
    if len(df) < 3:
        return results
    
    df_sorted = df.sort_values('datetime').reset_index(drop=True)
    
    # Analyse du Time To First Fix (TTFF)
    first_timestamp = df_sorted['datetime'].iloc[0]
    first_accuracy = df_sorted['accuracy_m'].iloc[0]
    
    results['initial_accuracy_m'] = first_accuracy
    
    # Indicateur 1: TTFF rapide (< 10 secondes suggère A-GPS)
    if len(df_sorted) > 1:
        second_timestamp = df_sorted['datetime'].iloc[1]
        ttff = (second_timestamp - first_timestamp).total_seconds()
        results['ttff_seconds'] = ttff
        
        if ttff < 10:
            results['agps_likely_used'] = True
            results['agps_indicators'].append('fast_ttff')
        elif ttff > 30:
            results['cold_start_detected'] = True
            results['agps_indicators'].append('cold_start')
    
    # Indicateur 2: Précision initiale correcte (< 50m suggère A-GPS)
    if first_accuracy and first_accuracy < 50:
        results['agps_likely_used'] = True
        results['agps_indicators'].append('good_initial_accuracy')
    elif first_accuracy and first_accuracy > 100:
        results['agps_indicators'].append('poor_initial_accuracy')
    
    # Indicateur 3: Amélioration rapide de la précision
    if len(df_sorted) >= 5:
        first_5_accuracies = df_sorted['accuracy_m'].head(5).dropna()
        if len(first_5_accuracies) >= 3:
            initial_acc = first_5_accuracies.iloc[0]
            final_acc = first_5_accuracies.iloc[-1]
            
            if initial_acc > 0 and final_acc > 0:
                improvement_rate = (initial_acc - final_acc) / initial_acc * 100
                results['accuracy_improvement_rate'] = improvement_rate
                
                if improvement_rate > 30:  # >30% amélioration
                    results['agps_likely_used'] = True
                    results['agps_indicators'].append('rapid_accuracy_improvement')
    
    # Indicateur 4: Nombre de satellites utilisés dès le début
    if 'num_sats_used' in df_sorted.columns:
        initial_sats = df_sorted['num_sats_used'].iloc[0]
        if initial_sats >= 4:  # 4+ satellites dès le début
            results['agps_likely_used'] = True
            results['agps_indicators'].append('immediate_satellite_lock')
    
    # Évaluation qualité des données d'assistance
    if results['agps_likely_used']:
        if len(results['agps_indicators']) >= 3:
            results['assistance_data_quality'] = 'excellent'
        elif len(results['agps_indicators']) >= 2:
            results['assistance_data_quality'] = 'good'
        else:
            results['assistance_data_quality'] = 'basic'
    
    return results

def analyze_network_assistance_patterns(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze patterns indicating network-based assistance.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with network assistance analysis
    """
    results = {
        'network_assistance_detected': False,
        'assistance_type': 'unknown',  # cellular, wifi, hybrid
        'data_consistency': 'unknown',
        'ephemeris_assistance': False,
        'almanac_assistance': False,
        'time_assistance': False
    }
    
    if len(df) < 10:
        return results
    
    df_sorted = df.sort_values('datetime').reset_index(drop=True)
    
    # Pattern 1: Consistance temporelle (assistance temps)
    time_diffs = df_sorted['datetime'].diff().dt.total_seconds().dropna()
    if len(time_diffs) > 0:
        regular_intervals = (time_diffs.std() / time_diffs.mean()) < 0.1
        if regular_intervals:
            results['time_assistance'] = True
            results['network_assistance_detected'] = True
    
    # Pattern 2: Stabilité des coordonnées (assistance éphémérides)
    if 'latitude_deg' in df_sorted.columns and 'longitude_deg' in df_sorted.columns:
        lat_std = df_sorted['latitude_deg'].std()
        lon_std = df_sorted['longitude_deg'].std()
        
        # Conversion en mètres approximative
        lat_std_m = lat_std * 111000
        lon_std_m = lon_std * 111000 * np.cos(np.radians(df_sorted['latitude_deg'].mean()))
        
        position_stability = np.sqrt(lat_std_m**2 + lon_std_m**2)
        
        if position_stability < 5:  # Très stable dès le début
            results['ephemeris_assistance'] = True
            results['network_assistance_detected'] = True
    
    # Pattern 3: HDOP stable (assistance almanach)
    if 'hdop' in df_sorted.columns:
        hdop_values = df_sorted['hdop'].dropna()
        if len(hdop_values) > 5:
            hdop_stability = hdop_values.std() / hdop_values.mean() if hdop_values.mean() > 0 else 1
            if hdop_stability < 0.2:  # HDOP très stable
                results['almanac_assistance'] = True
                results['network_assistance_detected'] = True
    
    # Détermination du type d'assistance
    assistance_count = sum([
        results['time_assistance'],
        results['ephemeris_assistance'], 
        results['almanac_assistance']
    ])
    
    if assistance_count >= 3:
        results['assistance_type'] = 'hybrid'  # Cellulaire + WiFi
        results['data_consistency'] = 'excellent'
    elif assistance_count >= 2:
        results['assistance_type'] = 'cellular'
        results['data_consistency'] = 'good'
    elif assistance_count >= 1:
        results['assistance_type'] = 'basic'
        results['data_consistency'] = 'fair'
    
    return results

def compare_agps_vs_standalone(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Compare A-GPS performance vs theoretical standalone GPS.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with performance comparison
    """
    results = {
        'agps_performance_gain': 0.0,
        'ttff_improvement_seconds': 0.0,
        'accuracy_improvement_percent': 0.0,
        'satellite_acquisition_speed': 'unknown',
        'overall_benefit': 'unknown'
    }
    
    agps_analysis = detect_agps_usage(df)
    
    if not agps_analysis['agps_likely_used']:
        return results
    
    # Estimation des gains A-GPS
    actual_ttff = agps_analysis.get('ttff_seconds', 30)
    estimated_standalone_ttff = 45  # TTFF typique sans A-GPS
    
    if actual_ttff:
        ttff_improvement = estimated_standalone_ttff - actual_ttff
        results['ttff_improvement_seconds'] = max(0, ttff_improvement)
    
    # Gain de précision estimé
    initial_accuracy = agps_analysis.get('initial_accuracy_m', 100)
    estimated_standalone_accuracy = initial_accuracy * 1.5  # 50% moins précis sans A-GPS
    
    accuracy_gain = (estimated_standalone_accuracy - initial_accuracy) / estimated_standalone_accuracy * 100
    results['accuracy_improvement_percent'] = max(0, accuracy_gain)
    
    # Vitesse d'acquisition satellites
    if 'num_sats_used' in df.columns:
        initial_sats = df['num_sats_used'].iloc[0] if len(df) > 0 else 0
        if initial_sats >= 6:
            results['satellite_acquisition_speed'] = 'excellent'
        elif initial_sats >= 4:
            results['satellite_acquisition_speed'] = 'good'
        else:
            results['satellite_acquisition_speed'] = 'fair'
    
    # Évaluation globale du bénéfice
    performance_score = 0
    if results['ttff_improvement_seconds'] > 20:
        performance_score += 2
    elif results['ttff_improvement_seconds'] > 10:
        performance_score += 1
    
    if results['accuracy_improvement_percent'] > 30:
        performance_score += 2
    elif results['accuracy_improvement_percent'] > 15:
        performance_score += 1
    
    if results['satellite_acquisition_speed'] in ['excellent', 'good']:
        performance_score += 1
    
    if performance_score >= 4:
        results['overall_benefit'] = 'high'
    elif performance_score >= 2:
        results['overall_benefit'] = 'moderate'
    else:
        results['overall_benefit'] = 'low'
    
    results['agps_performance_gain'] = performance_score / 5 * 100  # Score sur 100
    
    return results

def generate_agps_recommendations(analysis_results: Dict[str, Any]) -> List[str]:
    """
    Generate recommendations based on A-GPS analysis.
    
    Args:
        analysis_results: Combined A-GPS analysis results
        
    Returns:
        List of recommendation strings
    """
    recommendations = []
    
    agps_detected = analysis_results.get('agps_likely_used', False)
    
    if agps_detected:
        recommendations.append("A-GPS détecté et actif - Performance optimale")
        
        quality = analysis_results.get('assistance_data_quality', 'unknown')
        if quality == 'excellent':
            recommendations.append("Qualité des données d'assistance excellente")
        elif quality == 'good':
            recommendations.append("Qualité des données d'assistance correcte")
        else:
            recommendations.append("Données d'assistance basiques - Amélioration possible")
        
        # Recommandations spécifiques
        indicators = analysis_results.get('agps_indicators', [])
        
        if 'fast_ttff' in indicators:
            recommendations.append("TTFF rapide confirmé - Réseau cellulaire optimal")
        
        if 'rapid_accuracy_improvement' in indicators:
            recommendations.append("Convergence rapide - Éphémérides à jour")
        
        if 'immediate_satellite_lock' in indicators:
            recommendations.append("Acquisition satellite immédiate - Almanach efficace")
    
    else:
        recommendations.append("A-GPS non détecté - Mode standalone probable")
        recommendations.append("Vérifier connectivité réseau pour améliorer performance")
        
        if analysis_results.get('cold_start_detected', False):
            recommendations.append("Démarrage à froid détecté - Attendre acquisition complète")
    
    # Recommandations réseau
    network_analysis = analysis_results.get('network_assistance', {})
    if network_analysis.get('network_assistance_detected', False):
        assist_type = network_analysis.get('assistance_type', 'unknown')
        recommendations.append(f"Assistance réseau {assist_type} active")
        
        if assist_type == 'hybrid':
            recommendations.append("Configuration optimale - Cellulaire + WiFi")
        elif assist_type == 'cellular':
            recommendations.append("Assistance cellulaire uniquement - Acceptable")
        else:
            recommendations.append("Assistance limitée - Vérifier paramètres réseau")
    
    # Recommandations performance
    performance = analysis_results.get('performance_comparison', {})
    benefit = performance.get('overall_benefit', 'unknown')
    
    if benefit == 'high':
        recommendations.append("Bénéfice A-GPS élevé - Configuration recommandée")
    elif benefit == 'moderate':
        recommendations.append("Bénéfice A-GPS modéré - Optimisation possible")
    else:
        recommendations.append("Bénéfice A-GPS limité - Vérifier configuration")
    
    return recommendations

def analyze_agps_complete(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Perform complete A-GPS analysis.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Complete A-GPS analysis results
    """
    # Analyses individuelles
    agps_usage = detect_agps_usage(df)
    network_assistance = analyze_network_assistance_patterns(df)
    performance_comparison = compare_agps_vs_standalone(df)
    
    # Résultats combinés
    complete_results = {
        **agps_usage,
        'network_assistance': network_assistance,
        'performance_comparison': performance_comparison
    }
    
    # Génération des recommandations
    complete_results['recommendations'] = generate_agps_recommendations(complete_results)
    
    return complete_results
