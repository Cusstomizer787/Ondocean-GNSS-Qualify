"""
Map generator module for GNSS campaign analysis.
Creates interactive maps with IGN tiles and measurement visualizations.
"""

import folium
import pandas as pd
import numpy as np
from typing import Dict, Any, Tuple, List
import json
import warnings

# IGN API configuration
# Pour obtenir une clé API IGN gratuite :
# 1. Aller sur https://geoservices.ign.fr/
# 2. Créer un compte
# 3. Créer une nouvelle application
# 4. Sélectionner les couches WMTS nécessaires
# 5. Remplacer la clé ci-dessous
IGN_API_KEY = "choisirgeoportail"  # Clé publique limitée - remplacer par votre clé
IGN_WMTS_URL = "https://wxs.ign.fr/{apikey}/geoportail/wmts?SERVICE=WMTS&REQUEST=GetTile&VERSION=1.0.0&LAYER=GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2&STYLE=normal&FORMAT=image/png&TILEMATRIXSET=PM&TILEMATRIX={z}&TILEROW={y}&TILECOL={x}"

def create_base_map(center_coords: Tuple[float, float], zoom_start: int = 13) -> folium.Map:
    """
    Create base map with IGN tiles.
    
    Args:
        center_coords: (latitude, longitude) for map center
        zoom_start: Initial zoom level
        
    Returns:
        Folium map object with IGN base layer
    """
    # Create base map
    m = folium.Map(
        location=center_coords,
        zoom_start=zoom_start,
        tiles=None  # We'll add custom tiles
    )
    
    # Add IGN Plan v2 tiles
    try:
        ign_url_template = IGN_WMTS_URL.replace("{apikey}", IGN_API_KEY)
        
        folium.raster_layers.TileLayer(
            tiles=ign_url_template,
            attr='&copy; <a href="https://www.ign.fr/">IGN</a>',
            name='IGN Plan',
            overlay=False,
            control=True
        ).add_to(m)
    except Exception as e:
        warnings.warn(f"Could not load IGN tiles: {str(e)}. Using fallback.")
    
    # Add OpenStreetMap as fallback
    folium.raster_layers.TileLayer(
        tiles='OpenStreetMap',
        name='OpenStreetMap',
        overlay=False,
        control=True
    ).add_to(m)
    
    # Add satellite imagery as option
    folium.raster_layers.TileLayer(
        tiles='https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
        attr='&copy; <a href="https://www.esri.com/">Esri</a>',
        name='Satellite',
        overlay=False,
        control=True
    ).add_to(m)
    
    # Add layer control
    folium.LayerControl().add_to(m)
    
    return m

