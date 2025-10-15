"""
Main analysis pipeline for GNSS campaign.
Orchestrates data loading, analysis, and output generation.
"""

import os
import sys
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from typing import Dict, Any
import warnings
import json

# Import analysis modules
from data_loader import load_all_sites, filter_quality_data
from troposphere_analyzer import detect_troposphere_bias, analyze_altitude_correlation
from ionosphere_analyzer import detect_diurnal_drift, compute_tec_correlation, analyze_scintillation_patterns
from multipath_analyzer import detect_rapid_variations, analyze_periodic_oscillations, compute_snr_statistics, detect_environment_specific_multipath
from statistics_calculator import compute_site_statistics, compute_comparative_statistics, export_statistics_csv
from map_generator import create_comprehensive_map
from agps_analyzer import analyze_agps_complete

def main_analysis_pipeline(base_path: str) -> None:
    """
    Main analysis pipeline for GNSS campaign data.
    
    Args:
        base_path: Base path containing data directories
    """
    print("=== GNSS Campaign Analysis Pipeline ===")
    print(f"Base path: {base_path}")
    
    # Setup paths
    base_path = Path(base_path)
    data_path = base_path / "data" / "raw"
    outputs_path = base_path / "outputs"
    
    # Create output directories if they don't exist
    (outputs_path / "figures").mkdir(parents=True, exist_ok=True)
    (outputs_path / "maps").mkdir(parents=True, exist_ok=True)
    (outputs_path / "metrics").mkdir(parents=True, exist_ok=True)
    (outputs_path / "report").mkdir(parents=True, exist_ok=True)
    
    # Step 1: Load all site data
    print("\n1. Loading site data...")
    site_data = load_all_sites(str(data_path))
    
    if not site_data:
        print("No data found! Please ensure data files are in the correct directories.")
        return
    
    print(f"Loaded data from {len(site_data)} sites:")
    for site_name, df in site_data.items():
        print(f"  - {site_name}: {len(df)} measurements")
    
    # Step 2: Filter data quality
    print("\n2. Filtering data quality...")
    filtered_site_data = {}
    for site_name, df in site_data.items():
        filtered_df = filter_quality_data(df, max_accuracy=50.0, max_hdop=10.0)
        filtered_site_data[site_name] = filtered_df
        print(f"  - {site_name}: {len(filtered_df)} measurements after filtering")
    
    # Step 3: Analyze each site
    print("\n3. Analyzing sites...")
    site_analyses = {}
    site_statistics = {}
    
    for site_name, df in filtered_site_data.items():
        print(f"\n  Analyzing {site_name}...")
        
        # Compute site statistics
        site_stats = compute_site_statistics(df, site_name)
        site_statistics[site_name] = site_stats
        
        # Analyze phenomena
        analysis = {
            'site_name': site_name,
            'troposphere': {},
            'ionosphere': {},
            'multipath': {}
        }
        
        # Tropospheric analysis
        if len(df) > 10:
            analysis['troposphere'] = {
                'bias_analysis': detect_troposphere_bias(df),
                'altitude_correlation': analyze_altitude_correlation(df)
            }
        
        # Ionospheric analysis
        if len(df) > 20:
            analysis['ionosphere'] = {
                'diurnal_drift': detect_diurnal_drift(df),
                'tec_correlation': compute_tec_correlation(df),
                'scintillation': analyze_scintillation_patterns(df)
            }
        
        # Multipath analysis
        if len(df) > 10:
            analysis['multipath'] = {
                'rapid_variations': detect_rapid_variations(df),
                'periodic_oscillations': analyze_periodic_oscillations(df),
                'snr_statistics': compute_snr_statistics(df),
                'environment_specific': detect_environment_specific_multipath(df, site_name)
            }
        
        site_analyses[site_name] = analysis
        
        # Print key results
        print(f"    RMS Horizontal: {site_stats['rms_horizontal_m']:.2f} m")
        print(f"    RMS Vertical: {site_stats['rms_vertical_m']:.2f} m")
        print(f"    Data Quality Score: {site_stats['data_quality_score']:.1f}/100")
    
    # Step 4: Generate outputs
    print("\n4. Generating outputs...")
    generate_all_outputs(filtered_site_data, site_statistics, site_analyses, str(outputs_path))
    
    print("\n=== Analysis Complete ===")
    print(f"Results saved to: {outputs_path}")

