from scripts.agps_analyzer import analyze_agps_complete
import pandas as pd

# Analyser vos données réelles pour A-GPS
df = pd.read_csv('data/raw/REAL_TEST/real_gnss_data.csv')
df['datetime'] = pd.to_datetime(df['datetime'])

print('=== ANALYSE A-GPS DE VOS DONNEES ===')
print(f'Dataset: {len(df)} points')
print(f'Premier timestamp: {df.datetime.iloc[0]}')
print(f'Precision initiale: {df.accuracy_m.iloc[0]:.1f} m')

# Analyse complète A-GPS
agps_results = analyze_agps_complete(df)

print(f'\n=== DETECTION A-GPS ===')
print(f'A-GPS detecte: {agps_results["agps_likely_used"]}')
print(f'TTFF (Time To First Fix): {agps_results["ttff_seconds"]:.1f} secondes')
print(f'Precision initiale: {agps_results["initial_accuracy_m"]:.1f} m')
print(f'Amelioration precision: {agps_results["accuracy_improvement_rate"]:.1f}%')

print(f'\n=== INDICATEURS A-GPS ===')
for indicator in agps_results['agps_indicators']:
    print(f'- {indicator}')

print(f'\n=== ASSISTANCE RESEAU ===')
network = agps_results['network_assistance']
print(f'Assistance reseau: {network["network_assistance_detected"]}')
print(f'Type assistance: {network["assistance_type"]}')
print(f'Assistance temps: {network["time_assistance"]}')
print(f'Assistance ephemerides: {network["ephemeris_assistance"]}')
print(f'Assistance almanach: {network["almanac_assistance"]}')

print(f'\n=== COMPARAISON PERFORMANCE ===')
perf = agps_results['performance_comparison']
print(f'Gain performance A-GPS: {perf["agps_performance_gain"]:.1f}%')
print(f'Amelioration TTFF: {perf["ttff_improvement_seconds"]:.1f} secondes')
print(f'Amelioration precision: {perf["accuracy_improvement_percent"]:.1f}%')
print(f'Benefice global: {perf["overall_benefit"]}')

print(f'\n=== RECOMMANDATIONS ===')
for rec in agps_results['recommendations']:
    print(f'- {rec}')

# Analyse du dataset long aussi
print(f'\n' + '='*50)
print('=== ANALYSE A-GPS DATASET LONG ===')

df_long = pd.read_csv('data/raw/LONG_TEST/long_gnss_data.csv')
df_long['datetime'] = pd.to_datetime(df_long['datetime'])

agps_long = analyze_agps_complete(df_long)
print(f'A-GPS detecte (long): {agps_long["agps_likely_used"]}')
print(f'TTFF (long): {agps_long["ttff_seconds"]:.1f} secondes')
print(f'Qualite assistance: {agps_long["assistance_data_quality"]}')

print(f'\n=== COMPARAISON DATASETS ===')
print(f'Dataset court (113 pts): A-GPS = {agps_results["agps_likely_used"]}')
print(f'Dataset long (2288 pts): A-GPS = {agps_long["agps_likely_used"]}')
print(f'Coherence detection: {agps_results["agps_likely_used"] == agps_long["agps_likely_used"]}')
