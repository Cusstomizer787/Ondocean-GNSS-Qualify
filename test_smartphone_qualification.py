#!/usr/bin/env python3
"""
Tests pour le générateur de qualification GNSS smartphone.
Valide les calculs statistiques et formats de sortie.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import shutil
from datetime import datetime, timedelta

from scripts.smartphone_qualification_generator import SmartphoneQualificationGenerator
from scripts.qualification_statistics import (
    calculate_cep_values, calculate_rms_values, analyze_availability_continuity,
    compute_qualification_score, format_metrics_with_significant_figures
)


def create_test_data() -> pd.DataFrame:
    """Crée des données GNSS de test."""
    np.random.seed(42)  # Pour reproductibilité
    
    # Paramètres de base
    n_points = 100
    base_lat = 48.7089  # Saclay
    base_lon = 2.1734
    start_time = datetime.now() - timedelta(minutes=10)
    
    # Génération des données
    data = {
        'datetime': [start_time + timedelta(seconds=i*6) for i in range(n_points)],
        'latitude_deg': base_lat + np.random.normal(0, 0.00001, n_points),  # ~1m std
        'longitude_deg': base_lon + np.random.normal(0, 0.00001, n_points),
        'altitude_m': 150 + np.random.normal(0, 2, n_points),
        'accuracy_m': np.abs(np.random.normal(2, 0.5, n_points)),
        'snr_avg': np.random.normal(42, 3, n_points),
        'hdop': np.abs(np.random.normal(1.5, 0.3, n_points)),
        'num_sats_used': np.random.randint(6, 12, n_points)
    }
    
    return pd.DataFrame(data)


def test_qualification_statistics():
    """Teste les fonctions de calcul statistique."""
    print("🧪 Test des statistiques de qualification...")
    
    df = create_test_data()
    
    # Test RMS
    rms_values = calculate_rms_values(df)
    assert 'rms_horizontal' in rms_values
    assert 'rms_vertical' in rms_values
    assert rms_values['rms_horizontal'] > 0
    print(f"   ✅ RMS Horizontal: {rms_values['rms_horizontal']:.3f} m")
    
    # Test CEP
    ref_lat = df['latitude_deg'].mean()
    ref_lon = df['longitude_deg'].mean()
    lat_errors = (df['latitude_deg'] - ref_lat) * 111000
    lon_errors = (df['longitude_deg'] - ref_lon) * 111000 * np.cos(np.radians(ref_lat))
    
    cep_50, cep_95 = calculate_cep_values(lat_errors.values, lon_errors.values)
    assert cep_50 > 0
    assert cep_95 > cep_50
    print(f"   ✅ CEP 50%: {cep_50:.2f} m, CEP 95%: {cep_95:.2f} m")
    
    # Test disponibilité
    availability = analyze_availability_continuity(df)
    assert 'availability' in availability
    assert 'continuity' in availability
    print(f"   ✅ Disponibilité: {availability['availability']:.1f}%")
    
    # Test score qualification
    metrics = {
        'rms_horizontal': rms_values['rms_horizontal'],
        'ttff_mean': 2.0,
        'snr_mean': df['snr_avg'].mean(),
        'availability': availability['availability']
    }
    
    qualification = compute_qualification_score(metrics)
    assert 'score' in qualification
    assert 'level' in qualification
    assert 0 <= qualification['score'] <= 100
    print(f"   ✅ Score: {qualification['score']:.0f}/100 ({qualification['level']})")


def test_significant_figures_formatting():
    """Teste le formatage des chiffres significatifs."""
    print("🧪 Test formatage chiffres significatifs...")
    
    metrics = {
        'rms_horizontal': 1.23456789,
        'rms_vertical': 0.987654321,
        'ttff_mean': 2.3456,
        'snr_mean': 42.789,
        'hdop_mean': 1.567,
        'score': 87.654
    }
    
    formatted = format_metrics_with_significant_figures(metrics)
    
    # Vérifications
    assert formatted['rms_horizontal'] == "1.235"  # 3 chiffres significatifs
    assert formatted['ttff_mean'] == "2.3"         # 1 décimale
    assert formatted['snr_mean'] == "42.8"         # 1 décimale
    assert formatted['hdop_mean'] == "1.57"        # 2 décimales
    assert formatted['score'] == "88"              # Entier
    
    print("   ✅ Formatage conforme aux spécifications")


def test_qualification_generator():
    """Teste le générateur de rapport complet."""
    print("🧪 Test générateur de rapport...")
    
    # Création d'un répertoire temporaire
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)
        
        # Structure des répertoires
        (temp_path / "metrics").mkdir()
        (temp_path / "converted_data").mkdir()
        
        # Création de données de test
        df = create_test_data()
        
        # Sauvegarde des données
        df.to_csv(temp_path / "converted_data" / "test_data.csv", index=False)
        
        # Statistiques de site (format existant)
        site_stats = pd.DataFrame({
            'site_name': ['TEST_SITE'],
            'total_measurements': [len(df)],
            'rms_horizontal_m': [1.234],
            'rms_vertical_m': [0.987],
            'snr_mean': [42.5],
            'hdop_mean': [1.56],
            'sats_used_mean': [8.2],
            'duration_hours': [0.167]  # 10 minutes
        })
        site_stats.to_csv(temp_path / "metrics" / "site_statistics.csv", index=False)
        
        # Test du générateur
        generator = SmartphoneQualificationGenerator(str(temp_path))
        
        # Test chargement données
        success = generator.load_analysis_data()
        assert success, "Échec chargement données"
        print("   ✅ Chargement données réussi")
        
        # Test calcul métriques
        metrics = generator.calculate_qualification_metrics()
        assert 'score' in metrics
        assert 'level' in metrics
        print(f"   ✅ Métriques calculées: Score {metrics['score']:.0f}")
        
        # Test génération rapport
        success = generator.generate_qualification_report()
        assert success, "Échec génération rapport"
        
        # Vérification fichiers créés
        text_report = temp_path / "complete_reports" / "smartphone_qualification.txt"
        json_report = temp_path / "qualification" / "smartphone_metrics.json"
        csv_report = temp_path / "qualification" / "smartphone_qualification_metrics.csv"
        
        assert text_report.exists(), "Rapport texte non créé"
        assert json_report.exists(), "Rapport JSON non créé"
        assert csv_report.exists(), "Rapport CSV non créé"
        
        print("   ✅ Tous les rapports générés")
        
        # Vérification contenu rapport texte
        with open(text_report, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "RAPPORT DE QUALIFICATION GNSS SMARTPHONE" in content
            assert "RMS Horizontal:" in content
            assert "Score:" in content
        
        print("   ✅ Contenu rapport validé")


def test_with_real_user_data():
    """Teste avec les données réelles de l'utilisateur."""
    print("🧪 Test avec données utilisateur...")
    
    # Vérifier si les données utilisateur existent
    outputs_dir = Path("outputs")
    if not outputs_dir.exists():
        print("   ⚠️  Pas de données utilisateur - test ignoré")
        return
    
    # Test avec les données réelles
    generator = SmartphoneQualificationGenerator("outputs/")
    
    if generator.load_analysis_data():
        metrics = generator.calculate_qualification_metrics()
        
        print(f"   📊 Données utilisateur:")
        print(f"      Points: {metrics.get('points_analyzed', 0)}")
        print(f"      RMS H.: {metrics.get('rms_horizontal', 0):.3f} m")
        print(f"      Score: {metrics.get('score', 0):.0f}/100")
        print(f"      Niveau: {metrics.get('level', 'N/A')}")
        
        # Validation cohérence avec rapport global existant
        global_report = outputs_dir / "complete_reports" / "global_analysis_report.txt"
        if global_report.exists():
            with open(global_report, 'r', encoding='utf-8') as f:
                content = f.read()
                if "0.086" in content:  # RMS de l'utilisateur
                    expected_rms = 0.086
                    actual_rms = metrics.get('rms_horizontal', 0)
                    if abs(actual_rms - expected_rms) < 0.01:
                        print("   ✅ Cohérence avec rapport global validée")
                    else:
                        print(f"   ⚠️  Incohérence RMS: attendu {expected_rms}, obtenu {actual_rms}")
    else:
        print("   ⚠️  Impossible de charger les données utilisateur")


def run_all_tests():
    """Exécute tous les tests."""
    print("🚀 TESTS GÉNÉRATEUR QUALIFICATION SMARTPHONE")
    print("=" * 60)
    
    try:
        test_qualification_statistics()
        print()
        
        test_significant_figures_formatting()
        print()
        
        test_qualification_generator()
        print()
        
        test_with_real_user_data()
        print()
        
        print("✅ TOUS LES TESTS RÉUSSIS")
        return True
        
    except Exception as e:
        print(f"❌ ÉCHEC DES TESTS: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = run_all_tests()
    exit(0 if success else 1)
