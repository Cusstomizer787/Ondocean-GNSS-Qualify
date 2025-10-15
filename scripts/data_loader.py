"""
Data loader module for GNSS campaign analysis.
Handles loading, normalization and validation of GNSS data from smartphones.
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List
import warnings

def load_raw_data(file_path: str) -> pd.DataFrame:
    """
    Load raw GNSS data from CSV file.
    
    Args:
        file_path: Path to the CSV file
        
    Returns:
        DataFrame with loaded data
    """
    try:
        df = pd.read_csv(file_path)
        return df
    except Exception as e:
        raise ValueError(f"Error loading file {file_path}: {str(e)}")

def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize column names to standard format.
    Handles Android/iOS differences in GNSS data export.
    
    Args:
        df: Raw DataFrame
        
    Returns:
        DataFrame with normalized columns
    """
    # Column mapping for different smartphone formats
    column_mapping = {
        # Android variations
        'timestamp': 'datetime',
        'time': 'datetime',
        'lat': 'latitude_deg',
        'latitude': 'latitude_deg',
        'lon': 'longitude_deg',
        'longitude': 'longitude_deg',
        'alt': 'altitude_m',
        'altitude': 'altitude_m',
        'accuracy': 'accuracy_m',
        'horizontal_accuracy': 'accuracy_m',
        'satellites_used': 'num_sats_used',
        'satellites_in_view': 'num_sats_in_view',
        'sats_used': 'num_sats_used',
        'sats_in_view': 'num_sats_in_view',
        'hdop': 'hdop',
        'vdop': 'vdop',
        'snr': 'snr_avg',
        'snr_average': 'snr_avg',
        'environment': 'env_type',
        'site': 'env_type',
        'comments': 'remarks',
        'notes': 'remarks'
    }
    
    # Apply column mapping
    df_normalized = df.copy()
    df_normalized.columns = [column_mapping.get(col.lower(), col) for col in df.columns]
    
    # Ensure datetime is properly formatted
    if 'datetime' in df_normalized.columns:
        df_normalized['datetime'] = pd.to_datetime(df_normalized['datetime'], errors='coerce')
    
    return df_normalized

def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]:
    """
    Validate data quality and return quality metrics.
    
    Args:
        df: DataFrame to validate
        
    Returns:
        Dictionary with validation results
    """
    validation_results = {
        'total_points': len(df),
        'valid_points': 0,
        'issues': []
    }
    
    # Check for required columns
    required_columns = ['datetime', 'latitude_deg', 'longitude_deg', 'altitude_m']
    missing_columns = [col for col in required_columns if col not in df.columns]
    if missing_columns:
        validation_results['issues'].append(f"Missing required columns: {missing_columns}")
        return validation_results
    
    # Filter out invalid data
    valid_mask = (
        (df['accuracy_m'] <= 100) &  # Accuracy better than 100m
        (df['hdop'] <= 20) &  # HDOP reasonable
        (df['latitude_deg'].between(-90, 90)) &  # Valid latitude
        (df['longitude_deg'].between(-180, 180)) &  # Valid longitude
        (df['altitude_m'].between(-500, 10000))  # Reasonable altitude range
    )
    
    validation_results['valid_points'] = valid_mask.sum()
    validation_results['filtered_points'] = len(df) - valid_mask.sum()
    
    # Check data gaps
    if 'datetime' in df.columns and not df['datetime'].isna().all():
        time_diffs = df['datetime'].diff().dt.total_seconds()
        large_gaps = (time_diffs > 10).sum()  # Gaps > 10 seconds
        validation_results['large_time_gaps'] = large_gaps
    
    # Check for outliers in accuracy
    if 'accuracy_m' in df.columns:
        accuracy_outliers = (df['accuracy_m'] > 50).sum()
        validation_results['accuracy_outliers'] = accuracy_outliers
    
    return validation_results

