#!/usr/bin/env python3
"""
Démonstration du système de classification intelligente GNSS.

Usage: python demo_intelligent_classification.py [fichier_csv]

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import sys
import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime

# Ajouter le chemin des scripts
sys.path.insert(0, str(Path(__file__).parent / "scripts"))

from intelligent_classifier import classify_site_complete
from classification_validator import validate_site_classification_complete
from gnss_feature_extractor import GNSSFeatureExtractor


def create_demo_data():
    """Crée des données de démonstration pour différents environnements."""
    demo_datasets = {}
    
    # 1. REF_OPEN - Zone dégagée
    ref_open = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01 10:00:00', periods=100, freq='1S'),
        'latitude_deg': np.random.normal(48.711042, 0.00001, 100),  # Très stable
        'longitude_deg': np.random.normal(2.219278, 0.00001, 100),
        'altitude_m': np.random.normal(150, 1, 100),
        'accuracy_m': np.random.normal(3, 0.5, 100),  # Très précis
        'hdop': np.random.normal(1.2, 0.2, 100),  # Bon HDOP
        'vdop': np.random.normal(1.5, 0.3, 100),
        'num_sats_used': np.random.randint(9, 13, 100),  # Beaucoup de satellites
        'snr_avg': np.random.normal(42, 2, 100)  # SNR élevé et stable
    })
    demo_datasets['REF_OPEN'] = {
        'data': ref_open,
        'coords': (48.711042, 2.219278),
        'description': 'Zone dégagée - Campus ENSTA (conditions optimales)'
    }
    
    # 2. URBAN_CANYON - Canyon urbain
    urban_canyon = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01 14:00:00', periods=100, freq='1S'),
        'latitude_deg': np.random.normal(48.86, 0.0002, 100),  # Plus de variations
        'longitude_deg': np.random.normal(2.35, 0.0002, 100),
        'altitude_m': np.random.normal(50, 8, 100),
        'accuracy_m': np.random.normal(15, 6, 100),  # Moins précis
        'hdop': np.random.normal(4.5, 1.5, 100),  # HDOP dégradé
        'vdop': np.random.normal(5.0, 2.0, 100),
        'num_sats_used': np.random.randint(4, 8, 100),  # Moins de satellites
        'snr_avg': np.random.normal(28, 8, 100)  # SNR variable et plus faible
    })
    
    # Ajouter des sauts de position (multitrajets)
    jump_indices = np.random.choice(100, 15, replace=False)
    urban_canyon.loc[jump_indices, 'latitude_deg'] += np.random.normal(0, 0.0005, 15)
    urban_canyon.loc[jump_indices, 'longitude_deg'] += np.random.normal(0, 0.0005, 15)
    
    demo_datasets['URBAN_CANYON'] = {
        'data': urban_canyon,
        'coords': (48.86, 2.35),
        'description': 'Canyon urbain - Centre Paris (multitrajets sévères)'
    }
    
    # 3. PORT_METAL - Structures métalliques
    port_metal = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01 16:00:00', periods=100, freq='1S'),
        'latitude_deg': np.random.normal(48.724567, 0.0001, 100),
        'longitude_deg': np.random.normal(2.267890, 0.0001, 100),
        'altitude_m': np.random.normal(80, 5, 100),
        'accuracy_m': np.random.normal(8, 3, 100),
        'hdop': np.random.normal(2.8, 0.8, 100),
        'vdop': np.random.normal(3.2, 1.0, 100),
        'num_sats_used': np.random.randint(6, 10, 100),
        'snr_avg': np.random.normal(32, 6, 100)
    })
    
    # Ajouter oscillations périodiques (réflexions eau)
    time_seconds = np.arange(100)
    oscillation = 0.00005 * np.sin(2 * np.pi * time_seconds / 30)  # Période 30s
    port_metal['latitude_deg'] += oscillation
    port_metal['longitude_deg'] += oscillation * 0.7
    
    demo_datasets['PORT_METAL'] = {
        'data': port_metal,
        'coords': (48.724567, 2.267890),
        'description': 'Port métallique - Gare Massy (réflexions périodiques)'
    }
    
    # 4. CANOPY - Sous végétation
    canopy = pd.DataFrame({
        'datetime': pd.date_range('2025-01-01 12:00:00', periods=100, freq='1S'),
        'latitude_deg': np.random.normal(48.71, 0.00008, 100),
        'longitude_deg': np.random.normal(2.25, 0.00008, 100),
        'altitude_m': np.random.normal(120, 4, 100),
        'accuracy_m': np.random.normal(7, 2, 100),
        'hdop': np.random.normal(2.5, 0.6, 100),
        'vdop': np.random.normal(3.0, 0.8, 100),
        'num_sats_used': np.random.randint(5, 9, 100),
        'snr_avg': np.random.normal(25, 5, 100)  # SNR faible (atténuation)
    })
    
    # Simuler interruptions de signal
    dropout_indices = np.random.choice(100, 8, replace=False)
    canopy.loc[dropout_indices, 'snr_avg'] = np.random.normal(15, 3, 8)
    
    demo_datasets['CANOPY'] = {
        'data': canopy,
        'coords': (48.71, 2.25),
        'description': 'Sous végétation - Forêt (atténuation du signal)'
    }
    
    return demo_datasets


def analyze_dataset(name, dataset_info, verbose=True):
    """Analyse un jeu de données avec le nouveau système."""
    data = dataset_info['data']
    coords = dataset_info['coords']
    description = dataset_info['description']
    
    if verbose:
        print(f"\n{'='*60}")
        print(f"ANALYSE: {name}")
        print(f"Description: {description}")
        print(f"Coordonnées: {coords[0]:.6f}, {coords[1]:.6f}")
        print(f"Données: {len(data)} points sur {(data['datetime'].max() - data['datetime'].min()).total_seconds()/60:.1f} minutes")
        print('='*60)
    
    # 1. Classification intelligente
    classification_result = classify_site_complete(data, coords[0], coords[1])
    
    if verbose:
        print(f"\n🎯 CLASSIFICATION INTELLIGENTE:")
        print(f"   Type détecté: {classification_result['type']}")
        print(f"   Confiance: {classification_result['confidence']:.3f}")
        print(f"   Méthode: {classification_result['method']}")
        
        if 'alternatives' in classification_result:
            print(f"   Alternatives:")
            for alt in classification_result['alternatives'][:2]:
                if isinstance(alt, dict) and 'type' in alt:
                    print(f"     - {alt['type']} (score: {alt.get('score', 0):.3f})")
    
    # 2. Validation de la classification
    try:
        validation_result = validate_site_classification_complete(
            data, classification_result['type']
        )
        
        if verbose:
            print(f"\n✅ VALIDATION:")
            print(f"   Validité: {'✓' if validation_result['valid'] else '✗'}")
            print(f"   Confiance validation: {validation_result['confidence']:.3f}")
            
            if validation_result['inconsistencies']:
                print(f"   Incohérences détectées:")
                for inc in validation_result['inconsistencies'][:3]:
                    print(f"     - {inc}")
            
            if validation_result['recommendations']:
                print(f"   Suggestions alternatives:")
                for rec in validation_result['recommendations'][:2]:
                    print(f"     - {rec['suggested_type']} (confiance: {rec['confidence']:.3f})")
    
    except Exception as e:
        if verbose:
            print(f"\n⚠️  VALIDATION: Erreur - {str(e)}")
        validation_result = None
    
    # 3. Analyse des caractéristiques GNSS
    try:
        extractor = GNSSFeatureExtractor()
        features = extractor.extract_all_features(data)
        
        if verbose and 'multipath' in features:
            multipath = features['multipath']
            snr = features.get('snr', {})
            accuracy = features.get('accuracy', {})
            
            print(f"\n📊 CARACTÉRISTIQUES GNSS:")
            print(f"   Multitrajets:")
            print(f"     - Sévérité: {multipath.get('severity_score', 0):.3f}")
            print(f"     - Sauts position: {multipath.get('position_jumps_percent', 0):.1f}%")
            print(f"     - Oscillations: {'Oui' if multipath.get('oscillations_detected', False) else 'Non'}")
            
            print(f"   Signal:")
            print(f"     - SNR moyen: {snr.get('avg_snr', 0):.1f} dB-Hz")
            print(f"     - Variabilité SNR: {snr.get('snr_variability_index', 0):.3f}")
            print(f"     - SNR faible: {snr.get('low_snr_percentage', 0):.1f}%")
            
            print(f"   Précision:")
            print(f"     - Erreur moyenne: {accuracy.get('mean_error_m', 0):.1f} m")
            print(f"     - Haute précision: {accuracy.get('high_accuracy_percentage', 0):.1f}%")
    
    except Exception as e:
        if verbose:
            print(f"\n⚠️  CARACTÉRISTIQUES: Erreur - {str(e)}")
    
    return {
        'name': name,
        'classification': classification_result,
        'validation': validation_result,
        'expected': name,  # Type attendu pour comparaison
        'success': classification_result['type'] == name or 
                  (name == 'REF_OPEN' and classification_result['type'] == 'PLATEAU_DRY') or
                  (name == 'URBAN_CANYON' and classification_result['type'] == 'URBAN_MED')
    }


def run_demo(csv_file=None):
    """Exécute la démonstration complète."""
    print("🚀 DÉMONSTRATION - SYSTÈME DE CLASSIFICATION INTELLIGENTE GNSS")
    print("=" * 70)
    
    if csv_file and Path(csv_file).exists():
        # Analyser fichier fourni
        print(f"\n📁 ANALYSE DU FICHIER: {csv_file}")
        
        try:
            df = pd.read_csv(csv_file)
            if 'datetime' in df.columns:
                df['datetime'] = pd.to_datetime(df['datetime'])
            
            # Calculer coordonnées moyennes
            if 'latitude_deg' in df.columns and 'longitude_deg' in df.columns:
                mean_lat = df['latitude_deg'].mean()
                mean_lon = df['longitude_deg'].mean()
                
                dataset_info = {
                    'data': df,
                    'coords': (mean_lat, mean_lon),
                    'description': f'Fichier utilisateur: {Path(csv_file).name}'
                }
                
                analyze_dataset('USER_FILE', dataset_info)
            else:
                print("❌ Fichier CSV invalide - colonnes latitude_deg/longitude_deg manquantes")
                
        except Exception as e:
            print(f"❌ Erreur lecture fichier: {e}")
    
    else:
        # Démonstration avec données synthétiques
        print("\n📊 GÉNÉRATION DE DONNÉES DE DÉMONSTRATION")
        demo_datasets = create_demo_data()
        
        results = []
        for env_name, dataset_info in demo_datasets.items():
            result = analyze_dataset(env_name, dataset_info)
            results.append(result)
        
        # Résumé des performances
        print(f"\n{'='*70}")
        print("📈 RÉSUMÉ DES PERFORMANCES")
        print('='*70)
        
        total_tests = len(results)
        successful_classifications = sum(1 for r in results if r['success'])
        
        print(f"Tests effectués: {total_tests}")
        print(f"Classifications correctes: {successful_classifications}")
        print(f"Taux de réussite: {successful_classifications/total_tests*100:.1f}%")
        
        print(f"\nDétail par environnement:")
        for result in results:
            status = "✅" if result['success'] else "❌"
            confidence = result['classification']['confidence']
            detected = result['classification']['type']
            expected = result['expected']
            
            print(f"  {status} {expected:12} → {detected:12} (confiance: {confidence:.3f})")
    
    print(f"\n🎉 DÉMONSTRATION TERMINÉE")
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")


if __name__ == "__main__":
    # Vérifier arguments
    csv_file = sys.argv[1] if len(sys.argv) > 1 else None
    
    try:
        run_demo(csv_file)
    except KeyboardInterrupt:
        print("\n\n⏹️  Démonstration interrompue par l'utilisateur")
    except Exception as e:
        print(f"\n❌ Erreur durant la démonstration: {e}")
        import traceback
        traceback.print_exc()