def add_measurement_points(map_obj: folium.Map, df: pd.DataFrame, env_type: str, 
                          color_map: Dict[str, str] = None) -> None:
    """
    Add measurement points to the map.
    
    Args:
        map_obj: Folium map object
        df: DataFrame with GNSS measurements
        env_type: Environment type for this dataset
        color_map: Dictionary mapping environment types to colors
    """
    if color_map is None:
        color_map = {
            'REF_OPEN': 'green',
            'PORT_METAL': 'blue',
            'URBAN_MED': 'orange',
            'URBAN_CANYON': 'red',
            'CANOPY': 'darkgreen',
            'PLATEAU_DRY': 'purple'
        }
    
    if 'latitude_deg' not in df.columns or 'longitude_deg' not in df.columns:
        return
    
    df_clean = df.dropna(subset=['latitude_deg', 'longitude_deg'])
    if len(df_clean) == 0:
        return
    
    color = color_map.get(env_type, 'gray')
    
    # Create feature group for this environment
    feature_group = folium.FeatureGroup(name=f'{env_type} ({len(df_clean)} points)')
    
    # Add individual points (sample if too many)
    max_points = 500  # Limit for performance
    if len(df_clean) > max_points:
        df_sample = df_clean.sample(n=max_points, random_state=42)
        warnings.warn(f"Sampling {max_points} points from {len(df_clean)} for {env_type}")
    else:
        df_sample = df_clean
    
    for idx, row in df_sample.iterrows():
        # Create popup content
        popup_content = f"""
        <b>Site:</b> {env_type}<br>
        <b>Time:</b> {row.get('datetime', 'N/A')}<br>
        <b>Lat:</b> {row['latitude_deg']:.6f}<br>
        <b>Lon:</b> {row['longitude_deg']:.6f}<br>
        <b>Alt:</b> {row.get('altitude_m', 'N/A')} m<br>
        <b>Accuracy:</b> {row.get('accuracy_m', 'N/A')} m<br>
        <b>HDOP:</b> {row.get('hdop', 'N/A')}<br>
        <b>SNR:</b> {row.get('snr_avg', 'N/A')} dB-Hz<br>
        <b>Satellites:</b> {row.get('num_sats_used', 'N/A')}
        """
        
        # Determine marker size based on accuracy
        accuracy = row.get('accuracy_m', 10)
        if accuracy <= 5:
            radius = 3
            opacity = 0.8
        elif accuracy <= 15:
            radius = 5
            opacity = 0.6
        else:
            radius = 7
            opacity = 0.4
        
        folium.CircleMarker(
            location=[row['latitude_deg'], row['longitude_deg']],
            radius=radius,
            popup=folium.Popup(popup_content, max_width=300),
            color=color,
            fillColor=color,
            fillOpacity=opacity,
            weight=2
        ).add_to(feature_group)
    
    # Add centroid marker
    centroid_lat = df_clean['latitude_deg'].mean()
    centroid_lon = df_clean['longitude_deg'].mean()
    
    folium.Marker(
        location=[centroid_lat, centroid_lon],
        popup=f'{env_type} Centroid',
        icon=folium.Icon(color='white', icon_color=color, icon='bullseye', prefix='fa')
    ).add_to(feature_group)
    
    feature_group.add_to(map_obj)

def add_dispersion_ellipses(map_obj: folium.Map, stats: Dict[str, Any]) -> None:
    """
    Add 95% dispersion ellipses to the map.
    
    Args:
        map_obj: Folium map object
        stats: Dictionary with site statistics including ellipse parameters
    """
    color_map = {
        'REF_OPEN': 'green',
        'PORT_METAL': 'blue',
        'URBAN_MED': 'orange',
        'URBAN_CANYON': 'red',
        'CANOPY': 'darkgreen',
        'PLATEAU_DRY': 'purple'
    }
    
    ellipse_group = folium.FeatureGroup(name='95% Dispersion Ellipses')
    
    for site_name, site_stats in stats.items():
        ellipse_data = site_stats.get('dispersion_ellipse', {})
        
        if not ellipse_data or ellipse_data.get('semi_major_axis_m', 0) == 0:
            continue
        
        center_lat = ellipse_data.get('center_lat', 0)
        center_lon = ellipse_data.get('center_lon', 0)
        semi_major = ellipse_data.get('semi_major_axis_m', 0)
        semi_minor = ellipse_data.get('semi_minor_axis_m', 0)
        orientation = ellipse_data.get('orientation_deg', 0)
        
        if center_lat == 0 or center_lon == 0:
            continue
        
        # Generate ellipse points
        ellipse_points = generate_ellipse_points(
            center_lat, center_lon, semi_major, semi_minor, orientation
        )
        
        # Only add ellipse if we have valid points
        if ellipse_points and len(ellipse_points) > 2:
            color = color_map.get(site_name, 'gray')
            
            # Add ellipse as polygon
            folium.Polygon(
                locations=ellipse_points,
                color=color,
                weight=2,
                fillColor=color,
                fillOpacity=0.1,
                popup=f'{site_name} - 95% Confidence Ellipse<br>Area: {ellipse_data.get("area_m2", 0):.1f} m²'
            ).add_to(ellipse_group)
    
    ellipse_group.add_to(map_obj)