def generate_all_outputs(site_data: Dict[str, pd.DataFrame], 
                        site_statistics: Dict[str, Dict],
                        site_analyses: Dict[str, Dict],
                        output_base: str) -> None:
    """
    Generate all output files and visualizations.
    
    Args:
        site_data: Dictionary of site DataFrames
        site_statistics: Dictionary of site statistics
        site_analyses: Dictionary of site analyses
        output_base: Base output directory path
    """
    output_path = Path(output_base)
    
    # Generate figures
    print("  Generating figures...")
    generate_scatter_plots(site_data, str(output_path / "figures"))
    generate_altitude_plots(site_data, str(output_path / "figures"))
    generate_radar_comparison(site_statistics, str(output_path / "figures"))
    generate_dispersion_ellipses_plot(site_statistics, str(output_path / "figures"))
    
    # Generate interactive maps
    print("  Generating interactive maps...")
    create_comprehensive_map(
        site_data, 
        site_statistics, 
        str(output_path / "maps" / "gnss_campaign_map.html")
    )
    
    # Export statistics
    print("  Exporting statistics...")
    export_statistics_csv(site_statistics, str(output_path / "metrics" / "site_statistics.csv"))
    
    # Export detailed analysis results
    export_analysis_json(site_analyses, str(output_path / "metrics" / "detailed_analysis.json"))
    
    # Generate comparative analysis
    comparative_stats = compute_comparative_statistics(site_statistics)
    export_comparative_analysis(comparative_stats, str(output_path / "metrics" / "comparative_analysis.json"))

