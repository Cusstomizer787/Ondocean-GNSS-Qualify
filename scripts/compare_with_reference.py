"""
Reference comparison module for GNSS campaign analysis.
Compares smartphone GNSS measurements with RTK reference data.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, Any, Tuple
import warnings

def load_reference_data(ref_path: str) -> pd.DataFrame:
    """
    Load RTK reference data from file.
    
    Args:
        ref_path: Path to reference data file
        
    Returns:
        DataFrame with reference measurements
    """
    try:
        df_ref = pd.read_csv(ref_path)
        
        # Normalize column names for reference data
        column_mapping = {
            'timestamp': 'datetime',
            'time': 'datetime',
            'lat': 'latitude_deg',
            'latitude': 'latitude_deg',
            'lon': 'longitude_deg',
            'longitude': 'longitude_deg',
            'alt': 'altitude_m',
            'altitude': 'altitude_m',
            'quality': 'fix_quality',
            'fix_type': 'fix_quality'
        }
        
        df_ref.columns = [column_mapping.get(col.lower(), col) for col in df_ref.columns]
        
        # Ensure datetime is properly formatted
        if 'datetime' in df_ref.columns:
            df_ref['datetime'] = pd.to_datetime(df_ref['datetime'], errors='coerce')
        
        return df_ref
        
    except Exception as e:
        raise ValueError(f"Error loading reference data from {ref_path}: {str(e)}")

def synchronize_measurements(smartphone_df: pd.DataFrame, rtk_df: pd.DataFrame, 
                           max_time_diff_seconds: float = 5.0) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Synchronize smartphone and RTK measurements by timestamp.
    
    Args:
        smartphone_df: Smartphone GNSS measurements
        rtk_df: RTK reference measurements
        max_time_diff_seconds: Maximum time difference for matching
        
    Returns:
        Tuple of synchronized DataFrames (smartphone, rtk)
    """
    if 'datetime' not in smartphone_df.columns or 'datetime' not in rtk_df.columns:
        raise ValueError("Both datasets must have 'datetime' column")
    
    # Clean data
    smartphone_clean = smartphone_df.dropna(subset=['datetime', 'latitude_deg', 'longitude_deg']).copy()
    rtk_clean = rtk_df.dropna(subset=['datetime', 'latitude_deg', 'longitude_deg']).copy()
    
    # Sort by time
    smartphone_clean = smartphone_clean.sort_values('datetime')
    rtk_clean = rtk_clean.sort_values('datetime')
    
    synchronized_smartphone = []
    synchronized_rtk = []
    
    for _, smartphone_row in smartphone_clean.iterrows():
        smartphone_time = smartphone_row['datetime']
        
        # Find closest RTK measurement
        time_diffs = np.abs((rtk_clean['datetime'] - smartphone_time).dt.total_seconds())
        min_diff_idx = time_diffs.idxmin()
        min_diff = time_diffs.loc[min_diff_idx]
        
        if min_diff <= max_time_diff_seconds:
            synchronized_smartphone.append(smartphone_row)
            synchronized_rtk.append(rtk_clean.loc[min_diff_idx])
    
    if not synchronized_smartphone:
        warnings.warn("No synchronized measurements found")
        return pd.DataFrame(), pd.DataFrame()
    
    sync_smartphone_df = pd.DataFrame(synchronized_smartphone).reset_index(drop=True)
    sync_rtk_df = pd.DataFrame(synchronized_rtk).reset_index(drop=True)
    
    print(f"Synchronized {len(sync_smartphone_df)} measurement pairs")
    
    return sync_smartphone_df, sync_rtk_df

