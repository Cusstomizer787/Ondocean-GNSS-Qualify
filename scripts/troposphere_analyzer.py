"""
Troposphere analyzer module for GNSS campaign analysis.
Implements Saastamoinen model and tropospheric bias detection.
"""

import pandas as pd
import numpy as np
from typing import Dict, Any
import warnings

def compute_zenith_delay(elevation_angles: np.array, temperature: float = 15.0, 
                        pressure: float = 1013.25, humidity: float = 50.0) -> np.array:
    """
    Compute tropospheric zenith delay using Saastamoinen model.
    
    Args:
        elevation_angles: Satellite elevation angles in degrees
        temperature: Temperature in Celsius (default: 15°C)
        pressure: Atmospheric pressure in hPa (default: 1013.25 hPa)
        humidity: Relative humidity in % (default: 50%)
        
    Returns:
        Zenith delay in meters for each elevation angle
    """
    # Convert temperature to Kelvin
    T = temperature + 273.15
    
    # Convert elevation to radians
    elev_rad = np.radians(elevation_angles)
    
    # Saastamoinen model constants
    # Dry component
    dry_delay = (0.0022768 * pressure) / (1 - 0.00266 * np.cos(2 * np.radians(48.7)) - 0.00028 * 0.15)  # Assuming ~150m altitude for Saclay
    
    # Wet component (simplified)
    # Water vapor pressure (simplified formula)
    e = (humidity / 100) * 6.11 * np.exp(17.27 * temperature / (temperature + 237.3))
    wet_delay = 0.0022768 * (1255 / T + 0.05) * e
    
    # Total zenith delay
    zenith_delay = dry_delay + wet_delay
    
    # Apply elevation-dependent mapping function (simple 1/sin(elevation))
    mapping_function = 1.0 / np.sin(elev_rad)
    
    # Limit mapping function for very low elevations
    mapping_function = np.clip(mapping_function, 1.0, 10.0)
    
    return zenith_delay * mapping_function

def detect_troposphere_bias(df: pd.DataFrame) -> Dict[str, float]:
    """
    Detect tropospheric bias in altitude measurements.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with tropospheric bias analysis results
    """
    results = {
        'altitude_bias_m': 0.0,
        'altitude_std_m': 0.0,
        'slow_drift_detected': False,
        'bias_confidence': 0.0
    }
    
    if 'altitude_m' not in df.columns or len(df) < 10:
        return results
    
    # Calculate altitude statistics
    altitude_mean = df['altitude_m'].mean()
    altitude_std = df['altitude_m'].std()
    
    results['altitude_std_m'] = altitude_std
    
    # Detect slow drift (>10 minutes)
    if 'datetime' in df.columns and not df['datetime'].isna().all():
        # Resample to 10-minute intervals
        df_resampled = df.set_index('datetime').resample('10T')['altitude_m'].mean()
        
        if len(df_resampled) > 3:
            # Linear trend analysis
            time_numeric = np.arange(len(df_resampled))
            valid_mask = ~df_resampled.isna()
            
            if valid_mask.sum() > 3:
                # Simple linear regression
                x = time_numeric[valid_mask]
                y = df_resampled[valid_mask].values
                
                # Calculate slope
                slope = np.polyfit(x, y, 1)[0]
                
                # Convert slope to m/hour
                slope_per_hour = slope * 6  # 6 intervals per hour
                
                # Detect significant drift (>0.5m/hour)
                if abs(slope_per_hour) > 0.5:
                    results['slow_drift_detected'] = True
                    results['altitude_bias_m'] = slope_per_hour
    
    # Estimate bias confidence based on data stability
    if altitude_std > 0:
        # Lower std indicates more stable measurements, higher confidence
        results['bias_confidence'] = min(1.0, 10.0 / altitude_std)
    
    return results