def generate_scatter_plots(site_data: Dict[str, pd.DataFrame], output_dir: str) -> None:
    """Generate XY scatter plots by site."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    axes = axes.flatten()
    
    colors = ['green', 'blue', 'orange', 'red', 'darkgreen', 'purple']
    site_names = list(site_data.keys())
    
    for i, (site_name, df) in enumerate(site_data.items()):
        if i >= 6:  # Limit to 6 sites
            break
            
        ax = axes[i]
        
        if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns and len(df) > 0:
            # Convert to meters relative to centroid
            lat_center = df['latitude_deg'].mean()
            lon_center = df['longitude_deg'].mean()
            
            x = (df['longitude_deg'] - lon_center) * 111000 * np.cos(np.radians(lat_center))
            y = (df['latitude_deg'] - lat_center) * 111000
            
            # Color by accuracy if available
            if 'accuracy_m' in df.columns:
                scatter = ax.scatter(x, y, c=df['accuracy_m'], cmap='RdYlGn_r', 
                                   alpha=0.6, s=20)
                plt.colorbar(scatter, ax=ax, label='Accuracy (m)')
            else:
                ax.scatter(x, y, color=colors[i], alpha=0.6, s=20)
            
            ax.set_xlabel('East (m)')
            ax.set_ylabel('North (m)')
            ax.set_title(f'{site_name}\n({len(df)} points)')
            ax.grid(True, alpha=0.3)
            ax.axis('equal')
        else:
            ax.text(0.5, 0.5, 'No position data', ha='center', va='center', transform=ax.transAxes)
            ax.set_title(f'{site_name}\n(No data)')
    
    # Hide unused subplots
    for i in range(len(site_data), 6):
        axes[i].set_visible(False)
    
    plt.tight_layout()
    plt.savefig(Path(output_dir) / 'scatter_xy_by_site.png', dpi=300, bbox_inches='tight')
    plt.close()

def generate_altitude_plots(site_data: Dict[str, pd.DataFrame], output_dir: str) -> None:
    """Generate altitude vs time plots."""
    fig, ax = plt.subplots(figsize=(12, 8))
    
    colors = ['green', 'blue', 'orange', 'red', 'darkgreen', 'purple']
    
    for i, (site_name, df) in enumerate(site_data.items()):
        if 'datetime' in df.columns and 'altitude_m' in df.columns and len(df) > 0:
            df_clean = df.dropna(subset=['datetime', 'altitude_m']).sort_values('datetime')
            
            if len(df_clean) > 0:
                ax.plot(df_clean['datetime'], df_clean['altitude_m'], 
                       color=colors[i % len(colors)], label=site_name, alpha=0.7, linewidth=1)
    
    ax.set_xlabel('Time')
    ax.set_ylabel('Altitude (m)')
    ax.set_title('Altitude vs Time by Site')
    ax.legend()
    ax.grid(True, alpha=0.3)
    
    # Rotate x-axis labels
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    plt.savefig(Path(output_dir) / 'altitude_vs_time.png', dpi=300, bbox_inches='tight')
    plt.close()

def generate_radar_comparison(site_statistics: Dict[str, Dict], output_dir: str) -> None:
    """Generate radar chart comparing sites."""
    # Prepare data for radar chart
    metrics = ['rms_horizontal_m', 'data_quality_score']
    site_names = list(site_statistics.keys())
    
    # Extract HDOP and SNR means
    radar_data = {}
    for site_name, stats in site_statistics.items():
        radar_data[site_name] = {
            'RMS Horiz (m)': stats.get('rms_horizontal_m', 0),
            'Quality Score': stats.get('data_quality_score', 0),
            'HDOP Mean': stats.get('hdop_stats', {}).get('mean', 0),
            'SNR Mean': stats.get('snr_stats', {}).get('mean', 0),
            'Satellites': stats.get('satellite_stats', {}).get('used', {}).get('mean', 0)
        }
    
    # Create radar chart
    fig, ax = plt.subplots(figsize=(10, 10), subplot_kw=dict(projection='polar'))
    
    metrics_labels = list(radar_data[site_names[0]].keys())
    num_metrics = len(metrics_labels)
    
    # Angles for each metric
    angles = [n / float(num_metrics) * 2 * np.pi for n in range(num_metrics)]
    angles += angles[:1]  # Complete the circle
    
    colors = ['green', 'blue', 'orange', 'red', 'darkgreen', 'purple']
    
    for i, site_name in enumerate(site_names):
        values = []
        for metric in metrics_labels:
            val = radar_data[site_name][metric]
            # Normalize values for radar chart
            if metric == 'RMS Horiz (m)':
                val = max(0, 10 - val)  # Invert so higher is better
            elif metric == 'Quality Score':
                val = val / 10  # Scale to 0-10
            elif metric == 'HDOP Mean':
                val = max(0, 10 - val)  # Invert so lower HDOP is better
            elif metric == 'SNR Mean':
                val = val / 5  # Scale to reasonable range
            elif metric == 'Satellites':
                val = val  # Keep as is
            
            values.append(val)
        
        values += values[:1]  # Complete the circle
        
        ax.plot(angles, values, 'o-', linewidth=2, label=site_name, color=colors[i % len(colors)])
        ax.fill(angles, values, alpha=0.25, color=colors[i % len(colors)])
    
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(metrics_labels)
    ax.set_ylim(0, 10)
    ax.set_title('Site Comparison - Radar Chart', size=16, y=1.1)
    ax.legend(loc='upper right', bbox_to_anchor=(1.3, 1.0))
    ax.grid(True)
    
    plt.tight_layout()
    plt.savefig(Path(output_dir) / 'radar_comparison.png', dpi=300, bbox_inches='tight')
    plt.close()

def generate_dispersion_ellipses_plot(site_statistics: Dict[str, Dict], output_dir: str) -> None:
    """Generate plot showing dispersion ellipses for all sites."""
    fig, ax = plt.subplots(figsize=(12, 10))
    
    colors = ['green', 'blue', 'orange', 'red', 'darkgreen', 'purple']
    
    for i, (site_name, stats) in enumerate(site_statistics.items()):
        ellipse_data = stats.get('dispersion_ellipse', {})
        
        if ellipse_data and ellipse_data.get('semi_major_axis_m', 0) > 0:
            center_lat = ellipse_data.get('center_lat', 0)
            center_lon = ellipse_data.get('center_lon', 0)
            
            # Convert to relative coordinates (meters)
            if i == 0:  # Use first site as reference
                ref_lat, ref_lon = center_lat, center_lon
            
            x_center = (center_lon - ref_lon) * 111000 * np.cos(np.radians(ref_lat))
            y_center = (center_lat - ref_lat) * 111000
            
            # Create ellipse
            ellipse = patches.Ellipse(
                (x_center, y_center),
                ellipse_data['semi_major_axis_m'] * 2,
                ellipse_data['semi_minor_axis_m'] * 2,
                angle=ellipse_data.get('orientation_deg', 0),
                linewidth=2,
                edgecolor=colors[i % len(colors)],
                facecolor=colors[i % len(colors)],
                alpha=0.3,
                label=f"{site_name} ({ellipse_data.get('area_m2', 0):.1f} m²)"
            )
            
            ax.add_patch(ellipse)
            
            # Add center point
            ax.plot(x_center, y_center, 'o', color=colors[i % len(colors)], markersize=8)
    
    ax.set_xlabel('East (m)')
    ax.set_ylabel('North (m)')
    ax.set_title('95% Confidence Ellipses by Site')
    ax.legend()
    ax.grid(True, alpha=0.3)
    ax.axis('equal')
    
    plt.tight_layout()
    plt.savefig(Path(output_dir) / 'dispersion_ellipses.png', dpi=300, bbox_inches='tight')
    plt.close()

def export_analysis_json(site_analyses: Dict[str, Dict], output_path: str) -> None:
    """Export detailed analysis results to JSON."""
    # Convert numpy types to native Python types for JSON serialization
    def convert_numpy(obj):
        if isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif isinstance(obj, dict):
            return {key: convert_numpy(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [convert_numpy(item) for item in obj]
        else:
            return obj
    
    converted_analyses = convert_numpy(site_analyses)
    
    with open(output_path, 'w') as f:
        json.dump(converted_analyses, f, indent=2, default=str)

def export_comparative_analysis(comparative_stats: Dict[str, Any], output_path: str) -> None:
    """Export comparative analysis to JSON."""
    with open(output_path, 'w') as f:
        json.dump(comparative_stats, f, indent=2, default=str)

if __name__ == "__main__":
    # Default to current directory if no argument provided
    if len(sys.argv) > 1:
        base_path = sys.argv[1]
    else:
        base_path = os.getcwd()
    
    main_analysis_pipeline(base_path)
