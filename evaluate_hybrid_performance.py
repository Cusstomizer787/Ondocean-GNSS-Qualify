#!/usr/bin/env python3
"""
Évaluation des performances du classificateur hybride.
Compare les performances avant/après amélioration.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Tuple
import time
from datetime import datetime

from scripts.intelligent_classifier import classify_site_complete, HybridIntelligentClassifier


def compare_classifiers(test_data_dir: str = "data/test_datasets") -> Dict[str, Any]:
    """
    Compare les performances entre classificateur original et hybride.
    
    Args:
        test_data_dir: Répertoire des données de test
        
    Returns:
        Résultats de comparaison
    """
    test_dir = Path(test_data_dir)
    csv_files = list(test_dir.glob("TEST_*.csv"))
    
    if not csv_files:
        print("❌ Aucun fichier de test trouvé")
        return {}
    
    print("🔄 COMPARAISON DES CLASSIFICATEURS")
    print("=" * 60)
    
    # Initialisation
    try:
        hybrid_classifier = HybridIntelligentClassifier("config/environment_signatures.yaml")
        print("✅ Classificateurs initialisés")
    except Exception as e:
        print(f"❌ Erreur initialisation: {e}")
        return {}
    
    results = {
        'original': {'correct': 0, 'total': 0, 'times': [], 'details': []},
        'hybrid': {'correct': 0, 'total': 0, 'times': [], 'details': []}
    }
    
    for csv_file in csv_files:
        # Extraction du type attendu
        expected_env = csv_file.stem.split('_')[1]
        
        # Chargement des données
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        lat_mean = df.latitude_deg.mean()
        lon_mean = df.longitude_deg.mean()
        
        print(f"\n📊 Test: {csv_file.name} (attendu: {expected_env})")
        
        # Test classificateur original
        try:
            start_time = time.time()
            original_result = classify_site_complete(df, lat_mean, lon_mean)
            original_time = time.time() - start_time
            
            original_detected = original_result['type']
            original_confidence = original_result['confidence']
            original_correct = check_match(expected_env, original_detected)
            
            results['original']['times'].append(original_time)
            results['original']['total'] += 1
            if original_correct:
                results['original']['correct'] += 1
            
            results['original']['details'].append({
                'file': csv_file.name,
                'expected': expected_env,
                'detected': original_detected,
                'confidence': original_confidence,
                'correct': original_correct,
                'time': original_time
            })
            
            print(f"   Original: {original_detected} ({original_confidence:.3f}) - {'✅' if original_correct else '❌'}")
            
        except Exception as e:
            print(f"   Original: ❌ Erreur - {e}")
        
        # Test classificateur hybride
        try:
            start_time = time.time()
            hybrid_result = hybrid_classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)
            hybrid_time = time.time() - start_time
            
            hybrid_detected = hybrid_result['type']
            hybrid_confidence = hybrid_result['confidence']
            hybrid_correct = check_match(expected_env, hybrid_detected)
            
            results['hybrid']['times'].append(hybrid_time)
            results['hybrid']['total'] += 1
            if hybrid_correct:
                results['hybrid']['correct'] += 1
            
            results['hybrid']['details'].append({
                'file': csv_file.name,
                'expected': expected_env,
                'detected': hybrid_detected,
                'confidence': hybrid_confidence,
                'correct': hybrid_correct,
                'time': hybrid_time,
                'method': hybrid_result.get('method', 'unknown')
            })
            
            print(f"   Hybride:  {hybrid_detected} ({hybrid_confidence:.3f}) - {'✅' if hybrid_correct else '❌'}")
            
        except Exception as e:
            print(f"   Hybride:  ❌ Erreur - {e}")
    
    # Calcul des métriques
    original_accuracy = results['original']['correct'] / results['original']['total'] if results['original']['total'] > 0 else 0
    hybrid_accuracy = results['hybrid']['correct'] / results['hybrid']['total'] if results['hybrid']['total'] > 0 else 0
    
    original_time_avg = np.mean(results['original']['times']) if results['original']['times'] else 0
    hybrid_time_avg = np.mean(results['hybrid']['times']) if results['hybrid']['times'] else 0
    
    # Résumé
    print(f"\n📈 RÉSULTATS COMPARATIFS")
    print(f"{'Métrique':<20} {'Original':<15} {'Hybride':<15} {'Amélioration'}")
    print("-" * 65)
    original_pct = f"{original_accuracy:.1%}"
    hybrid_pct = f"{hybrid_accuracy:.1%}"
    improvement_pct = f"{(hybrid_accuracy - original_accuracy)*100:+.1f}%"
    print(f"{'Précision':<20} {original_pct:<15} {hybrid_pct:<15} {improvement_pct}")
    print(f"{'Temps moyen (s)':<20} {original_time_avg:<15.3f} {hybrid_time_avg:<15.3f} {'+' if hybrid_time_avg > original_time_avg else ''}{(hybrid_time_avg - original_time_avg):+.3f}s")
    print(f"{'Classifications':<20} {results['original']['correct']}/{results['original']['total']:<15} {results['hybrid']['correct']}/{results['hybrid']['total']:<15}")
    
    return {
        'original_accuracy': original_accuracy,
        'hybrid_accuracy': hybrid_accuracy,
        'improvement': hybrid_accuracy - original_accuracy,
        'original_time': original_time_avg,
        'hybrid_time': hybrid_time_avg,
        'results': results
    }

def generate_confusion_matrices(results: Dict[str, Any]) -> None:
    """Génère les matrices de confusion."""
    print(f"\n📊 MATRICES DE CONFUSION")
    
    # Environnements
    environments = ['REF', 'URBAN', 'PORT', 'CANOPY', 'PLATEAU']
    
    for classifier_name in ['original', 'hybrid']:
        print(f"\n{classifier_name.upper()} CLASSIFIER:")
        
        # Matrice de confusion
        confusion = {env: {env2: 0 for env2 in environments} for env in environments}
        
        for detail in results['results'][classifier_name]['details']:
            expected = detail['expected'][:3] if len(detail['expected']) >= 3 else detail['expected']
            detected = detail['detected'][:3] if len(detail['detected']) >= 3 else detail['detected']
            
            # Normalisation des noms
            expected = normalize_env_name(expected)
            detected = normalize_env_name(detected)
            
            if expected in environments and detected in environments:
                confusion[expected][detected] += 1
        
        # Affichage matrice
        print(f"{'':>8}", end="")
        for env in environments:
            print(f"{env:>8}", end="")
        print()
        
        for expected in environments:
            print(f"{expected:>8}", end="")
            for detected in environments:
                count = confusion[expected][detected]
                print(f"{count:>8}", end="")
            print()

def analyze_confidence_calibration(results: Dict[str, Any]) -> None:
    """Analyse la calibration des confiances."""
    print(f"\n📊 CALIBRATION DES CONFIANCES")
    
    for classifier_name in ['original', 'hybrid']:
        details = results['results'][classifier_name]['details']
        
        if not details:
            continue
        
        confidences = [d['confidence'] for d in details]
        accuracies = [d['correct'] for d in details]
        
        # Bins de confiance
        bins = [0.0, 0.5, 0.7, 0.8, 0.9, 1.0]
        
        print(f"\n{classifier_name.upper()}:")
        print(f"{'Confiance':<15} {'Nombre':<10} {'Précision':<15}")
        print("-" * 40)
        
        for i in range(len(bins)-1):
            bin_start, bin_end = bins[i], bins[i+1]
            
            # Filtrer par bin
            bin_mask = [(bin_start <= c < bin_end) for c in confidences]
            bin_accuracies = [acc for acc, mask in zip(accuracies, bin_mask) if mask]
            
            if bin_accuracies:
                bin_precision = np.mean(bin_accuracies)
                print(f"{bin_start:.1f}-{bin_end:.1f}{'':>6} {len(bin_accuracies):<10} {bin_precision:.1%}")
            else:
                print(f"{bin_start:.1f}-{bin_end:.1f}{'':>6} {0:<10} {'N/A'}")

def check_match(expected: str, detected: str) -> bool:
    """Vérifie correspondance flexible."""
    if expected == detected:
        return True
    
    mappings = {
        'REF': ['REF_OPEN', 'REF_OPEN_UNCERTAIN'],
        'URBAN': ['URBAN_CANYON', 'URBAN_MED', 'URBAN_MED_UNCERTAIN'],
        'PORT': ['PORT_METAL'],
        'CANOPY': ['CANOPY'],
        'PLATEAU': ['PLATEAU_DRY']
    }
    
    for expected_key, possible_detections in mappings.items():
        if expected.startswith(expected_key):
            return any(detected.startswith(poss) for poss in possible_detections)
    
    return False

def normalize_env_name(name: str) -> str:
    """Normalise les noms d'environnements."""
    if name.startswith('REF'):
        return 'REF'
    elif name.startswith('URBAN'):
        return 'URBAN'
    elif name.startswith('PORT'):
        return 'PORT'
    elif name.startswith('CANOPY'):
        return 'CANOPY'
    elif name.startswith('PLATEAU'):
        return 'PLATEAU'
    else:
        return name[:3].upper()

def main():
    """Fonction principale d'évaluation."""
    print("🚀 ÉVALUATION PERFORMANCE CLASSIFICATEUR HYBRIDE")
    print("=" * 60)
    print(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # Comparaison des classificateurs
    comparison_results = compare_classifiers()
    
    if comparison_results:
        # Matrices de confusion
        generate_confusion_matrices(comparison_results)
        
        # Calibration des confiances
        analyze_confidence_calibration(comparison_results)
        
        # Conclusion
        improvement = comparison_results['improvement']
        print(f"\n🎯 CONCLUSION")
        if improvement > 0.2:  # >20% d'amélioration
            print("✅ AMÉLIORATION SIGNIFICATIVE du classificateur hybride")
        elif improvement > 0.1:  # >10% d'amélioration
            print("⚠️  AMÉLIORATION MODÉRÉE du classificateur hybride")
        elif improvement > 0:
            print("📈 LÉGÈRE AMÉLIORATION du classificateur hybride")
        else:
            print("❌ PAS D'AMÉLIORATION - Révision nécessaire")
        
        print(f"Gain de précision: {improvement*100:+.1f}%")
        
    else:
        print("❌ Impossible d'effectuer la comparaison")

if __name__ == "__main__":
    main()
