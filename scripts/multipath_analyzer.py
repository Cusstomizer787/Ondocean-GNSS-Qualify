"""
Multipath analyzer module for GNSS campaign analysis.
Detects and analyzes multipath effects including rapid variations and periodic oscillations.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List
from scipy import signal
from scipy.fft import fft, fftfreq
import warnings

def detect_rapid_variations(df: pd.DataFrame, threshold_sigma: float = 2.0) -> Dict[str, Any]:
    """
    Detect rapid variations in GNSS measurements indicating multipath effects.
    
    Args:
        df: DataFrame with GNSS measurements
        threshold_sigma: Threshold in standard deviations for detecting jumps
        
    Returns:
        Dictionary with rapid variation analysis results
    """
    results = {
        'rapid_jumps_detected': False,
        'num_position_jumps': 0,
        'num_accuracy_jumps': 0,
        'max_jump_distance_m': 0.0,
        'jump_timestamps': [],
        'multipath_severity': 'none'
    }
    
    if len(df) < 10:
        return results
    
    df_clean = df.dropna().copy()
    if len(df_clean) < 10:
        return results
    
    # Analyze position jumps
    if 'latitude_deg' in df_clean.columns and 'longitude_deg' in df_clean.columns:
        # Calculate consecutive position differences
        lat_diff = df_clean['latitude_deg'].diff() * 111000  # Convert to meters
        lon_diff = df_clean['longitude_deg'].diff() * 111000 * np.cos(np.radians(df_clean['latitude_deg'].mean()))
        
        position_jumps = np.sqrt(lat_diff**2 + lon_diff**2)
        
        # Detect jumps beyond threshold
        jump_threshold = position_jumps.std() * threshold_sigma
        significant_jumps = position_jumps > jump_threshold
        
        results['num_position_jumps'] = significant_jumps.sum()
        results['max_jump_distance_m'] = position_jumps.max() if len(position_jumps) > 0 else 0.0
        
        if results['num_position_jumps'] > 0:
            results['rapid_jumps_detected'] = True
            
            # Record jump timestamps
            if 'datetime' in df_clean.columns:
                jump_times = df_clean[significant_jumps]['datetime'].tolist()
                results['jump_timestamps'] = jump_times
    
    # Analyze accuracy jumps
    if 'accuracy_m' in df_clean.columns:
        accuracy_diff = df_clean['accuracy_m'].diff().abs()
        accuracy_threshold = accuracy_diff.std() * threshold_sigma
        accuracy_jumps = accuracy_diff > accuracy_threshold
        
        results['num_accuracy_jumps'] = accuracy_jumps.sum()
    
    # Classify multipath severity
    total_jumps = results['num_position_jumps'] + results['num_accuracy_jumps']
    jump_rate = total_jumps / len(df_clean) * 100  # Percentage of measurements with jumps
    
    if jump_rate > 10:
        results['multipath_severity'] = 'severe'
    elif jump_rate > 5:
        results['multipath_severity'] = 'moderate'
    elif jump_rate > 1:
        results['multipath_severity'] = 'mild'
    
    return results

def analyze_periodic_oscillations(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze periodic oscillations in GNSS data that may indicate multipath.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with oscillation analysis results
    """
    results = {
        'oscillations_detected': False,
        'dominant_periods_seconds': [],
        'oscillation_amplitude_m': 0.0,
        'spectral_peaks': [],
        'multipath_frequency_signature': False
    }
    
    if len(df) < 60:  # Need sufficient data for frequency analysis
        return results
    
    df_clean = df.dropna().copy()
    if len(df_clean) < 60:
        return results
    
    # Analyze position oscillations
    if 'latitude_deg' in df_clean.columns and 'longitude_deg' in df_clean.columns:
        # Calculate distance from running mean (detrend)
        window_size = min(30, len(df_clean) // 4)
        
        lat_detrended = df_clean['latitude_deg'] - df_clean['latitude_deg'].rolling(window=window_size, center=True).mean()
        lon_detrended = df_clean['longitude_deg'] - df_clean['longitude_deg'].rolling(window=window_size, center=True).mean()
        
        # Convert to meters
        lat_m = lat_detrended * 111000
        lon_m = lon_detrended * 111000 * np.cos(np.radians(df_clean['latitude_deg'].mean()))
        
        # Calculate radial distance from trend
        radial_distance = np.sqrt(lat_m**2 + lon_m**2)
        radial_distance = radial_distance.dropna()
        
        if len(radial_distance) > 30:
            results['oscillation_amplitude_m'] = radial_distance.std()
            
            # Frequency analysis
            try:
                # Assume 1 Hz sampling rate (adjust if known)
                sampling_rate = 1.0
                
                # Remove DC component and apply window
                signal_windowed = signal.windows.hann(len(radial_distance)) * (radial_distance - radial_distance.mean())
                
                # FFT analysis
                fft_values = fft(signal_windowed)
                frequencies = fftfreq(len(signal_windowed), 1/sampling_rate)
                
                # Power spectral density
                psd = np.abs(fft_values)**2
                
                # Find peaks in positive frequencies only
                positive_freq_mask = frequencies > 0
                pos_frequencies = frequencies[positive_freq_mask]
                pos_psd = psd[positive_freq_mask]
                
                # Find spectral peaks
                peak_indices, peak_properties = signal.find_peaks(pos_psd, height=np.max(pos_psd) * 0.1)
                
                if len(peak_indices) > 0:
                    results['oscillations_detected'] = True
                    
                    # Convert frequencies to periods
                    peak_frequencies = pos_frequencies[peak_indices]
                    peak_periods = 1.0 / peak_frequencies
                    
                    results['dominant_periods_seconds'] = peak_periods.tolist()
                    
                    # Store spectral peak information
                    for i, (freq, period) in enumerate(zip(peak_frequencies, peak_periods)):
                        results['spectral_peaks'].append({
                            'frequency_hz': freq,
                            'period_seconds': period,
                            'power': pos_psd[peak_indices[i]]
                        })
                    
                    # Check for typical multipath frequencies (0.01-1 Hz)
                    multipath_freq_range = (peak_frequencies >= 0.01) & (peak_frequencies <= 1.0)
                    if np.any(multipath_freq_range):
                        results['multipath_frequency_signature'] = True
                        
            except Exception as e:
                warnings.warn(f"Frequency analysis failed: {str(e)}")
    
    return results

def compute_snr_statistics(df: pd.DataFrame) -> Dict[str, float]:
    """
    Compute SNR statistics to assess multipath effects.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with SNR statistics
    """
    results = {
        'snr_mean': 0.0,
        'snr_std': 0.0,
        'snr_min': 0.0,
        'snr_max': 0.0,
        'snr_range': 0.0,
        'snr_variability_index': 0.0,
        'low_snr_percentage': 0.0
    }
    
    if 'snr_avg' not in df.columns:
        return results
    
    snr_data = df['snr_avg'].dropna()
    if len(snr_data) == 0:
        return results
    
    results['snr_mean'] = snr_data.mean()
    results['snr_std'] = snr_data.std()
    results['snr_min'] = snr_data.min()
    results['snr_max'] = snr_data.max()
    results['snr_range'] = results['snr_max'] - results['snr_min']
    
    # Variability index (coefficient of variation)
    if results['snr_mean'] > 0:
        results['snr_variability_index'] = results['snr_std'] / results['snr_mean']
    
    # Percentage of measurements with low SNR (<30 dB-Hz)
    low_snr_count = (snr_data < 30).sum()
    results['low_snr_percentage'] = (low_snr_count / len(snr_data)) * 100
    
    return results

def detect_environment_specific_multipath(df: pd.DataFrame, env_type: str) -> Dict[str, Any]:
    """
    Detect multipath patterns specific to different environments.
    
    Args:
        df: DataFrame with GNSS measurements
        env_type: Environment type (REF_OPEN, PORT_METAL, etc.)
        
    Returns:
        Dictionary with environment-specific multipath analysis
    """
    results = {
        'environment': env_type,
        'expected_multipath_level': 'unknown',
        'observed_multipath_level': 'unknown',
        'environment_match': True,
        'specific_patterns': []
    }
    
    # Set expected multipath levels by environment
    expected_levels = {
        'REF_OPEN': 'low',
        'PORT_METAL': 'high',
        'URBAN_MED': 'moderate',
        'URBAN_CANYON': 'high',
        'CANOPY': 'moderate',
        'PLATEAU_DRY': 'low'
    }
    
    results['expected_multipath_level'] = expected_levels.get(env_type, 'unknown')
    
    # Analyze rapid variations
    rapid_analysis = detect_rapid_variations(df)
    multipath_severity = rapid_analysis['multipath_severity']
    
    # Map severity to levels
    severity_to_level = {
        'none': 'low',
        'mild': 'low',
        'moderate': 'moderate',
        'severe': 'high'
    }
    
    results['observed_multipath_level'] = severity_to_level.get(multipath_severity, 'unknown')
    
    # Check if observed matches expected
    expected = results['expected_multipath_level']
    observed = results['observed_multipath_level']
    
    level_order = {'low': 0, 'moderate': 1, 'high': 2}
    if expected in level_order and observed in level_order:
        # Allow one level difference
        results['environment_match'] = abs(level_order[expected] - level_order[observed]) <= 1
    
    # Environment-specific pattern detection
    if env_type == 'PORT_METAL':
        # Look for water reflection patterns (periodic oscillations)
        osc_analysis = analyze_periodic_oscillations(df)
        if osc_analysis['oscillations_detected']:
            # Check for typical water reflection periods (10-60 seconds)
            water_periods = [p for p in osc_analysis['dominant_periods_seconds'] if 10 <= p <= 60]
            if water_periods:
                results['specific_patterns'].append('water_reflection_detected')
        
        # Check for metallic structure reflections (rapid SNR variations)
        snr_stats = compute_snr_statistics(df)
        if snr_stats['snr_variability_index'] > 0.3:
            results['specific_patterns'].append('metallic_reflection_detected')
    
    elif env_type == 'URBAN_CANYON':
        # Look for building reflection patterns
        rapid_analysis = detect_rapid_variations(df, threshold_sigma=1.5)  # Lower threshold for urban
        if rapid_analysis['num_position_jumps'] > len(df) * 0.05:  # >5% of measurements
            results['specific_patterns'].append('building_reflection_detected')
    
    elif env_type == 'CANOPY':
        # Look for vegetation scattering patterns
        snr_stats = compute_snr_statistics(df)
        if snr_stats['low_snr_percentage'] > 30:  # >30% low SNR measurements
            results['specific_patterns'].append('vegetation_attenuation_detected')
    
    return results

def generate_multipath_recommendations(analysis_results: Dict[str, Any]) -> List[str]:
    """
    Generate recommendations based on multipath analysis.
    
    Args:
        analysis_results: Combined multipath analysis results
        
    Returns:
        List of recommendation strings
    """
    recommendations = []
    
    # Check rapid variations
    if analysis_results.get('rapid_jumps_detected', False):
        severity = analysis_results.get('multipath_severity', 'none')
        
        if severity == 'severe':
            recommendations.append("Severe multipath detected - avoid this environment for critical measurements")
            recommendations.append("Consider using external antenna with ground plane")
        elif severity == 'moderate':
            recommendations.append("Moderate multipath detected - use longer measurement sessions")
            recommendations.append("Apply post-processing filtering to remove outliers")
        else:
            recommendations.append("Mild multipath detected - acceptable for most applications")
    
    # Check oscillations
    if analysis_results.get('oscillations_detected', False):
        recommendations.append("Periodic oscillations detected - likely reflective surfaces nearby")
        
        periods = analysis_results.get('dominant_periods_seconds', [])
        if any(10 <= p <= 60 for p in periods):
            recommendations.append("Water reflection signature detected - maintain distance from water bodies")
        
        if analysis_results.get('multipath_frequency_signature', False):
            recommendations.append("Classic multipath frequency signature confirmed")
    
    # SNR-based recommendations
    snr_stats = analysis_results.get('snr_statistics', {})
    if snr_stats.get('low_snr_percentage', 0) > 20:
        recommendations.append("High percentage of low SNR measurements")
        recommendations.append("Check for obstructions or interference sources")
    
    if snr_stats.get('snr_variability_index', 0) > 0.4:
        recommendations.append("High SNR variability indicates unstable signal conditions")
        recommendations.append("Consider relocating measurement position")
    
    # Environment-specific recommendations
    env_analysis = analysis_results.get('environment_analysis', {})
    specific_patterns = env_analysis.get('specific_patterns', [])
    
    if 'water_reflection_detected' in specific_patterns:
        recommendations.append("Water reflection patterns detected")
        recommendations.append("Position smartphone away from water edge (>10m if possible)")
    
    if 'metallic_reflection_detected' in specific_patterns:
        recommendations.append("Metallic structure reflections detected")
        recommendations.append("Avoid measurements near large metal surfaces")
    
    if 'building_reflection_detected' in specific_patterns:
        recommendations.append("Building reflection patterns detected")
        recommendations.append("Seek more open areas or use shorter measurement sessions")
    
    if 'vegetation_attenuation_detected' in specific_patterns:
        recommendations.append("Vegetation attenuation detected")
        recommendations.append("Clear line of sight to sky recommended")
    
    # General recommendations if no specific issues
    if not recommendations:
        recommendations.append("Low multipath environment detected")
        recommendations.append("Conditions suitable for high-precision GNSS measurements")
    
    return recommendations
