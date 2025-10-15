#!/usr/bin/env python3
"""
Validation simple des données de test générées.
"""

import pandas as pd
import numpy as np
from pathlib import Path

def validate_dataset(df, env_type):
    """Valide un dataset selon les critères attendus."""
    validation = {
        'env_type': env_type,
        'points': len(df),
        'duration': str(df.datetime.max() - df.datetime.min()),
        'valid': True,
        'issues': []
    }
    
    # Critères de validation
    if len(df) < 300:  # 5 min à 1Hz minimum
        validation['issues'].append(f"Trop peu de points: {len(df)}")
        validation['valid'] = False
    
    # Vérification des coordonnées
    lat_std = df.latitude_deg.std()
    lon_std = df.longitude_deg.std()
    if lat_std > 0.01 or lon_std > 0.01:  # Variation excessive
        validation['issues'].append(f"Variation position excessive: lat={lat_std:.6f}, lon={lon_std:.6f}")
    
    # Vérification des caractéristiques par environnement
    accuracy_mean = df.accuracy_m.mean()
    snr_mean = df.snr_avg.mean()
    hdop_mean = df.hdop.mean()
    
    validation['stats'] = {
        'accuracy_mean': accuracy_mean,
        'snr_mean': snr_mean,
        'hdop_mean': hdop_mean,
        'satellites_mean': df.num_sats_used.mean()
    }
    
    # Critères spécifiques par environnement
    if env_type == 'REF_OPEN':
        if accuracy_mean > 10:
            validation['issues'].append(f"Précision REF_OPEN trop faible: {accuracy_mean:.1f}m")
        if snr_mean < 30:
            validation['issues'].append(f"SNR REF_OPEN trop faible: {snr_mean:.1f}")
    
    elif env_type == 'URBAN_CANYON':
        if accuracy_mean < 8:
            validation['issues'].append(f"Précision URBAN_CANYON trop bonne: {accuracy_mean:.1f}m")
        if hdop_mean < 3:
            validation['issues'].append(f"HDOP URBAN_CANYON trop bon: {hdop_mean:.1f}")
    
    elif env_type == 'CANOPY':
        if snr_mean > 35:
            validation['issues'].append(f"SNR CANOPY trop élevé: {snr_mean:.1f}")
    
    return validation

def main():
    """Fonction principale de validation."""
    print("🔍 VALIDATION DES DONNÉES DE TEST GÉNÉRÉES")
    print("=" * 60)
    
    test_dir = Path("data/test_datasets")
    csv_files = list(test_dir.glob("TEST_*.csv"))
    
    if not csv_files:
        print("❌ Aucun fichier de test trouvé")
        return
    
    print(f"📊 Validation de {len(csv_files)} fichiers...")
    
    all_valid = True
    results = []
    
    for csv_file in csv_files:
        # Extraction du type d'environnement
        env_type = csv_file.stem.split('_')[1]
        
        # Chargement des données
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        # Validation
        validation = validate_dataset(df, env_type)
        results.append(validation)
        
        # Affichage
        status = "✅" if validation['valid'] else "❌"
        print(f"\n{status} {csv_file.name}")
        print(f"   Type: {env_type}")
        print(f"   Points: {validation['points']}")
        print(f"   Durée: {validation['duration']}")
        
        stats = validation['stats']
        print(f"   Précision: {stats['accuracy_mean']:.2f} m")
        print(f"   SNR: {stats['snr_mean']:.1f} dB-Hz")
        print(f"   HDOP: {stats['hdop_mean']:.2f}")
        print(f"   Satellites: {stats['satellites_mean']:.1f}")
        
        if validation['issues']:
            print("   ⚠️  Problèmes détectés:")
            for issue in validation['issues']:
                print(f"      - {issue}")
            all_valid = False
    
    # Résumé global
    valid_count = sum(1 for r in results if r['valid'])
    print(f"\n📈 RÉSUMÉ DE VALIDATION")
    print(f"   Fichiers valides: {valid_count}/{len(results)}")
    print(f"   Taux de réussite: {valid_count/len(results)*100:.1f}%")
    
    if all_valid:
        print("✅ TOUS LES DATASETS SONT VALIDES")
        print("🎯 Prêts pour les tests de classification")
    else:
        print("⚠️  CERTAINS DATASETS NÉCESSITENT DES AJUSTEMENTS")
    
    # Statistiques comparatives
    print(f"\n📊 COMPARAISON PAR ENVIRONNEMENT")
    print("Env\t\tPrécision\tSNR\tHDOP\tSats")
    print("-" * 50)
    
    for result in results:
        env = result['env_type'][:12]
        stats = result['stats']
        print(f"{env}\t{stats['accuracy_mean']:.1f}m\t\t{stats['snr_mean']:.1f}\t{stats['hdop_mean']:.1f}\t{stats['satellites_mean']:.1f}")

if __name__ == "__main__":
    main()