def load_all_sites(base_path: str) -> Dict[str, pd.DataFrame]:
    """
    Load data from all site directories.
    
    Args:
        base_path: Base path containing site directories
        
    Returns:
        Dictionary mapping site names to DataFrames
    """
    base_path = Path(base_path)
    site_data = {}
    
    # Expected site directories
    site_dirs = ['REF_OPEN', 'PORT_METAL', 'URBAN_MED', 'URBAN_CANYON', 'CANOPY', 'PLATEAU_DRY']
    
    for site_dir in site_dirs:
        site_path = base_path / site_dir
        if site_path.exists():
            site_dataframes = []
            
            # Load all CSV files in the site directory
            for csv_file in site_path.glob('*.csv'):
                try:
                    df = load_raw_data(str(csv_file))
                    df = normalize_columns(df)
                    
                    # Add site information if not present
                    if 'env_type' not in df.columns or df['env_type'].isna().all():
                        df['env_type'] = site_dir
                    
                    site_dataframes.append(df)
                    
                except Exception as e:
                    warnings.warn(f"Could not load {csv_file}: {str(e)}")
            
            if site_dataframes:
                # Concatenate all files for this site
                site_data[site_dir] = pd.concat(site_dataframes, ignore_index=True)
                
                # Validate data quality
                validation = validate_data_quality(site_data[site_dir])
                print(f"Site {site_dir}: {validation['valid_points']}/{validation['total_points']} valid points")
                
                if validation['issues']:
                    for issue in validation['issues']:
                        warnings.warn(f"Site {site_dir}: {issue}")
                
                # Validation de classification (nouveau)
                classification_validation = validate_site_classification_auto(site_data[site_dir], site_dir)
                if classification_validation:
                    confidence = classification_validation.get('confidence', 0.0)
                    print(f"Site {site_dir}: Classification confidence: {confidence:.2f}")
                    
                    if not classification_validation.get('valid', True):
                        warnings.warn(f"Site {site_dir}: Classification validation failed - {classification_validation.get('reason', 'Unknown')}")
                    
                    if classification_validation.get('recommendations'):
                        for rec in classification_validation['recommendations'][:2]:  # Top 2 recommendations
                            print(f"   Suggestion: {rec['suggested_type']} (confidence: {rec['confidence']:.2f})")
    
    return site_data

def filter_quality_data(df: pd.DataFrame, max_accuracy: float = 50.0, max_hdop: float = 10.0) -> pd.DataFrame:
    """
    Filter data based on quality criteria.
    
    Args:
        df: Input DataFrame
        max_accuracy: Maximum accuracy in meters
        max_hdop: Maximum HDOP value
        
    Returns:
        Filtered DataFrame
    """
    if df.empty:
        return df
    
    quality_mask = pd.Series(True, index=df.index)
    
    # Apply accuracy filter
    if 'accuracy_m' in df.columns:
        quality_mask &= (df['accuracy_m'] <= max_accuracy)
    
    # Apply HDOP filter
    if 'hdop' in df.columns:
        quality_mask &= (df['hdop'] <= max_hdop)
    
    # Remove invalid coordinates
    if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
        quality_mask &= (
            df['latitude_deg'].between(-90, 90) &
            df['longitude_deg'].between(-180, 180)
        )
    
    filtered_df = df[quality_mask].copy()
    
    print(f"Filtered {len(df) - len(filtered_df)} points out of {len(df)} ({100*(len(df) - len(filtered_df))/len(df):.1f}%)")
    
    return filtered_df


def validate_site_classification_auto(df: pd.DataFrame, assigned_type: str) -> Dict[str, Any]:
    """
    Validation automatique de la classification d'un site.
    
    Args:
        df: DataFrame avec données GNSS
        assigned_type: Type d'environnement assigné
        
    Returns:
        Résultat de validation ou None si erreur
    """
    try:
        from scripts.classification_validator import validate_site_classification_complete
        
        # Configuration par défaut
        config_path = Path(__file__).parent.parent / "config" / "environment_signatures.yaml"
        
        # Validation complète
        result = validate_site_classification_complete(df, assigned_type, str(config_path))
        
        return result
        
    except ImportError as e:
        warnings.warn(f"Validateur de classification non disponible: {e}")
        return None
    except Exception as e:
        warnings.warn(f"Erreur validation classification: {e}")
        return None
