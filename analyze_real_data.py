from scripts.data_loader import load_all_sites
from scripts.statistics_calculator import compute_site_statistics
from scripts.multipath_analyzer import detect_rapid_variations
import pandas as pd

# Charger spécifiquement le fichier réel
df = pd.read_csv('data/raw/REAL_TEST/real_gnss_data.csv')
df['datetime'] = pd.to_datetime(df['datetime'])

print('=== ANALYSE DE VOS DONNEES GNSS REELLES ===')
print(f'Nombre de points: {len(df)}')
print(f'Duree: {df.datetime.max() - df.datetime.min()}')
print(f'Position moyenne: {df.latitude_deg.mean():.6f}, {df.longitude_deg.mean():.6f}')
print(f'Altitude moyenne: {df.altitude_m.mean():.1f} m')
print(f'Precision moyenne: {df.accuracy_m.mean():.1f} m')

# Calculer statistiques
stats = compute_site_statistics(df, 'REAL_TEST')
print(f'RMS Horizontal: {stats["rms_horizontal_m"]:.2f} m')
print(f'RMS Vertical: {stats["rms_vertical_m"]:.2f} m')
print(f'Score qualite: {stats["data_quality_score"]:.1f}/100')
print(f'Ellipse 95%: {stats["dispersion_95_area_m2"]:.1f} m²')

# Analyser multitrajets
multipath = detect_rapid_variations(df)
print(f'Multitrajets detectes: {multipath["rapid_jumps_detected"]}')
print(f'Severite: {multipath["multipath_severity"]}')
print(f'Sauts position: {multipath["num_position_jumps"]}')
print(f'Distance max saut: {multipath["max_jump_distance_m"]:.1f} m')

print('\n=== INTERPRETATION ===')
if stats["rms_horizontal_m"] < 5:
    print('Precision horizontale: EXCELLENTE')
elif stats["rms_horizontal_m"] < 10:
    print('Precision horizontale: BONNE')
else:
    print('Precision horizontale: MOYENNE')

if multipath["multipath_severity"] == 'none':
    print('Multitrajets: FAIBLES (environnement favorable)')
elif multipath["multipath_severity"] == 'mild':
    print('Multitrajets: MODERES')
else:
    print('Multitrajets: ELEVES (environnement difficile)')
