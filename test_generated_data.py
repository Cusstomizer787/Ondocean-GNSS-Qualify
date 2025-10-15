#!/usr/bin/env python3
"""
Test des données générées avec le système de classification.
"""

import pandas as pd
from pathlib import Path
from scripts.intelligent_classifier import classify_site_complete, HybridIntelligentClassifier

def check_classification_match(expected: str, detected: str) -> bool:
    """
    Vérifie si la classification détectée correspond à l'attendue.
    Gère les variations de noms d'environnements.
    """
    # Correspondances directes
    if expected == detected:
        return True
    
    # Correspondances avec préfixes/suffixes
    mappings = {
        'REF': ['REF_OPEN', 'REF_OPEN_UNCERTAIN'],
        'URBAN': ['URBAN_CANYON', 'URBAN_MED', 'URBAN_MED_UNCERTAIN'],
        'PORT': ['PORT_METAL'],
        'CANOPY': ['CANOPY'],
        'PLATEAU': ['PLATEAU_DRY']
    }
    
    # Vérifier si le type détecté correspond à l'attendu
    for expected_key, possible_detections in mappings.items():
        if expected.startswith(expected_key):
            return any(detected.startswith(poss) for poss in possible_detections)
    
    return False

def test_generated_datasets():
    """Teste la classification des données générées."""
    test_dir = Path("data/test_datasets")
    csv_files = list(test_dir.glob("TEST_*.csv"))
    
    if not csv_files:
        print("❌ Aucun fichier de test trouvé dans data/test_datasets")
        return
    
    print(f"🔍 TEST DE CLASSIFICATION - {len(csv_files)} fichiers")
    print("=" * 60)

def test_hybrid_classifier():
    """Teste le classificateur hybride sur les données générées."""
    test_dir = Path("data/test_datasets")
    csv_files = list(test_dir.glob("TEST_*.csv"))
    
    if not csv_files:
        print("❌ Aucun fichier de test trouvé dans data/test_datasets")
        return
    
    print(f"🚀 TEST CLASSIFICATEUR HYBRIDE - {len(csv_files)} fichiers")
    print("=" * 60)
    
    # Initialisation du classificateur hybride
    try:
        hybrid_classifier = HybridIntelligentClassifier("config/environment_signatures.yaml")
        print("✅ Classificateur hybride initialisé")
    except Exception as e:
        print(f"❌ Erreur initialisation classificateur hybride: {e}")
        return
    
    correct = 0
    total = len(csv_files)
    
    for csv_file in csv_files:
        # Extraction du type attendu
        parts = csv_file.stem.split('_')
        expected_env = parts[1]  # TEST_ENV_TYPE_timestamp
        
        # Chargement des données
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        print(f"\n📊 ANALYSE HYBRIDE: {csv_file.name}")
        print(f"   Attendu: {expected_env}")
        print(f"   Points: {len(df)}")
        
        # Classification hybride
        try:
            lat_mean = df.latitude_deg.mean()
            lon_mean = df.longitude_deg.mean()
            result = hybrid_classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)
            
            detected = result['type']
            confidence = result['confidence']
            method = result['method']
            
            # Vérification avec correspondance flexible
            is_correct = check_classification_match(expected_env, detected)
            if is_correct:
                correct += 1
            
            status = "✅" if is_correct else "❌"
            print(f"   {status} Détecté: {detected} (confiance: {confidence:.3f})")
            print(f"      Méthode: {method}")
            
            # Affichage des détails hybrides
            if 'expert_result' in result:
                expert_type = result['expert_result'].get('type', 'N/A')
                expert_conf = result['expert_result'].get('confidence', 0.0)
                print(f"      Expert: {expert_type} ({expert_conf:.3f})")
            
            if 'ml_result' in result:
                ml_type = result['ml_result'].get('type', 'N/A')
                ml_conf = result['ml_result'].get('confidence', 0.0)
                print(f"      ML: {ml_type} ({ml_conf:.3f})")
            
            if 'geo_validation' in result:
                geo_consistent = result['geo_validation'].get('geo_consistent', False)
                print(f"      Géo cohérent: {'✓' if geo_consistent else '✗'}")
        
        except Exception as e:
            print(f"   ❌ Erreur classification hybride: {e}")
    
    # Résumé
    success_rate = correct / total * 100
    print(f"\n📈 RÉSULTATS HYBRIDES")
    print(f"   Classifications correctes: {correct}/{total}")
    print(f"   Taux de réussite: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("✅ PERFORMANCE HYBRIDE EXCELLENTE")
    elif success_rate >= 60:
        print("⚠️  PERFORMANCE HYBRIDE ACCEPTABLE")
    else:
        print("❌ PERFORMANCE HYBRIDE INSUFFISANTE")
    
    return success_rate

    
    correct = 0
    total = len(csv_files)
    
    for csv_file in csv_files:
        # Extraction du type attendu
        parts = csv_file.stem.split('_')
        expected_env = parts[1]  # TEST_ENV_TYPE_timestamp
        
        # Chargement des données
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        print(f"\n📊 ANALYSE: {csv_file.name}")
        print(f"   Attendu: {expected_env}")
        print(f"   Points: {len(df)}")
        
        # Classification (avec coordonnées moyennes)
        try:
            lat_mean = df.latitude_deg.mean()
            lon_mean = df.longitude_deg.mean()
            result = classify_site_complete(df, lat_mean, lon_mean)
            detected = result['type']
            confidence = result['confidence']
            method = result['method']
            
            # Vérification avec correspondance flexible
            is_correct = check_classification_match(expected_env, detected)
            if is_correct:
                correct += 1
            
            status = "✅" if is_correct else "❌"
            print(f"   {status} Détecté: {detected} (confiance: {confidence:.3f})")
            print(f"      Méthode: {method}")
            
            # Affichage des caractéristiques GNSS
            features = result.get('gnss_features', {})
            if features:
                print(f"      SNR moyen: {features.get('snr_mean', 0):.1f} dB-Hz")
                print(f"      Précision: {features.get('accuracy_mean', 0):.1f} m")
                print(f"      HDOP: {features.get('hdop_mean', 0):.2f}")
        
        except Exception as e:
            print(f"   ❌ Erreur classification: {e}")
    
    # Résumé
    success_rate = correct / total * 100
    print(f"\n📈 RÉSULTATS FINAUX")
    print(f"   Classifications correctes: {correct}/{total}")
    print(f"   Taux de réussite: {success_rate:.1f}%")
    
    if success_rate >= 80:
        print("✅ QUALITÉ EXCELLENTE - Données de test validées")
    elif success_rate >= 60:
        print("⚠️  QUALITÉ ACCEPTABLE - Améliorations possibles")
    else:
        print("❌ QUALITÉ INSUFFISANTE - Révision nécessaire")

if __name__ == "__main__":
    test_generated_datasets()
