from scripts.data_loader import load_all_sites
from scripts.statistics_calculator import compute_site_statistics
from scripts.multipath_analyzer import detect_rapid_variations
from scripts.troposphere_analyzer import detect_troposphere_bias
from scripts.ionosphere_analyzer import detect_diurnal_drift
import pandas as pd
import numpy as np

# Charger le long dataset
df = pd.read_csv('data/raw/LONG_TEST/long_gnss_data.csv')
df['datetime'] = pd.to_datetime(df['datetime'])

print('=== ANALYSE DATASET LONG (2288 POINTS) ===')
print(f'Nombre de points: {len(df)}')
print(f'Duree totale: {df.datetime.max() - df.datetime.min()}')
print(f'Position moyenne: {df.latitude_deg.mean():.6f}, {df.longitude_deg.mean():.6f}')
print(f'Altitude moyenne: {df.altitude_m.mean():.1f} m')
print(f'HDOP moyen: {df.hdop.mean():.1f}')
print(f'Satellites utilises (moy): {df.num_sats_used.mean():.1f}')

# Statistiques de base
stats = compute_site_statistics(df, 'LONG_TEST')
print(f'\n=== PERFORMANCE GNSS ===')
print(f'RMS Horizontal: {stats["rms_horizontal_m"]:.3f} m')
print(f'RMS Vertical: {stats["rms_vertical_m"]:.3f} m')
print(f'Score qualite: {stats["data_quality_score"]:.1f}/100')
print(f'Ellipse 95%: {stats["dispersion_95_area_m2"]:.1f} m²')

# Analyse multitrajets
multipath = detect_rapid_variations(df)
print(f'\n=== MULTITRAJETS ===')
print(f'Detectes: {multipath["rapid_jumps_detected"]}')
print(f'Severite: {multipath["multipath_severity"]}')
print(f'Nombre sauts: {multipath["num_position_jumps"]}')
print(f'Distance max saut: {multipath["max_jump_distance_m"]:.1f} m')

# Analyse troposphere (long dataset permet analyse)
tropo = detect_troposphere_bias(df)
print(f'\n=== TROPOSPHERE ===')
print(f'Biais altitude: {tropo["altitude_bias_m"]:.2f} m')
print(f'Derive lente detectee: {tropo["slow_drift_detected"]}')
print(f'Correlation altitude: {tropo.get("altitude_correlation", 0):.3f}')

# Analyse ionosphere (dataset long = ideal)
iono = detect_diurnal_drift(df)
print(f'\n=== IONOSPHERE ===')
print(f'Derive diurne detectee: {iono.get("diurnal_drift_detected", False)}')
print(f'Amplitude derive: {iono.get("drift_amplitude_m", 0):.2f} m')
print(f'Correlation TEC: {iono.get("tec_correlation", 0):.3f}')

# Analyse temporelle detaillee
print(f'\n=== ANALYSE TEMPORELLE ===')
df_hourly = df.set_index('datetime').resample('H').agg({
    'latitude_deg': 'mean',
    'longitude_deg': 'mean', 
    'altitude_m': 'mean',
    'hdop': 'mean',
    'num_sats_used': 'mean'
}).dropna()

print(f'Donnees par heure:')
for hour, row in df_hourly.iterrows():
    print(f'  {hour.strftime("%H:%M")}: Alt={row.altitude_m:.1f}m, HDOP={row.hdop:.1f}, Sats={row.num_sats_used:.0f}')

# Qualite par periode
print(f'\n=== QUALITE PAR PERIODE ===')
df['hour'] = df['datetime'].dt.hour
quality_by_hour = df.groupby('hour').agg({
    'hdop': 'mean',
    'num_sats_used': 'mean',
    'latitude_deg': 'std',
    'longitude_deg': 'std'
}).round(3)

for hour, row in quality_by_hour.iterrows():
    stability = np.sqrt(row.latitude_deg**2 + row.longitude_deg**2) * 111000  # Conversion en metres
    print(f'  {hour:02d}h: HDOP={row.hdop:.1f}, Sats={row.num_sats_used:.0f}, Stabilite={stability:.1f}m')

print(f'\n=== INTERPRETATION GLOBALE ===')
if stats["rms_horizontal_m"] < 2:
    print('Precision horizontale: EXCELLENTE')
elif stats["rms_horizontal_m"] < 5:
    print('Precision horizontale: BONNE')
else:
    print('Precision horizontale: MOYENNE')

if multipath["multipath_severity"] == 'none':
    print('Multitrajets: FAIBLES (environnement favorable)')
elif multipath["multipath_severity"] == 'mild':
    print('Multitrajets: MODERES')
else:
    print('Multitrajets: ELEVES (environnement difficile)')

if tropo["slow_drift_detected"]:
    print('Troposphere: DERIVE DETECTEE (conditions variables)')
else:
    print('Troposphere: STABLE (conditions homogenes)')

if iono.get("diurnal_drift_detected", False):
    print('Ionosphere: DERIVE DIURNE DETECTEE (activite ionospherique)')
else:
    print('Ionosphere: STABLE (conditions calmes)')

# Recommandations
print(f'\n=== RECOMMANDATIONS ===')
if stats["data_quality_score"] > 70:
    print('- Excellente qualite de donnees pour campagne scientifique')
elif stats["data_quality_score"] > 50:
    print('- Qualite acceptable pour qualification GNSS')
else:
    print('- Qualite limitee, ameliorations necessaires')

if df.hdop.mean() < 3:
    print('- Geometrie satellitaire excellente')
elif df.hdop.mean() < 5:
    print('- Geometrie satellitaire acceptable')
else:
    print('- Geometrie satellitaire a ameliorer')

print(f'- Duree ideale pour analyses ionospheriques: {len(df) > 1800}')
print(f'- Dataset adapte pour etudes temporelles: {len(df) > 1000}')
