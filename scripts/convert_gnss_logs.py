"""
Convertisseur de logs GNSS réels vers format CSV standardisé.
Traite les fichiers .txt (Android GNSS Logger) et .nmea vers le format attendu.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timezone
import re
import warnings
from pathlib import Path
from typing import Dict, List, Tuple, Any

def parse_android_gnss_log(file_path: str) -> pd.DataFrame:
    """
    Parse un fichier de log GNSS Android (.txt) vers DataFrame.
    
    Args:
        file_path: Chemin vers le fichier .txt
        
    Returns:
        DataFrame avec les colonnes standardisées
    """
    print(f"Parsing Android GNSS log: {file_path}")
    
    fix_data = []
    status_data = []
    
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if line.startswith('Fix,'):
                # Parse les lignes Fix
                parts = line.split(',')
                if len(parts) >= 12:
                    try:
                        fix_entry = {
                            'provider': parts[1],
                            'latitude_deg': float(parts[2]) if parts[2] else None,
                            'longitude_deg': float(parts[3]) if parts[3] else None,
                            'altitude_m': float(parts[4]) if parts[4] else None,
                            'speed_mps': float(parts[5]) if parts[5] else None,
                            'accuracy_m': float(parts[6]) if parts[6] else None,
                            'bearing_deg': float(parts[7]) if parts[7] else None,
                            'unix_time_ms': int(parts[8]) if parts[8] else None,
                            'vertical_accuracy_m': float(parts[12]) if len(parts) > 12 and parts[12] else None
                        }
                        fix_data.append(fix_entry)
                    except (ValueError, IndexError):
                        continue
            
            elif line.startswith('Status,'):
                # Parse les lignes Status pour info satellites
                parts = line.split(',')
                if len(parts) >= 13:
                    try:
                        status_entry = {
                            'unix_time_ms': int(parts[1]) if parts[1] else None,
                            'signal_count': int(parts[2]) if parts[2] else None,
                            'signal_index': int(parts[3]) if parts[3] else None,
                            'constellation': int(parts[4]) if parts[4] else None,
                            'svid': int(parts[5]) if parts[5] else None,
                            'carrier_freq': float(parts[6]) if parts[6] else None,
                            'cn0_dbhz': float(parts[7]) if parts[7] else None,
                            'azimuth_deg': float(parts[8]) if parts[8] else None,
                            'elevation_deg': float(parts[9]) if parts[9] else None,
                            'used_in_fix': int(parts[10]) if parts[10] else 0,
                            'has_almanac': int(parts[11]) if parts[11] else 0,
                            'has_ephemeris': int(parts[12]) if parts[12] else 0
                        }
                        status_data.append(status_entry)
                    except (ValueError, IndexError):
                        continue
    
    if not fix_data:
        print("Aucune donnée Fix trouvée dans le fichier")
        return pd.DataFrame()
    
    # Convertir en DataFrame
    df_fix = pd.DataFrame(fix_data)
    df_status = pd.DataFrame(status_data)
    
    # Filtrer les Fix valides (avec coordonnées)
    df_fix = df_fix.dropna(subset=['latitude_deg', 'longitude_deg'])
    
    if len(df_fix) == 0:
        print("Aucune position valide trouvée")
        return pd.DataFrame()
    
    # Calculer statistiques satellites par timestamp
    if len(df_status) > 0:
        # Grouper par timestamp pour calculer stats satellites
        sat_stats = []
        for timestamp in df_fix['unix_time_ms'].unique():
            if pd.isna(timestamp):
                continue
                
            # Trouver les status proches dans le temps (±5 secondes)
            time_window = 5000  # 5 secondes en ms
            nearby_status = df_status[
                (df_status['unix_time_ms'] >= timestamp - time_window) &
                (df_status['unix_time_ms'] <= timestamp + time_window)
            ]
            
            if len(nearby_status) > 0:
                # Calculer statistiques
                num_sats_in_view = len(nearby_status)
                num_sats_used = nearby_status['used_in_fix'].sum()
                snr_values = nearby_status['cn0_dbhz'].dropna()
                snr_avg = snr_values.mean() if len(snr_values) > 0 else None
                
                # HDOP approximatif basé sur géométrie satellites
                elevations = nearby_status['elevation_deg'].dropna()
                if len(elevations) > 0:
                    # HDOP simplifié : inversement proportionnel à l'élévation moyenne
                    avg_elevation = elevations.mean()
                    hdop = max(1.0, 10.0 / max(avg_elevation, 10.0))
                else:
                    hdop = None
                
                sat_stats.append({
                    'unix_time_ms': timestamp,
                    'num_sats_in_view': num_sats_in_view,
                    'num_sats_used': num_sats_used,
                    'snr_avg': snr_avg,
                    'hdop': hdop,
                    'vdop': hdop * 1.5 if hdop else None  # VDOP approximatif
                })
        
        # Merger avec les données Fix
        if sat_stats:
            df_sat_stats = pd.DataFrame(sat_stats)
            df_fix = df_fix.merge(df_sat_stats, on='unix_time_ms', how='left')
        else:
            # Ajouter colonnes vides si pas de stats satellites
            df_fix['num_sats_in_view'] = 0
            df_fix['num_sats_used'] = 0
            df_fix['snr_avg'] = None
            df_fix['hdop'] = None
            df_fix['vdop'] = None
    
    # Convertir timestamp Unix vers datetime UTC
    df_fix['datetime'] = pd.to_datetime(df_fix['unix_time_ms'], unit='ms', utc=True)
    
    # Standardiser les colonnes
    df_standard = pd.DataFrame({
        'datetime': df_fix['datetime'],
        'latitude_deg': df_fix['latitude_deg'],
        'longitude_deg': df_fix['longitude_deg'],
        'altitude_m': df_fix['altitude_m'],
        'accuracy_m': df_fix['accuracy_m'],
        'num_sats_used': df_fix.get('num_sats_used', 0),
        'num_sats_in_view': df_fix.get('num_sats_in_view', 0),
        'hdop': df_fix.get('hdop', None),
        'vdop': df_fix.get('vdop', None),
        'snr_avg': df_fix.get('snr_avg', None),
        'env_type': 'UNKNOWN',  # À déterminer selon localisation
        'remarks': f'Converted from {Path(file_path).name}'
    })
    
    print(f"Converti {len(df_standard)} positions valides")
    return df_standard

def parse_rinex_log(file_path: str) -> pd.DataFrame:
    """
    Parse un fichier RINEX (.25o) vers DataFrame.
    
    Args:
        file_path: Chemin vers le fichier RINEX
        
    Returns:
        DataFrame avec les colonnes standardisées
    """
    print(f"Parsing RINEX log: {file_path}")
    
    # Le RINEX contient des observations brutes, pas de positions
    # On retourne un DataFrame vide pour l'instant
    print("RINEX contient des observations brutes - conversion position nécessaire")
    return pd.DataFrame()

def parse_nmea_log(file_path: str) -> pd.DataFrame:
    """
    Parse un fichier NMEA (.nmea) vers DataFrame.
    
    Args:
        file_path: Chemin vers le fichier .nmea
        
    Returns:
        DataFrame avec les colonnes standardisées
    """
    print(f"Parsing NMEA log: {file_path}")
    
    gga_data = []
    gsv_data = []
    
    with open(file_path, 'r') as f:
        for line in f:
            line = line.strip()
            if 'NMEA,$' in line:
                # Extraire la partie NMEA complète
                parts = line.split('NMEA,', 1)
                if len(parts) < 2:
                    continue
                nmea_full = parts[1]
                timestamp_ms = int(nmea_full.split(',')[-1]) if nmea_full.split(',')[-1].isdigit() else None
                nmea_part = nmea_full.rsplit(',', 1)[0]  # Enlever le timestamp
                
                if '$GPGGA' in nmea_part or '$GNGGA' in nmea_part:
                    # Parse GGA pour position
                    parts = nmea_part.split(',')
                    if len(parts) >= 15 and parts[2] and parts[4]:  # Vérifier coordonnées non vides
                        try:
                            # Convertir coordonnées NMEA vers décimales
                            lat_raw = parts[2]
                            lat_dir = parts[3]
                            lon_raw = parts[4]
                            lon_dir = parts[5]
                            
                            if lat_raw and lon_raw:
                                lat_deg = convert_nmea_coord(lat_raw, lat_dir)
                                lon_deg = convert_nmea_coord(lon_raw, lon_dir)
                                
                                altitude = float(parts[9]) if parts[9] else None
                                hdop = float(parts[8]) if parts[8] else None
                                num_sats = int(parts[7]) if parts[7] else 0
                                
                                gga_data.append({
                                    'timestamp_ms': timestamp_ms,
                                    'latitude_deg': lat_deg,
                                    'longitude_deg': lon_deg,
                                    'altitude_m': altitude,
                                    'hdop': hdop,
                                    'num_sats_used': num_sats
                                })
                        except (ValueError, IndexError):
                            continue
                
                elif '$GNRMC' in nmea_part or '$GPRMC' in nmea_part:
                    # Parse RMC pour position alternative
                    parts = nmea_part.split(',')
                    if len(parts) >= 12:
                        try:
                            lat_raw = parts[3]
                            lat_dir = parts[4]
                            lon_raw = parts[5]
                            lon_dir = parts[6]
                            
                            if lat_raw and lon_raw and parts[2] == 'A':  # Status A = valid
                                lat_deg = convert_nmea_coord(lat_raw, lat_dir)
                                lon_deg = convert_nmea_coord(lon_raw, lon_dir)
                                
                                gga_data.append({
                                    'timestamp_ms': timestamp_ms,
                                    'latitude_deg': lat_deg,
                                    'longitude_deg': lon_deg,
                                    'altitude_m': None,  # Pas d'altitude en RMC
                                    'hdop': None,
                                    'num_sats_used': 0
                                })
                        except (ValueError, IndexError):
                            continue
                
                elif '$GPGSV' in nmea_part or '$GLGSV' in nmea_part or '$GAGSV' in nmea_part:
                    # Parse GSV pour info satellites
                    parts = nmea_part.split(',')
                    if len(parts) >= 4:
                        try:
                            total_sats = int(parts[3]) if parts[3] else 0
                            gsv_data.append({
                                'timestamp_ms': timestamp_ms,
                                'total_sats_in_view': total_sats
                            })
                        except (ValueError, IndexError):
                            continue
    
    if not gga_data:
        print("Aucune donnée GGA trouvée dans le fichier NMEA")
        return pd.DataFrame()
    
    # Convertir en DataFrame
    df_gga = pd.DataFrame(gga_data)
    df_gsv = pd.DataFrame(gsv_data)
    
    # Calculer satellites en vue par timestamp
    if len(df_gsv) > 0:
        sat_in_view = df_gsv.groupby('timestamp_ms')['total_sats_in_view'].max().reset_index()
        df_gga = df_gga.merge(sat_in_view, on='timestamp_ms', how='left')
    
    # Convertir timestamp vers datetime
    df_gga['datetime'] = pd.to_datetime(df_gga['timestamp_ms'], unit='ms', utc=True)
    
    # Standardiser
    df_standard = pd.DataFrame({
        'datetime': df_gga['datetime'],
        'latitude_deg': df_gga['latitude_deg'],
        'longitude_deg': df_gga['longitude_deg'],
        'altitude_m': df_gga['altitude_m'],
        'accuracy_m': None,  # Pas disponible en NMEA standard
        'num_sats_used': df_gga['num_sats_used'],
        'num_sats_in_view': df_gga.get('total_sats_in_view', 0),
        'hdop': df_gga['hdop'],
        'vdop': None,  # Pas disponible
        'snr_avg': None,  # Pas disponible
        'env_type': 'UNKNOWN',
        'remarks': f'Converted from {Path(file_path).name}'
    })
    
    print(f"Converti {len(df_standard)} positions NMEA")
    return df_standard

def convert_nmea_coord(coord_str: str, direction: str) -> float:
    """
    Convertit coordonnée NMEA (DDMM.MMMM) vers degrés décimaux.
    
    Args:
        coord_str: Coordonnée format NMEA
        direction: N/S/E/W
        
    Returns:
        Coordonnée en degrés décimaux
    """
    if not coord_str or not direction:
        return None
    
    # Format NMEA : DDMM.MMMM ou DDDMM.MMMM
    if len(coord_str) >= 7:
        if len(coord_str) == 9:  # Longitude DDDMM.MMMM
            degrees = int(coord_str[:3])
            minutes = float(coord_str[3:])
        else:  # Latitude DDMM.MMMM
            degrees = int(coord_str[:2])
            minutes = float(coord_str[2:])
        
        decimal_deg = degrees + minutes / 60.0
        
        # Appliquer direction
        if direction in ['S', 'W']:
            decimal_deg = -decimal_deg
        
        return decimal_deg
    
    return None

def determine_environment_type(lat: float, lon: float) -> str:
    """
    DEPRECATED: Ancienne méthode de classification géographique rigide.
    Utilisez classify_environment_intelligent() pour une classification améliorée.
    
    Args:
        lat: Latitude
        lon: Longitude
        
    Returns:
        Type d'environnement (méthode legacy)
    """
    import warnings
    warnings.warn(
        "determine_environment_type() is deprecated. Use classify_environment_intelligent() instead.",
        DeprecationWarning,
        stacklevel=2
    )
    
    # Coordonnées approximatives région Saclay (legacy)
    if 48.70 <= lat <= 48.73 and 2.20 <= lon <= 2.25:
        # Zone ENSTA/Saclay
        if abs(lat - 48.711042) < 0.001 and abs(lon - 2.219278) < 0.001:
            return 'REF_OPEN'
        else:
            return 'PLATEAU_DRY'
    elif 48.72 <= lat <= 48.73 and 2.26 <= lon <= 2.28:
        # Zone Massy-Palaiseau
        return 'PORT_METAL'
    elif 48.70 <= lat <= 48.72 and 2.20 <= lon <= 2.25:
        # Zone urbaine Palaiseau
        return 'URBAN_MED'
    else:
        return 'UNKNOWN'


def classify_environment_intelligent(df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
    """
    Classification intelligente d'environnement utilisant le nouveau système.
    
    Args:
        df: DataFrame avec données GNSS
        lat: Latitude moyenne
        lon: Longitude moyenne
        
    Returns:
        Dictionnaire avec résultat de classification détaillé
    """
    try:
        import sys
        sys.path.append(str(Path(__file__).parent))
        from intelligent_classifier import classify_site_complete
        
        # Configuration par défaut
        config_path = Path(__file__).parent.parent / "config" / "geographic_zones.yaml"
        
        # Classification complète
        result = classify_site_complete(df, lat, lon, str(config_path))
        
        return result
        
    except ImportError as e:
        warnings.warn(f"Nouveau classificateur non disponible: {e}. Utilisation méthode legacy.")
        return {
            'type': determine_environment_type(lat, lon),
            'confidence': 0.5,
            'method': 'legacy_geographic',
            'warning': 'Using deprecated classification method'
        }
    except Exception as e:
        warnings.warn(f"Erreur classification intelligente: {e}. Fallback vers legacy.")
        return {
            'type': determine_environment_type(lat, lon),
            'confidence': 0.3,
            'method': 'legacy_fallback',
            'error': str(e)
        }

def convert_gnss_logs_to_csv(input_dir: str, output_dir: str = None) -> Dict[str, str]:
    """
    Convertit tous les logs GNSS d'un répertoire vers CSV standardisé.
    
    Args:
        input_dir: Répertoire contenant les logs
        output_dir: Répertoire de sortie (optionnel)
        
    Returns:
        Dictionnaire des fichiers convertis
    """
    input_path = Path(input_dir)
    if output_dir:
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
    else:
        output_path = input_path
    
    converted_files = {}
    
    # Traiter fichiers .txt (Android GNSS Logger)
    for txt_file in input_path.glob('*.txt'):
        print(f"\n=== Traitement {txt_file.name} ===")
        
        df = parse_android_gnss_log(str(txt_file))
        if len(df) > 0:
            # Classification intelligente d'environnement
            mean_lat = df['latitude_deg'].mean()
            mean_lon = df['longitude_deg'].mean()
            
            # Utiliser nouveau système de classification
            classification_result = classify_environment_intelligent(df, mean_lat, mean_lon)
            env_type = classification_result.get('type', 'UNKNOWN')
            confidence = classification_result.get('confidence', 0.0)
            method = classification_result.get('method', 'unknown')
            
            df['env_type'] = env_type
            
            # Ajouter métadonnées de classification
            df['classification_confidence'] = confidence
            df['classification_method'] = method
            
            # Nom fichier de sortie
            output_file = output_path / f"{txt_file.stem}_converted.csv"
            df.to_csv(output_file, index=False)
            converted_files[str(txt_file)] = str(output_file)
            
            print(f"[OK] Converti vers: {output_file}")
            print(f"   - {len(df)} positions")
            print(f"   - Environnement detecte: {env_type}")
            print(f"   - Position moyenne: {mean_lat:.6f}, {mean_lon:.6f}")
    
    # Traiter fichiers RINEX (.25o, .obs, etc.)
    for rinex_file in input_path.glob('*.25o'):
        print(f"\n=== Traitement {rinex_file.name} ===")
        df = parse_rinex_log(str(rinex_file))
        if len(df) > 0:
            # Traitement similaire aux autres formats
            pass
    
    # Traiter fichiers .nmea
    for nmea_file in input_path.glob('*.nmea'):
        print(f"\n=== Traitement {nmea_file.name} ===")
        
        df = parse_nmea_log(str(nmea_file))
        if len(df) > 0:
            # Classification intelligente d'environnement
            mean_lat = df['latitude_deg'].mean()
            mean_lon = df['longitude_deg'].mean()
            
            # Utiliser nouveau système de classification
            classification_result = classify_environment_intelligent(df, mean_lat, mean_lon)
            env_type = classification_result.get('type', 'UNKNOWN')
            confidence = classification_result.get('confidence', 0.0)
            method = classification_result.get('method', 'unknown')
            
            df['env_type'] = env_type
            
            # Ajouter métadonnées de classification
            df['classification_confidence'] = confidence
            df['classification_method'] = method
            
            # Nom fichier de sortie
            output_file = output_path / f"{nmea_file.stem}_converted.csv"
            df.to_csv(output_file, index=False)
            converted_files[str(nmea_file)] = str(output_file)
            
            print(f"[OK] Converti vers: {output_file}")
            print(f"   - {len(df)} positions")
            print(f"   - Environnement detecte: {env_type}")
    
    return converted_files

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python convert_gnss_logs.py <input_directory> [output_directory]")
        sys.exit(1)
    
    input_dir = sys.argv[1]
    output_dir = sys.argv[2] if len(sys.argv) > 2 else None
    
    print("=== Convertisseur de logs GNSS ===")
    converted = convert_gnss_logs_to_csv(input_dir, output_dir)
    
    print(f"\n=== Résumé ===")
    print(f"Fichiers convertis: {len(converted)}")
    for input_file, output_file in converted.items():
        print(f"  {Path(input_file).name} -> {Path(output_file).name}")
