"""
Statistics calculator module for GNSS campaign analysis.
Computes RMS, dispersion ellipses, and site-specific statistics.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple
from scipy import stats
import warnings

def compute_rms_horizontal(df: pd.DataFrame) -> float:
    """
    Compute horizontal RMS error around the centroid.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Horizontal RMS in meters
    """
    if 'latitude_deg' not in df.columns or 'longitude_deg' not in df.columns:
        return 0.0
    
    df_clean = df.dropna(subset=['latitude_deg', 'longitude_deg'])
    if len(df_clean) < 2:
        return 0.0
    
    # Calculate centroid
    lat_center = df_clean['latitude_deg'].mean()
    lon_center = df_clean['longitude_deg'].mean()
    
    # Convert to meters (approximate for small distances)
    lat_diff_m = (df_clean['latitude_deg'] - lat_center) * 111000
    lon_diff_m = (df_clean['longitude_deg'] - lon_center) * 111000 * np.cos(np.radians(lat_center))
    
    # Calculate RMS horizontal error
    horizontal_errors_squared = lat_diff_m**2 + lon_diff_m**2
    rms_horizontal = np.sqrt(horizontal_errors_squared.mean())
    
    return rms_horizontal

def compute_rms_vertical(df: pd.DataFrame, reference_altitude: float = None) -> float:
    """
    Compute vertical RMS error.
    
    Args:
        df: DataFrame with GNSS measurements
        reference_altitude: Known reference altitude (if None, uses mean)
        
    Returns:
        Vertical RMS in meters
    """
    if 'altitude_m' not in df.columns:
        return 0.0
    
    df_clean = df.dropna(subset=['altitude_m'])
    if len(df_clean) < 2:
        return 0.0
    
    # Use reference altitude or mean as reference
    if reference_altitude is None:
        alt_reference = df_clean['altitude_m'].mean()
    else:
        alt_reference = reference_altitude
    
    # Calculate vertical errors
    vertical_errors = df_clean['altitude_m'] - alt_reference
    rms_vertical = np.sqrt((vertical_errors**2).mean())
    
    return rms_vertical

def compute_dispersion_ellipse_95(df: pd.DataFrame) -> Dict[str, float]:
    """
    Compute 95% confidence ellipse parameters.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with ellipse parameters
    """
    results = {
        'semi_major_axis_m': 0.0,
        'semi_minor_axis_m': 0.0,
        'orientation_deg': 0.0,
        'area_m2': 0.0,
        'center_lat': 0.0,
        'center_lon': 0.0
    }
    
    if 'latitude_deg' not in df.columns or 'longitude_deg' not in df.columns:
        return results
    
    df_clean = df.dropna(subset=['latitude_deg', 'longitude_deg'])
    if len(df_clean) < 3:
        return results
    
    # Calculate centroid
    lat_center = df_clean['latitude_deg'].mean()
    lon_center = df_clean['longitude_deg'].mean()
    
    results['center_lat'] = lat_center
    results['center_lon'] = lon_center
    
    # Convert to meters relative to centroid
    lat_m = (df_clean['latitude_deg'] - lat_center) * 111000
    lon_m = (df_clean['longitude_deg'] - lon_center) * 111000 * np.cos(np.radians(lat_center))
    
    # Calculate covariance matrix
    coords = np.column_stack([lat_m, lon_m])
    cov_matrix = np.cov(coords.T)
    
    # Eigenvalue decomposition
    eigenvalues, eigenvectors = np.linalg.eigh(cov_matrix)
    
    # Sort eigenvalues and eigenvectors
    idx = eigenvalues.argsort()[::-1]
    eigenvalues = eigenvalues[idx]
    eigenvectors = eigenvectors[:, idx]
    
    # Chi-square value for 95% confidence (2 DOF)
    chi2_95 = 5.991
    
    # Calculate ellipse parameters
    results['semi_major_axis_m'] = np.sqrt(eigenvalues[0] * chi2_95)
    results['semi_minor_axis_m'] = np.sqrt(eigenvalues[1] * chi2_95)
    
    # Calculate orientation (angle of major axis from North)
    major_eigenvector = eigenvectors[:, 0]
    orientation_rad = np.arctan2(major_eigenvector[1], major_eigenvector[0])
    results['orientation_deg'] = np.degrees(orientation_rad)
    
    # Calculate ellipse area
    results['area_m2'] = np.pi * results['semi_major_axis_m'] * results['semi_minor_axis_m']
    
    return results

def compute_site_statistics(df: pd.DataFrame, site_name: str = "") -> Dict[str, Any]:
    """
    Compute comprehensive statistics for a measurement site.
    
    Args:
        df: DataFrame with GNSS measurements
        site_name: Name of the measurement site
        
    Returns:
        Dictionary with comprehensive site statistics
    """
    stats_dict = {
        'site_name': site_name,
        'total_measurements': len(df),
        'valid_measurements': 0,
        'measurement_duration_hours': 0.0,
        'rms_horizontal_m': 0.0,
        'rms_vertical_m': 0.0,
        'dispersion_95_area_m2': 0.0,
        'dispersion_ellipse': {},
        'accuracy_stats': {},
        'hdop_stats': {},
        'vdop_stats': {},
        'snr_stats': {},
        'satellite_stats': {},
        'position_stats': {},
        'data_quality_score': 0.0
    }
    
    if len(df) == 0:
        return stats_dict
    
    # Basic statistics
    df_clean = df.dropna()
    stats_dict['valid_measurements'] = len(df_clean)
    
    # Calculate measurement duration
    if 'datetime' in df.columns and not df['datetime'].isna().all():
        time_span = df['datetime'].max() - df['datetime'].min()
        stats_dict['measurement_duration_hours'] = time_span.total_seconds() / 3600
    
    # Position statistics
    stats_dict['rms_horizontal_m'] = compute_rms_horizontal(df)
    stats_dict['rms_vertical_m'] = compute_rms_vertical(df)
    stats_dict['dispersion_ellipse'] = compute_dispersion_ellipse_95(df)
    stats_dict['dispersion_95_area_m2'] = stats_dict['dispersion_ellipse']['area_m2']
    
    # Position centroid and spread
    if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
        df_pos_clean = df.dropna(subset=['latitude_deg', 'longitude_deg'])
        if len(df_pos_clean) > 0:
            stats_dict['position_stats'] = {
                'center_lat': df_pos_clean['latitude_deg'].mean(),
                'center_lon': df_pos_clean['longitude_deg'].mean(),
                'lat_std_deg': df_pos_clean['latitude_deg'].std(),
                'lon_std_deg': df_pos_clean['longitude_deg'].std(),
                'lat_range_deg': df_pos_clean['latitude_deg'].max() - df_pos_clean['latitude_deg'].min(),
                'lon_range_deg': df_pos_clean['longitude_deg'].max() - df_pos_clean['longitude_deg'].min()
            }
    
    # Accuracy statistics
    if 'accuracy_m' in df.columns:
        acc_clean = df['accuracy_m'].dropna()
        if len(acc_clean) > 0:
            stats_dict['accuracy_stats'] = {
                'mean': acc_clean.mean(),
                'std': acc_clean.std(),
                'min': acc_clean.min(),
                'max': acc_clean.max(),
                'median': acc_clean.median(),
                'q25': acc_clean.quantile(0.25),
                'q75': acc_clean.quantile(0.75),
                'outliers_count': len(acc_clean[acc_clean > acc_clean.quantile(0.95)])
            }
    
    # HDOP statistics
    if 'hdop' in df.columns:
        hdop_clean = df['hdop'].dropna()
        if len(hdop_clean) > 0:
            stats_dict['hdop_stats'] = {
                'mean': hdop_clean.mean(),
                'std': hdop_clean.std(),
                'min': hdop_clean.min(),
                'max': hdop_clean.max(),
                'median': hdop_clean.median(),
                'good_hdop_percentage': (hdop_clean <= 2.0).mean() * 100,  # HDOP <= 2 is good
                'poor_hdop_percentage': (hdop_clean > 5.0).mean() * 100    # HDOP > 5 is poor
            }
    
    # VDOP statistics
    if 'vdop' in df.columns:
        vdop_clean = df['vdop'].dropna()
        if len(vdop_clean) > 0:
            stats_dict['vdop_stats'] = {
                'mean': vdop_clean.mean(),
                'std': vdop_clean.std(),
                'min': vdop_clean.min(),
                'max': vdop_clean.max(),
                'median': vdop_clean.median()
            }
    
    # SNR statistics
    if 'snr_avg' in df.columns:
        snr_clean = df['snr_avg'].dropna()
        if len(snr_clean) > 0:
            stats_dict['snr_stats'] = {
                'mean': snr_clean.mean(),
                'std': snr_clean.std(),
                'min': snr_clean.min(),
                'max': snr_clean.max(),
                'median': snr_clean.median(),
                'strong_signal_percentage': (snr_clean >= 40).mean() * 100,  # SNR >= 40 is strong
                'weak_signal_percentage': (snr_clean < 30).mean() * 100      # SNR < 30 is weak
            }
    
    # Satellite statistics
    if 'num_sats_used' in df.columns:
        sats_used_clean = df['num_sats_used'].dropna()
        if len(sats_used_clean) > 0:
            stats_dict['satellite_stats']['used'] = {
                'mean': sats_used_clean.mean(),
                'std': sats_used_clean.std(),
                'min': int(sats_used_clean.min()),
                'max': int(sats_used_clean.max()),
                'median': sats_used_clean.median()
            }
    
    if 'num_sats_in_view' in df.columns:
        sats_view_clean = df['num_sats_in_view'].dropna()
        if len(sats_view_clean) > 0:
            stats_dict['satellite_stats']['in_view'] = {
                'mean': sats_view_clean.mean(),
                'std': sats_view_clean.std(),
                'min': int(sats_view_clean.min()),
                'max': int(sats_view_clean.max()),
                'median': sats_view_clean.median()
            }
    
    # Calculate overall data quality score (0-100)
    quality_factors = []
    
    # Factor 1: Measurement count (more is better)
    if stats_dict['valid_measurements'] > 0:
        count_score = min(100, (stats_dict['valid_measurements'] / 1000) * 100)
        quality_factors.append(count_score)
    
    # Factor 2: Horizontal accuracy (lower RMS is better)
    if stats_dict['rms_horizontal_m'] > 0:
        # Score decreases as RMS increases (good = 100, poor = 0)
        accuracy_score = max(0, 100 - (stats_dict['rms_horizontal_m'] / 10) * 100)
        quality_factors.append(accuracy_score)
    
    # Factor 3: HDOP quality
    if stats_dict['hdop_stats']:
        hdop_mean = stats_dict['hdop_stats']['mean']
        hdop_score = max(0, 100 - (hdop_mean / 5) * 100)  # HDOP 0-5 maps to 100-0
        quality_factors.append(hdop_score)
    
    # Factor 4: SNR quality
    if stats_dict['snr_stats']:
        snr_mean = stats_dict['snr_stats']['mean']
        snr_score = min(100, (snr_mean / 50) * 100)  # SNR 0-50 maps to 0-100
        quality_factors.append(snr_score)
    
    # Factor 5: Satellite availability
    if stats_dict['satellite_stats'].get('used'):
        sats_mean = stats_dict['satellite_stats']['used']['mean']
        sats_score = min(100, (sats_mean / 12) * 100)  # 0-12 sats maps to 0-100
        quality_factors.append(sats_score)
    
    if quality_factors:
        stats_dict['data_quality_score'] = np.mean(quality_factors)
    
    return stats_dict

def compute_comparative_statistics(site_stats: Dict[str, Dict]) -> Dict[str, Any]:
    """
    Compute comparative statistics across multiple sites.
    
    Args:
        site_stats: Dictionary mapping site names to their statistics
        
    Returns:
        Dictionary with comparative analysis
    """
    comparison = {
        'best_site': '',
        'worst_site': '',
        'site_rankings': [],
        'metric_comparisons': {},
        'recommendations': []
    }
    
    if not site_stats:
        return comparison
    
    # Extract key metrics for comparison
    metrics = ['rms_horizontal_m', 'rms_vertical_m', 'data_quality_score']
    
    for metric in metrics:
        metric_values = {}
        for site_name, stats in site_stats.items():
            if metric in stats and stats[metric] > 0:
                metric_values[site_name] = stats[metric]
        
        if metric_values:
            comparison['metric_comparisons'][metric] = {
                'best_site': min(metric_values, key=metric_values.get) if 'rms' in metric else max(metric_values, key=metric_values.get),
                'worst_site': max(metric_values, key=metric_values.get) if 'rms' in metric else min(metric_values, key=metric_values.get),
                'values': metric_values,
                'range': max(metric_values.values()) - min(metric_values.values()),
                'mean': np.mean(list(metric_values.values())),
                'std': np.std(list(metric_values.values()))
            }
    
    # Overall site ranking based on data quality score
    quality_scores = {}
    for site_name, stats in site_stats.items():
        if 'data_quality_score' in stats:
            quality_scores[site_name] = stats['data_quality_score']
    
    if quality_scores:
        sorted_sites = sorted(quality_scores.items(), key=lambda x: x[1], reverse=True)
        comparison['site_rankings'] = [{'site': site, 'score': score} for site, score in sorted_sites]
        comparison['best_site'] = sorted_sites[0][0]
        comparison['worst_site'] = sorted_sites[-1][0]
    
    # Generate recommendations
    if comparison['metric_comparisons']:
        rms_h_comp = comparison['metric_comparisons'].get('rms_horizontal_m', {})
        if rms_h_comp:
            best_rms_site = rms_h_comp['best_site']
            worst_rms_site = rms_h_comp['worst_site']
            comparison['recommendations'].append(f"Best horizontal accuracy: {best_rms_site}")
            comparison['recommendations'].append(f"Avoid {worst_rms_site} for high-precision requirements")
    
    return comparison

def export_statistics_csv(site_stats: Dict[str, Dict], output_path: str) -> None:
    """
    Export site statistics to CSV file.
    
    Args:
        site_stats: Dictionary of site statistics
        output_path: Path to output CSV file
    """
    if not site_stats:
        return
    
    # Flatten statistics for CSV export
    rows = []
    for site_name, stats in site_stats.items():
        row = {
            'site_name': site_name,
            'total_measurements': stats.get('total_measurements', 0),
            'valid_measurements': stats.get('valid_measurements', 0),
            'duration_hours': stats.get('measurement_duration_hours', 0),
            'rms_horizontal_m': stats.get('rms_horizontal_m', 0),
            'rms_vertical_m': stats.get('rms_vertical_m', 0),
            'dispersion_95_area_m2': stats.get('dispersion_95_area_m2', 0),
            'data_quality_score': stats.get('data_quality_score', 0)
        }
        
        # Add accuracy statistics
        acc_stats = stats.get('accuracy_stats', {})
        row.update({
            'accuracy_mean_m': acc_stats.get('mean', 0),
            'accuracy_std_m': acc_stats.get('std', 0),
            'accuracy_median_m': acc_stats.get('median', 0)
        })
        
        # Add HDOP statistics
        hdop_stats = stats.get('hdop_stats', {})
        row.update({
            'hdop_mean': hdop_stats.get('mean', 0),
            'hdop_std': hdop_stats.get('std', 0),
            'hdop_median': hdop_stats.get('median', 0)
        })
        
        # Add SNR statistics
        snr_stats = stats.get('snr_stats', {})
        row.update({
            'snr_mean': snr_stats.get('mean', 0),
            'snr_std': snr_stats.get('std', 0),
            'snr_median': snr_stats.get('median', 0)
        })
        
        # Add satellite statistics
        sat_stats = stats.get('satellite_stats', {})
        if 'used' in sat_stats:
            row.update({
                'sats_used_mean': sat_stats['used'].get('mean', 0),
                'sats_used_min': sat_stats['used'].get('min', 0),
                'sats_used_max': sat_stats['used'].get('max', 0)
            })
        
        rows.append(row)
    
    # Create DataFrame and export
    df_export = pd.DataFrame(rows)
    df_export.to_csv(output_path, index=False, float_format='%.3f')
    print(f"Statistics exported to: {output_path}")