def analyze_altitude_correlation(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Analyze correlation between measured altitude and expected tropospheric effects.
    
    Args:
        df: DataFrame with GNSS measurements
        
    Returns:
        Dictionary with correlation analysis results
    """
    results = {
        'elevation_correlation': 0.0,
        'time_correlation': 0.0,
        'troposphere_impact_score': 0.0,
        'recommendations': []
    }
    
    if len(df) < 20:
        results['recommendations'].append("Insufficient data for tropospheric analysis")
        return results
    
    # Analyze altitude vs time correlation (diurnal effects)
    if 'datetime' in df.columns and 'altitude_m' in df.columns:
        df_clean = df.dropna(subset=['datetime', 'altitude_m'])
        
        if len(df_clean) > 10:
            # Extract hour of day
            df_clean = df_clean.copy()
            df_clean['hour'] = df_clean['datetime'].dt.hour
            
            # Calculate correlation with hour (diurnal cycle)
            hour_corr = df_clean['altitude_m'].corr(df_clean['hour'])
            results['time_correlation'] = abs(hour_corr) if not np.isnan(hour_corr) else 0.0
    
    # Analyze elevation angle effects (if available)
    if 'hdop' in df.columns and 'altitude_m' in df.columns:
        # HDOP is inversely related to satellite elevation
        # Higher HDOP = lower elevation = more tropospheric delay
        hdop_alt_corr = df['hdop'].corr(df['altitude_m'])
        results['elevation_correlation'] = abs(hdop_alt_corr) if not np.isnan(hdop_alt_corr) else 0.0
    
    # Calculate overall tropospheric impact score
    impact_factors = [
        results['time_correlation'] * 0.4,  # Diurnal effects
        results['elevation_correlation'] * 0.3,  # Elevation effects
        min(1.0, df['altitude_m'].std() / 5.0) * 0.3  # Altitude variability
    ]
    
    results['troposphere_impact_score'] = sum(impact_factors)
    
    # Generate recommendations
    if results['troposphere_impact_score'] > 0.6:
        results['recommendations'].append("Strong tropospheric effects detected")
        results['recommendations'].append("Consider filtering measurements with elevation < 15°")
        
    if results['time_correlation'] > 0.3:
        results['recommendations'].append("Significant diurnal altitude variation detected")
        results['recommendations'].append("Avoid measurements during temperature extremes")
        
    if results['elevation_correlation'] > 0.4:
        results['recommendations'].append("HDOP-altitude correlation suggests low-elevation satellite issues")
        results['recommendations'].append("Apply elevation mask > 15° for better accuracy")
    
    return results

def estimate_tropospheric_delay(latitude: float, altitude: float, day_of_year: int = 180,
                               temperature: float = 15.0, pressure: float = None) -> Dict[str, float]:
    """
    Estimate tropospheric delay for a given location and conditions.
    
    Args:
        latitude: Latitude in degrees
        altitude: Altitude in meters
        day_of_year: Day of year (1-365)
        temperature: Temperature in Celsius
        pressure: Atmospheric pressure in hPa (auto-calculated if None)
        
    Returns:
        Dictionary with delay estimates
    """
    # Auto-calculate pressure if not provided
    if pressure is None:
        # Standard atmosphere model
        pressure = 1013.25 * (1 - 2.25577e-5 * altitude) ** 5.25588
    
    # Zenith delays
    zenith_delay_total = compute_zenith_delay(np.array([90.0]), temperature, pressure, 50.0)[0]
    
    # Separate dry and wet components (approximate)
    dry_component = zenith_delay_total * 0.9  # ~90% is dry delay
    wet_component = zenith_delay_total * 0.1  # ~10% is wet delay
    
    return {
        'zenith_delay_total_m': zenith_delay_total,
        'zenith_delay_dry_m': dry_component,
        'zenith_delay_wet_m': wet_component,
        'pressure_hpa': pressure,
        'temperature_c': temperature
    }

def apply_tropospheric_correction(df: pd.DataFrame, site_altitude: float = 150.0) -> pd.DataFrame:
    """
    Apply basic tropospheric correction to altitude measurements.
    
    Args:
        df: DataFrame with GNSS measurements
        site_altitude: Known site altitude in meters
        
    Returns:
        DataFrame with corrected altitude
    """
    if 'altitude_m' not in df.columns:
        return df
    
    df_corrected = df.copy()
    
    # Estimate average tropospheric bias
    if len(df) > 10:
        measured_altitude_mean = df['altitude_m'].mean()
        bias = measured_altitude_mean - site_altitude
        
        # Apply correction if bias is significant (>2m)
        if abs(bias) > 2.0:
            df_corrected['altitude_corrected_m'] = df['altitude_m'] - bias
            df_corrected['troposphere_correction_m'] = bias
        else:
            df_corrected['altitude_corrected_m'] = df['altitude_m']
            df_corrected['troposphere_correction_m'] = 0.0
    
    return df_corrected