def generate_ellipse_points(center_lat: float, center_lon: float, 
                           semi_major_m: float, semi_minor_m: float, 
                           orientation_deg: float, num_points: int = 50) -> List[List[float]]:
    """
    Generate points for drawing an ellipse on the map.
    
    Args:
        center_lat: Center latitude
        center_lon: Center longitude
        semi_major_m: Semi-major axis in meters
        semi_minor_m: Semi-minor axis in meters
        orientation_deg: Orientation in degrees
        num_points: Number of points to generate
        
    Returns:
        List of [lat, lon] points
    """
    # Convert orientation to radians
    orientation_rad = np.radians(orientation_deg)
    
    # Generate parametric ellipse points
    t = np.linspace(0, 2 * np.pi, num_points)
    
    # Ellipse in local coordinates
    x_local = semi_major_m * np.cos(t)
    y_local = semi_minor_m * np.sin(t)
    
    # Rotate ellipse
    x_rotated = x_local * np.cos(orientation_rad) - y_local * np.sin(orientation_rad)
    y_rotated = x_local * np.sin(orientation_rad) + y_local * np.cos(orientation_rad)
    
    # Convert to lat/lon offsets (approximate for small distances)
    lat_offset = y_rotated / 111000  # ~111 km per degree latitude
    lon_offset = x_rotated / (111000 * np.cos(np.radians(center_lat)))  # Adjust for longitude
    
    # Generate final points
    points = []
    for i in range(num_points):
        lat = center_lat + lat_offset[i]
        lon = center_lon + lon_offset[i]
        # Convert numpy types to Python float and check for NaN
        lat_val = float(lat)
        lon_val = float(lon)
        if not (np.isnan(lat_val) or np.isnan(lon_val)):
            points.append([lat_val, lon_val])
    
    return points

def add_measurement_tracks(map_obj: folium.Map, df: pd.DataFrame, env_type: str,
                          color_map: Dict[str, str] = None) -> None:
    """
    Add measurement tracks (time-ordered paths) to the map.
    
    Args:
        map_obj: Folium map object
        df: DataFrame with GNSS measurements
        env_type: Environment type
        color_map: Color mapping for environments
    """
    if color_map is None:
        color_map = {
            'REF_OPEN': 'green',
            'PORT_METAL': 'blue',
            'URBAN_MED': 'orange',
            'URBAN_CANYON': 'red',
            'CANOPY': 'darkgreen',
            'PLATEAU_DRY': 'purple'
        }
    
    if 'datetime' not in df.columns or 'latitude_deg' not in df.columns or 'longitude_deg' not in df.columns:
        return
    
    df_clean = df.dropna(subset=['datetime', 'latitude_deg', 'longitude_deg']).copy()
    if len(df_clean) < 2:
        return
    
    # Sort by time
    df_clean = df_clean.sort_values('datetime')
    
    # Create track points
    track_points = []
    for _, row in df_clean.iterrows():
        track_points.append([row['latitude_deg'], row['longitude_deg']])
    
    color = color_map.get(env_type, 'gray')
    
    # Add track as polyline
    track_group = folium.FeatureGroup(name=f'{env_type} Track')
    
    folium.PolyLine(
        locations=track_points,
        color=color,
        weight=3,
        opacity=0.7,
        popup=f'{env_type} Measurement Track'
    ).add_to(track_group)
    
    # Add start and end markers
    if len(track_points) > 0:
        folium.Marker(
            location=track_points[0],
            popup=f'{env_type} - Start',
            icon=folium.Icon(color='green', icon='play', prefix='fa')
        ).add_to(track_group)
        
        folium.Marker(
            location=track_points[-1],
            popup=f'{env_type} - End',
            icon=folium.Icon(color='red', icon='stop', prefix='fa')
        ).add_to(track_group)
    
    track_group.add_to(map_obj)

