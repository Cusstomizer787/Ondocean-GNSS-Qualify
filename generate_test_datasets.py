#!/usr/bin/env python3
"""
Script de génération de jeux de données GNSS de test.
Génère des données réalistes pour chaque environnement à classifier.

Usage: python generate_test_datasets.py [--duration MINUTES] [--frequency HZ] [--env ENV_TYPE]

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import argparse
import sys
from pathlib import Path
from datetime import datetime

# Import du générateur
from scripts.test_data_generator import GNSSTestDataGenerator


def main():
    """Fonction principale de génération des jeux de données."""
    parser = argparse.ArgumentParser(
        description="Génère des jeux de données GNSS réalistes pour tests de classification"
    )
    
    parser.add_argument(
        '--duration', '-d',
        type=int,
        default=30,
        help='Durée de chaque session en minutes (défaut: 30)'
    )
    
    parser.add_argument(
        '--frequency', '-f',
        type=float,
        default=1.0,
        help='Fréquence d\'échantillonnage en Hz (défaut: 1.0)'
    )
    
    parser.add_argument(
        '--env', '-e',
        type=str,
        choices=['REF_OPEN', 'URBAN_CANYON', 'PORT_METAL', 'CANOPY', 'URBAN_MED', 'PLATEAU_DRY'],
        help='Générer un seul environnement (défaut: tous)'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='data/test_datasets',
        help='Répertoire de sortie (défaut: data/test_datasets)'
    )
    
    parser.add_argument(
        '--config', '-c',
        type=str,
        default='config/test_data_profiles.yaml',
        help='Fichier de configuration des profils'
    )
    
    parser.add_argument(
        '--validate', '-v',
        action='store_true',
        help='Valider les données générées avec le système de classification'
    )
    
    args = parser.parse_args()
    
    print("🚀 GÉNÉRATEUR DE JEUX DE DONNÉES GNSS DE TEST")
    print("=" * 60)
    
    # Initialisation du générateur
    try:
        generator = GNSSTestDataGenerator(args.config)
        print(f"✅ Configuration chargée: {args.config}")
    except Exception as e:
        print(f"❌ Erreur chargement configuration: {e}")
        print("📝 Utilisation des profils par défaut")
        generator = GNSSTestDataGenerator()
    
    # Génération des données
    print(f"\n📊 PARAMÈTRES DE GÉNÉRATION")
    print(f"   Durée par session: {args.duration} minutes")
    print(f"   Fréquence: {args.frequency} Hz")
    print(f"   Points par session: {int(args.duration * 60 * args.frequency)}")
    print(f"   Répertoire sortie: {args.output}")
    
    if args.env:
        # Génération d'un seul environnement
        print(f"\n🎯 GÉNÉRATION ENVIRONNEMENT: {args.env}")
        try:
            df = generator.generate_environment_data(
                args.env, args.duration, args.frequency
            )
            
            # Sauvegarde
            datasets = {args.env: df}
            generator.save_datasets(datasets, args.output)
            
            # Affichage statistiques
            print_dataset_stats(args.env, df)
            
        except Exception as e:
            print(f"❌ Erreur génération {args.env}: {e}")
            return 1
    
    else:
        # Génération de tous les environnements
        print(f"\n🌍 GÉNÉRATION TOUS LES ENVIRONNEMENTS")
        try:
            datasets = generator.generate_all_environments(
                args.duration, args.frequency
            )
            
            # Sauvegarde
            generator.save_datasets(datasets, args.output)
            
            # Affichage statistiques pour chaque environnement
            for env_type, df in datasets.items():
                print_dataset_stats(env_type, df)
            
        except Exception as e:
            print(f"❌ Erreur génération: {e}")
            return 1
    
    # Validation optionnelle
    if args.validate:
        print(f"\n🔍 VALIDATION AVEC SYSTÈME DE CLASSIFICATION")
        validate_generated_data(args.output)
    
    print(f"\n🎉 GÉNÉRATION TERMINÉE")
    print(f"📁 Fichiers disponibles dans: {args.output}")
    print(f"⏰ Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    return 0


def print_dataset_stats(env_type: str, df):
    """Affiche les statistiques d'un jeu de données."""
    print(f"\n   === STATISTIQUES {env_type} ===")
    print(f"   📍 Points générés: {len(df)}")
    print(f"   📍 Durée: {df.datetime.max() - df.datetime.min()}")
    print(f"   📊 Coordonnées: {df.latitude_deg.iloc[0]:.6f}, {df.longitude_deg.iloc[0]:.6f}")
    print(f"   📊 Précision moyenne: {df.accuracy_m.mean():.2f} ± {df.accuracy_m.std():.2f} m")
    print(f"   📊 SNR moyen: {df.snr_avg.mean():.1f} ± {df.snr_avg.std():.1f} dB-Hz")
    print(f"   📊 HDOP moyen: {df.hdop.mean():.2f} ± {df.hdop.std():.2f}")
    print(f"   📊 Satellites utilisés: {df.num_sats_used.mean():.1f} ± {df.num_sats_used.std():.1f}")
    
    # Détection des caractéristiques spécifiques
    position_jumps = detect_position_jumps(df)
    oscillations = detect_oscillations(df)
    
    print(f"   🌊 Sauts de position détectés: {position_jumps}")
    print(f"   🌊 Oscillations détectées: {oscillations}")


