"""
Ionosphere analyzer module for GNSS campaign analysis.
Detects ionospheric effects including diurnal drift and scintillation patterns.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any
from scipy import signal
import warnings

def detect_diurnal_drift(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Detect ionospheric diurnal drift in GNSS measurements.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with diurnal drift analysis results
    """
    results = {
        'drift_detected': False,
        'drift_rate_m_per_hour': 0.0,
        'peak_drift_time': None,
        'drift_confidence': 0.0,
        'total_drift_range_m': 0.0
    }
    
    if 'datetime' not in df.columns or len(df) < 30:
        return results
    
    # Clean data and ensure proper datetime
    df_clean = df.dropna(subset=['datetime']).copy()
    if len(df_clean) < 30:
        return results
    
    # Sort by time
    df_clean = df_clean.sort_values('datetime')
    
    # Analyze horizontal position drift
    if 'latitude_deg' in df_clean.columns and 'longitude_deg' in df_clean.columns:
        # Calculate distance from initial position
        lat0, lon0 = df_clean.iloc[0]['latitude_deg'], df_clean.iloc[0]['longitude_deg']
        
        # Simple distance calculation (good for small distances)
        lat_diff = (df_clean['latitude_deg'] - lat0) * 111000  # ~111km per degree
        lon_diff = (df_clean['longitude_deg'] - lon0) * 111000 * np.cos(np.radians(lat0))
        
        df_clean['distance_from_start_m'] = np.sqrt(lat_diff**2 + lon_diff**2)
        
        # Resample to 30-minute intervals for drift analysis
        df_resampled = df_clean.set_index('datetime').resample('30T').agg({
            'distance_from_start_m': 'mean',
            'latitude_deg': 'mean',
            'longitude_deg': 'mean'
        }).dropna()
        
        if len(df_resampled) > 4:
            # Calculate drift rate
            time_hours = np.arange(len(df_resampled)) * 0.5  # 30-minute intervals
            distances = df_resampled['distance_from_start_m'].values
            
            # Linear regression for drift rate
            if len(distances) > 3:
                drift_coeff = np.polyfit(time_hours, distances, 1)
                drift_rate = drift_coeff[0]  # m/hour
                
                results['drift_rate_m_per_hour'] = drift_rate
                results['total_drift_range_m'] = distances.max() - distances.min()
                
                # Detect significant drift (>1m/hour)
                if abs(drift_rate) > 1.0:
                    results['drift_detected'] = True
                    
                    # Find peak drift time
                    max_drift_idx = np.argmax(np.abs(distances - distances[0]))
                    results['peak_drift_time'] = df_resampled.index[max_drift_idx]
                
                # Calculate confidence based on R² of linear fit
                correlation = np.corrcoef(time_hours, distances)[0, 1]
                results['drift_confidence'] = abs(correlation) if not np.isnan(correlation) else 0.0
    
    return results

def compute_tec_correlation(df: pd.DataFrame) -> float:
    """
    Compute correlation with Total Electron Content (TEC) patterns.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        TEC correlation score (0-1)
    """
    if 'datetime' not in df.columns or len(df) < 20:
        return 0.0
    
    df_clean = df.dropna(subset=['datetime']).copy()
    if len(df_clean) < 20:
        return 0.0
    
    # Extract hour of day for diurnal pattern analysis
    df_clean['hour'] = df_clean['datetime'].dt.hour
    
    # Typical TEC diurnal pattern (peaks around 14:00 local time)
    expected_tec_pattern = np.sin(2 * np.pi * (df_clean['hour'] - 6) / 24)
    
    # Correlate with position accuracy (inverse correlation expected)
    if 'accuracy_m' in df_clean.columns:
        accuracy_corr = np.corrcoef(expected_tec_pattern, df_clean['accuracy_m'])[0, 1]
        return abs(accuracy_corr) if not np.isnan(accuracy_corr) else 0.0
    
    # Correlate with SNR (direct correlation expected)
    if 'snr_avg' in df_clean.columns:
        snr_corr = np.corrcoef(expected_tec_pattern, -df_clean['snr_avg'])[0, 1]  # Negative because lower SNR = higher TEC
        return abs(snr_corr) if not np.isnan(snr_corr) else 0.0
    
    return 0.0