def compute_absolute_errors(smartphone_df: pd.DataFrame, rtk_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Compute absolute errors between smartphone and RTK measurements.
    
    Args:
        smartphone_df: Synchronized smartphone measurements
        rtk_df: Synchronized RTK measurements
        
    Returns:
        Dictionary with error statistics
    """
    results = {
        'num_comparisons': len(smartphone_df),
        'horizontal_errors_m': [],
        'vertical_errors_m': [],
        'rms_horizontal_m': 0.0,
        'rms_vertical_m': 0.0,
        'cep50_m': 0.0,
        'cep95_m': 0.0,
        'mean_horizontal_error_m': 0.0,
        'mean_vertical_error_m': 0.0,
        'std_horizontal_error_m': 0.0,
        'std_vertical_error_m': 0.0,
        'max_horizontal_error_m': 0.0,
        'max_vertical_error_m': 0.0
    }
    
    if len(smartphone_df) == 0 or len(rtk_df) == 0:
        return results
    
    # Calculate horizontal errors
    # Convert to meters using approximate conversion
    lat_errors_m = (smartphone_df['latitude_deg'] - rtk_df['latitude_deg']) * 111000
    lon_errors_m = (smartphone_df['longitude_deg'] - rtk_df['longitude_deg']) * 111000 * np.cos(np.radians(rtk_df['latitude_deg'].mean()))
    
    horizontal_errors = np.sqrt(lat_errors_m**2 + lon_errors_m**2)
    results['horizontal_errors_m'] = horizontal_errors.tolist()
    
    # Calculate vertical errors
    if 'altitude_m' in smartphone_df.columns and 'altitude_m' in rtk_df.columns:
        vertical_errors = smartphone_df['altitude_m'] - rtk_df['altitude_m']
        results['vertical_errors_m'] = vertical_errors.tolist()
        
        # Vertical statistics
        results['rms_vertical_m'] = np.sqrt(np.mean(vertical_errors**2))
        results['mean_vertical_error_m'] = vertical_errors.mean()
        results['std_vertical_error_m'] = vertical_errors.std()
        results['max_vertical_error_m'] = np.abs(vertical_errors).max()
    
    # Horizontal statistics
    results['rms_horizontal_m'] = np.sqrt(np.mean(horizontal_errors**2))
    results['mean_horizontal_error_m'] = horizontal_errors.mean()
    results['std_horizontal_error_m'] = horizontal_errors.std()
    results['max_horizontal_error_m'] = horizontal_errors.max()
    
    # Circular Error Probable (CEP)
    results['cep50_m'] = np.percentile(horizontal_errors, 50)
    results['cep95_m'] = np.percentile(horizontal_errors, 95)
    
    return results

def generate_error_statistics_by_environment(smartphone_data: Dict[str, pd.DataFrame], 
                                           rtk_data: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
    """
    Generate error statistics for each environment.
    
    Args:
        smartphone_data: Dictionary of smartphone data by site
        rtk_data: Dictionary of RTK data by site
        
    Returns:
        Dictionary of error statistics by site
    """
    site_errors = {}
    
    for site_name in smartphone_data.keys():
        if site_name not in rtk_data:
            warnings.warn(f"No RTK reference data for site {site_name}")
            continue
        
        smartphone_df = smartphone_data[site_name]
        rtk_df = rtk_data[site_name]
        
        # Synchronize measurements
        sync_smartphone, sync_rtk = synchronize_measurements(smartphone_df, rtk_df)
        
        if len(sync_smartphone) == 0:
            warnings.warn(f"No synchronized measurements for site {site_name}")
            continue
        
        # Compute errors
        errors = compute_absolute_errors(sync_smartphone, sync_rtk)
        errors['site_name'] = site_name
        
        site_errors[site_name] = errors
        
        print(f"Site {site_name}:")
        print(f"  RMS Horizontal: {errors['rms_horizontal_m']:.2f} m")
        print(f"  RMS Vertical: {errors['rms_vertical_m']:.2f} m")
        print(f"  CEP50: {errors['cep50_m']:.2f} m")
        print(f"  CEP95: {errors['cep95_m']:.2f} m")
    
    return site_errors

def generate_difference_maps(errors: Dict[str, Dict], output_path: str) -> None:
    """
    Generate difference maps showing smartphone vs RTK errors.
    
    Args:
        errors: Dictionary of error statistics by site
        output_path: Output directory path
    """
    output_dir = Path(output_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate error comparison plot
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    
    site_names = list(errors.keys())
    colors = ['green', 'blue', 'orange', 'red', 'darkgreen', 'purple']
    
    # Plot 1: RMS Horizontal Errors
    ax1 = axes[0, 0]
    rms_horizontal = [errors[site]['rms_horizontal_m'] for site in site_names]
    bars1 = ax1.bar(site_names, rms_horizontal, color=colors[:len(site_names)])
    ax1.set_ylabel('RMS Horizontal Error (m)')
    ax1.set_title('RMS Horizontal Error by Site')
    ax1.tick_params(axis='x', rotation=45)
    
    # Add value labels on bars
    for bar, value in zip(bars1, rms_horizontal):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                f'{value:.2f}', ha='center', va='bottom')
    
    # Plot 2: RMS Vertical Errors
    ax2 = axes[0, 1]
    rms_vertical = [errors[site]['rms_vertical_m'] for site in site_names]
    bars2 = ax2.bar(site_names, rms_vertical, color=colors[:len(site_names)])
    ax2.set_ylabel('RMS Vertical Error (m)')
    ax2.set_title('RMS Vertical Error by Site')
    ax2.tick_params(axis='x', rotation=45)
    
    for bar, value in zip(bars2, rms_vertical):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                f'{value:.2f}', ha='center', va='bottom')
    
    # Plot 3: CEP50 vs CEP95
    ax3 = axes[1, 0]
    cep50 = [errors[site]['cep50_m'] for site in site_names]
    cep95 = [errors[site]['cep95_m'] for site in site_names]
    
    x = np.arange(len(site_names))
    width = 0.35
    
    bars3a = ax3.bar(x - width/2, cep50, width, label='CEP50', color='lightblue')
    bars3b = ax3.bar(x + width/2, cep95, width, label='CEP95', color='darkblue')
    
    ax3.set_ylabel('Circular Error Probable (m)')
    ax3.set_title('CEP50 vs CEP95 by Site')
    ax3.set_xticks(x)
    ax3.set_xticklabels(site_names, rotation=45)
    ax3.legend()
    
    # Plot 4: Error Distribution (box plot)
    ax4 = axes[1, 1]
    horizontal_errors_data = [errors[site]['horizontal_errors_m'] for site in site_names]
    
    box_plot = ax4.boxplot(horizontal_errors_data, labels=site_names, patch_artist=True)
    
    # Color the boxes
    for patch, color in zip(box_plot['boxes'], colors[:len(site_names)]):
        patch.set_facecolor(color)
        patch.set_alpha(0.7)
    
    ax4.set_ylabel('Horizontal Error (m)')
    ax4.set_title('Horizontal Error Distribution by Site')
    ax4.tick_params(axis='x', rotation=45)
    
    plt.tight_layout()
    plt.savefig(output_dir / 'rtk_comparison_errors.png', dpi=300, bbox_inches='tight')
    plt.close()
    
    # Generate individual site error plots
    for site_name, site_errors in errors.items():
        if not site_errors['horizontal_errors_m']:
            continue
            
        fig, axes = plt.subplots(2, 2, figsize=(12, 10))
        
        horizontal_errors = np.array(site_errors['horizontal_errors_m'])
        vertical_errors = np.array(site_errors['vertical_errors_m']) if site_errors['vertical_errors_m'] else np.array([])
        
        # Horizontal error histogram
        axes[0, 0].hist(horizontal_errors, bins=20, alpha=0.7, color='blue', edgecolor='black')
        axes[0, 0].axvline(site_errors['rms_horizontal_m'], color='red', linestyle='--', 
                          label=f'RMS: {site_errors["rms_horizontal_m"]:.2f} m')
        axes[0, 0].set_xlabel('Horizontal Error (m)')
        axes[0, 0].set_ylabel('Frequency')
        axes[0, 0].set_title(f'{site_name} - Horizontal Error Distribution')
        axes[0, 0].legend()
        axes[0, 0].grid(True, alpha=0.3)
        
        # Vertical error histogram
        if len(vertical_errors) > 0:
            axes[0, 1].hist(vertical_errors, bins=20, alpha=0.7, color='green', edgecolor='black')
            axes[0, 1].axvline(site_errors['rms_vertical_m'], color='red', linestyle='--', 
                              label=f'RMS: {site_errors["rms_vertical_m"]:.2f} m')
            axes[0, 1].set_xlabel('Vertical Error (m)')
            axes[0, 1].set_ylabel('Frequency')
            axes[0, 1].set_title(f'{site_name} - Vertical Error Distribution')
            axes[0, 1].legend()
            axes[0, 1].grid(True, alpha=0.3)
        else:
            axes[0, 1].text(0.5, 0.5, 'No vertical data', ha='center', va='center', transform=axes[0, 1].transAxes)
        
        # Error vs time (if available)
        axes[1, 0].plot(horizontal_errors, 'b-', alpha=0.7, label='Horizontal')
        if len(vertical_errors) > 0:
            axes[1, 0].plot(vertical_errors, 'g-', alpha=0.7, label='Vertical')
        axes[1, 0].set_xlabel('Measurement Index')
        axes[1, 0].set_ylabel('Error (m)')
        axes[1, 0].set_title(f'{site_name} - Error vs Time')
        axes[1, 0].legend()
        axes[1, 0].grid(True, alpha=0.3)
        
        # Cumulative error distribution
        sorted_errors = np.sort(horizontal_errors)
        cumulative_prob = np.arange(1, len(sorted_errors) + 1) / len(sorted_errors) * 100
        
        axes[1, 1].plot(sorted_errors, cumulative_prob, 'b-', linewidth=2)
        axes[1, 1].axvline(site_errors['cep50_m'], color='orange', linestyle='--', 
                          label=f'CEP50: {site_errors["cep50_m"]:.2f} m')
        axes[1, 1].axvline(site_errors['cep95_m'], color='red', linestyle='--', 
                          label=f'CEP95: {site_errors["cep95_m"]:.2f} m')
        axes[1, 1].set_xlabel('Horizontal Error (m)')
        axes[1, 1].set_ylabel('Cumulative Probability (%)')
        axes[1, 1].set_title(f'{site_name} - Cumulative Error Distribution')
        axes[1, 1].legend()
        axes[1, 1].grid(True, alpha=0.3)
        
        plt.tight_layout()
        plt.savefig(output_dir / f'{site_name}_error_analysis.png', dpi=300, bbox_inches='tight')
        plt.close()

def export_comparison_results(site_errors: Dict[str, Dict], output_path: str) -> None:
    """
    Export comparison results to CSV.
    
    Args:
        site_errors: Dictionary of error statistics by site
        output_path: Output CSV file path
    """
    if not site_errors:
        return
    
    # Prepare data for CSV export
    rows = []
    for site_name, errors in site_errors.items():
        row = {
            'site_name': site_name,
            'num_comparisons': errors['num_comparisons'],
            'rms_horizontal_m': errors['rms_horizontal_m'],
            'rms_vertical_m': errors['rms_vertical_m'],
            'cep50_m': errors['cep50_m'],
            'cep95_m': errors['cep95_m'],
            'mean_horizontal_error_m': errors['mean_horizontal_error_m'],
            'mean_vertical_error_m': errors['mean_vertical_error_m'],
            'std_horizontal_error_m': errors['std_horizontal_error_m'],
            'std_vertical_error_m': errors['std_vertical_error_m'],
            'max_horizontal_error_m': errors['max_horizontal_error_m'],
            'max_vertical_error_m': errors['max_vertical_error_m']
        }
        rows.append(row)
    
    df_export = pd.DataFrame(rows)
    df_export.to_csv(output_path, index=False, float_format='%.3f')
    print(f"RTK comparison results exported to: {output_path}")

def main_rtk_comparison(smartphone_data_path: str, rtk_data_path: str, output_path: str) -> None:
    """
    Main function for RTK comparison analysis.
    
    Args:
        smartphone_data_path: Path to smartphone data directory
        rtk_data_path: Path to RTK reference data directory
        output_path: Output directory path
    """
    print("=== RTK Reference Comparison ===")
    
    # Load smartphone data (reuse from main pipeline)
    from data_loader import load_all_sites
    smartphone_data = load_all_sites(smartphone_data_path)
    
    # Load RTK reference data
    rtk_data = {}
    rtk_path = Path(rtk_data_path)
    
    for site_dir in rtk_path.iterdir():
        if site_dir.is_dir():
            site_name = site_dir.name
            rtk_files = list(site_dir.glob('*.csv'))
            
            if rtk_files:
                site_dataframes = []
                for rtk_file in rtk_files:
                    try:
                        df = load_reference_data(str(rtk_file))
                        site_dataframes.append(df)
                    except Exception as e:
                        warnings.warn(f"Could not load RTK file {rtk_file}: {str(e)}")
                
                if site_dataframes:
                    rtk_data[site_name] = pd.concat(site_dataframes, ignore_index=True)
    
    print(f"Loaded RTK data from {len(rtk_data)} sites")
    
    # Generate error statistics
    site_errors = generate_error_statistics_by_environment(smartphone_data, rtk_data)
    
    # Generate outputs
    output_dir = Path(output_path)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    generate_difference_maps(site_errors, str(output_dir))
    export_comparison_results(site_errors, str(output_dir / 'rtk_comparison_results.csv'))
    
    print(f"RTK comparison results saved to: {output_dir}")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) != 4:
        print("Usage: python compare_with_reference.py <smartphone_data_path> <rtk_data_path> <output_path>")
        sys.exit(1)
    
    smartphone_path = sys.argv[1]
    rtk_path = sys.argv[2]
    output_path = sys.argv[3]
    
    main_rtk_comparison(smartphone_path, rtk_path, output_path)