def add_accuracy_heatmap(map_obj: folium.Map, df: pd.DataFrame) -> None:
    """
    Add accuracy heatmap overlay to the map.
    
    Args:
        map_obj: Folium map object
        df: DataFrame with GNSS measurements
    """
    if 'latitude_deg' not in df.columns or 'longitude_deg' not in df.columns or 'accuracy_m' not in df.columns:
        return
    
    df_clean = df.dropna(subset=['latitude_deg', 'longitude_deg', 'accuracy_m'])
    if len(df_clean) == 0:
        return
    
    # Prepare heatmap data (lat, lon, weight)
    # Use inverse accuracy as weight (higher accuracy = higher weight)
    max_accuracy = df_clean['accuracy_m'].max()
    heatmap_data = []
    
    for _, row in df_clean.iterrows():
        # Invert accuracy so better accuracy shows as "hotter"
        weight = max_accuracy - row['accuracy_m'] + 1
        heatmap_data.append([row['latitude_deg'], row['longitude_deg'], weight])
    
    # Add heatmap
    from folium.plugins import HeatMap
    
    heatmap_group = folium.FeatureGroup(name='Accuracy Heatmap')
    HeatMap(
        heatmap_data,
        min_opacity=0.2,
        max_zoom=18,
        radius=15,
        blur=10,
        gradient={0.4: 'blue', 0.65: 'lime', 1: 'red'}
    ).add_to(heatmap_group)
    
    heatmap_group.add_to(map_obj)

def save_interactive_map(map_obj: folium.Map, output_path: str) -> None:
    """
    Save interactive map to HTML file.
    
    Args:
        map_obj: Folium map object
        output_path: Path to save HTML file
    """
    try:
        map_obj.save(output_path)
        print(f"Interactive map saved to: {output_path}")
    except Exception as e:
        print(f"Error saving map: {str(e)}")

def create_comprehensive_map(site_data: Dict[str, pd.DataFrame], 
                           site_stats: Dict[str, Dict], 
                           output_path: str,
                           center_coords: Tuple[float, float] = (48.711042, 2.219278)) -> None:
    """
    Create comprehensive map with all sites and analysis results.
    
    Args:
        site_data: Dictionary mapping site names to DataFrames
        site_stats: Dictionary with site statistics
        output_path: Path to save the map
        center_coords: Center coordinates for the map (default: ENSTA Saclay)
    """
    # Create base map
    m = create_base_map(center_coords, zoom_start=12)
    
    # Add measurement points for each site
    for site_name, df in site_data.items():
        if len(df) > 0:
            add_measurement_points(m, df, site_name)
            add_measurement_tracks(m, df, site_name)
    
    # Add dispersion ellipses
    add_dispersion_ellipses(m, site_stats)
    
    # Add accuracy heatmap (combined data)
    if site_data:
        combined_df = pd.concat(site_data.values(), ignore_index=True)
        add_accuracy_heatmap(m, combined_df)
    
    # Add legend
    legend_html = create_map_legend()
    m.get_root().html.add_child(folium.Element(legend_html))
    
    # Save map
    save_interactive_map(m, output_path)

def create_map_legend() -> str:
    """
    Create HTML legend for the map.
    
    Returns:
        HTML string for the legend
    """
    legend_html = '''
    <div style="position: fixed; 
                bottom: 50px; left: 50px; width: 200px; height: 180px; 
                background-color: white; border:2px solid grey; z-index:9999; 
                font-size:14px; padding: 10px">
    <h4>GNSS Campaign Sites</h4>
    <p><i class="fa fa-circle" style="color:green"></i> REF_OPEN (Reference)</p>
    <p><i class="fa fa-circle" style="color:blue"></i> PORT_METAL (Harbor)</p>
    <p><i class="fa fa-circle" style="color:orange"></i> URBAN_MED (Urban Moderate)</p>
    <p><i class="fa fa-circle" style="color:red"></i> URBAN_CANYON (Urban Dense)</p>
    <p><i class="fa fa-circle" style="color:darkgreen"></i> CANOPY (Vegetation)</p>
    <p><i class="fa fa-circle" style="color:purple"></i> PLATEAU_DRY (Plateau)</p>
    <hr>
    <p><small>Marker size indicates accuracy<br>
    Ellipses show 95% confidence</small></p>
    </div>
    '''
    return legend_html