def analyze_scintillation_patterns(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze ionospheric scintillation patterns in SNR data.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with scintillation analysis results
    """
    results = {
        'scintillation_detected': False,
        'scintillation_index': 0.0,
        'dominant_frequency_hz': 0.0,
        'affected_periods': [],
        'severity': 'none'
    }
    
    if 'snr_avg' not in df.columns or len(df) < 60:
        return results
    
    # Clean SNR data
    df_clean = df.dropna(subset=['snr_avg']).copy()
    if len(df_clean) < 60:
        return results
    
    snr_values = df_clean['snr_avg'].values
    
    # Calculate scintillation index (S4 approximation)
    # S4 = sqrt(<I²> - <I>²) / <I> where I is intensity (related to SNR)
    snr_mean = np.mean(snr_values)
    snr_var = np.var(snr_values)
    
    if snr_mean > 0:
        s4_approx = np.sqrt(snr_var) / snr_mean
        results['scintillation_index'] = s4_approx
        
        # Classify severity
        if s4_approx > 0.5:
            results['scintillation_detected'] = True
            results['severity'] = 'strong'
        elif s4_approx > 0.3:
            results['scintillation_detected'] = True
            results['severity'] = 'moderate'
        elif s4_approx > 0.1:
            results['scintillation_detected'] = True
            results['severity'] = 'weak'
    
    # Frequency analysis of SNR variations
    if len(snr_values) > 100:
        # Detrend the data
        snr_detrended = signal.detrend(snr_values)
        
        # Power spectral density
        try:
            frequencies, psd = signal.periodogram(snr_detrended, fs=1.0)  # Assuming 1 Hz sampling
            
            # Find dominant frequency (excluding DC component)
            if len(frequencies) > 1:
                dominant_idx = np.argmax(psd[1:]) + 1
                results['dominant_frequency_hz'] = frequencies[dominant_idx]
        except:
            pass
    
    # Identify affected time periods
    if results['scintillation_detected'] and 'datetime' in df_clean.columns:
        # Use rolling window to identify periods of high variability
        window_size = min(30, len(df_clean) // 4)
        if window_size > 5:
            rolling_std = df_clean['snr_avg'].rolling(window=window_size).std()
            high_var_threshold = rolling_std.quantile(0.8)
            
            high_var_periods = df_clean[rolling_std > high_var_threshold]['datetime']
            if len(high_var_periods) > 0:
                # Group consecutive periods
                time_diffs = high_var_periods.diff()
                break_points = time_diffs > pd.Timedelta(minutes=10)
                
                period_groups = []
                current_group = [high_var_periods.iloc[0]]
                
                for i in range(1, len(high_var_periods)):
                    if break_points.iloc[i]:
                        if len(current_group) > 1:
                            period_groups.append({
                                'start': current_group[0],
                                'end': current_group[-1],
                                'duration_minutes': (current_group[-1] - current_group[0]).total_seconds() / 60
                            })
                        current_group = [high_var_periods.iloc[i]]
                    else:
                        current_group.append(high_var_periods.iloc[i])
                
                # Add last group
                if len(current_group) > 1:
                    period_groups.append({
                        'start': current_group[0],
                        'end': current_group[-1],
                        'duration_minutes': (current_group[-1] - current_group[0]).total_seconds() / 60
                    })
                
                results['affected_periods'] = period_groups
    
    return results

def detect_ionospheric_delay_variations(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Detect variations in ionospheric delay based on multi-frequency observations.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with ionospheric delay analysis
    """
    results = {
        'delay_variation_detected': False,
        'estimated_tec_variation': 0.0,
        'l1_l2_differential': 0.0,
        'ionosphere_active_periods': []
    }
    
    # This is a simplified analysis since smartphone GNSS is typically single-frequency
    # We use proxy measurements like accuracy and SNR variations
    
    if len(df) < 30:
        return results
    
    # Analyze accuracy variations as proxy for ionospheric activity
    if 'accuracy_m' in df.columns:
        accuracy_std = df['accuracy_m'].std()
        accuracy_mean = df['accuracy_m'].mean()
        
        # High relative variation suggests ionospheric activity
        if accuracy_mean > 0:
            relative_variation = accuracy_std / accuracy_mean
            
            if relative_variation > 0.5:
                results['delay_variation_detected'] = True
                results['estimated_tec_variation'] = relative_variation
    
    # Analyze time-dependent patterns
    if 'datetime' in df.columns and 'accuracy_m' in df.columns:
        df_clean = df.dropna(subset=['datetime', 'accuracy_m']).copy()
        
        if len(df_clean) > 20:
            # Look for afternoon/evening degradation (typical ionospheric pattern)
            df_clean['hour'] = df_clean['datetime'].dt.hour
            
            # Compare morning vs afternoon accuracy
            morning_acc = df_clean[df_clean['hour'].between(6, 11)]['accuracy_m'].mean()
            afternoon_acc = df_clean[df_clean['hour'].between(14, 18)]['accuracy_m'].mean()
            
            if not (np.isnan(morning_acc) or np.isnan(afternoon_acc)):
                if afternoon_acc > morning_acc * 1.3:  # 30% degradation
                    results['delay_variation_detected'] = True
                    results['l1_l2_differential'] = afternoon_acc - morning_acc
    
    return results

def generate_ionosphere_recommendations(analysis_results: Dict[str, Any]) -> list:
    """
    Generate recommendations based on ionospheric analysis.
    
    Args:
        analysis_results: Combined results from ionospheric analyses
        
    Returns:
        List of recommendation strings
    """
    recommendations = []
    
    # Check drift results
    if analysis_results.get('drift_detected', False):
        drift_rate = analysis_results.get('drift_rate_m_per_hour', 0)
        if abs(drift_rate) > 2.0:
            recommendations.append("Strong ionospheric drift detected (>2m/h)")
            recommendations.append("Avoid measurements during high solar activity periods")
        else:
            recommendations.append("Moderate ionospheric drift detected")
            recommendations.append("Consider shorter measurement sessions (<1 hour)")
    
    # Check scintillation results
    scintillation_severity = analysis_results.get('severity', 'none')
    if scintillation_severity != 'none':
        recommendations.append(f"Ionospheric scintillation detected: {scintillation_severity}")
        
        if scintillation_severity in ['moderate', 'strong']:
            recommendations.append("Avoid measurements during evening hours (18:00-22:00)")
            recommendations.append("Consider using multiple measurement sessions")
    
    # Check TEC correlation
    tec_correlation = analysis_results.get('tec_correlation', 0)
    if tec_correlation > 0.4:
        recommendations.append("Strong TEC correlation detected")
        recommendations.append("Optimal measurement times: 06:00-10:00 local time")
    
    # General recommendations
    if not recommendations:
        recommendations.append("Low ionospheric activity detected")
        recommendations.append("Current conditions suitable for GNSS measurements")
    
    return recommendations