def detect_position_jumps(df) -> int:
    """Détecte les sauts de position dans le dataset."""
    # Calcul des distances entre points consécutifs
    lat_diff = df.latitude_deg.diff() * 111000  # Conversion en mètres
    lon_diff = df.longitude_deg.diff() * 111000 * np.cos(np.radians(df.latitude_deg.mean()))
    
    distances = np.sqrt(lat_diff**2 + lon_diff**2)
    
    # Seuil de détection basé sur la précision
    threshold = df.accuracy_m.mean() * 3
    jumps = (distances > threshold).sum()
    
    return jumps


def detect_oscillations(df) -> bool:
    """Détecte les oscillations périodiques."""
    # Analyse spectrale simple des positions
    from scipy import signal
    
    # Détrend des positions
    lat_detrend = signal.detrend(df.latitude_deg.values)
    
    # FFT pour détecter périodicités
    fft = np.fft.fft(lat_detrend)
    freqs = np.fft.fftfreq(len(lat_detrend))
    
    # Recherche de pics significatifs
    power = np.abs(fft)**2
    peak_threshold = np.mean(power) + 2 * np.std(power)
    
    return np.any(power > peak_threshold)


def validate_generated_data(output_dir: str):
    """Valide les données générées avec le système de classification."""
    try:
        from scripts.intelligent_classifier import classify_site_complete
        import pandas as pd
        
        output_path = Path(output_dir)
        csv_files = list(output_path.glob("TEST_*.csv"))
        
        if not csv_files:
            print("❌ Aucun fichier de test trouvé")
            return
        
        print(f"🔍 Validation de {len(csv_files)} fichiers...")
        
        correct_classifications = 0
        total_files = len(csv_files)
        
        for csv_file in csv_files:
            # Extraction du type d'environnement du nom de fichier
            expected_env = csv_file.stem.split('_')[1]  # TEST_ENV_TYPE_timestamp
            
            # Chargement et classification
            df = pd.read_csv(csv_file)
            df['datetime'] = pd.to_datetime(df['datetime'])
            
            result = classify_site_complete(df)
            detected_env = result['classification']['environment_type']
            confidence = result['classification']['confidence']
            
            # Vérification
            is_correct = detected_env == expected_env
            if is_correct:
                correct_classifications += 1
            
            status = "✅" if is_correct else "❌"
            print(f"   {status} {csv_file.name}")
            print(f"      Attendu: {expected_env} | Détecté: {detected_env} | Confiance: {confidence:.3f}")
        
        # Résumé de validation
        success_rate = correct_classifications / total_files * 100
        print(f"\n📊 RÉSULTATS VALIDATION")
        print(f"   Classifications correctes: {correct_classifications}/{total_files}")
        print(f"   Taux de réussite: {success_rate:.1f}%")
        
        if success_rate >= 80:
            print("✅ Qualité des données de test: EXCELLENTE")
        elif success_rate >= 60:
            print("⚠️  Qualité des données de test: ACCEPTABLE")
        else:
            print("❌ Qualité des données de test: INSUFFISANTE")
    
    except ImportError as e:
        print(f"❌ Module de classification non disponible: {e}")
    except Exception as e:
        print(f"❌ Erreur validation: {e}")


if __name__ == "__main__":
    # Import des dépendances nécessaires
    import numpy as np
    try:
        from scipy import signal
    except ImportError:
        print("⚠️  scipy non disponible - détection d'oscillations simplifiée")
    
    sys.exit(main())
