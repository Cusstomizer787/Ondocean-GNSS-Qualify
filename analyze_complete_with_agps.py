#!/usr/bin/env python3
"""
Analyse complète GNSS avec détection A-GPS intégrée.
Usage: python analyze_complete_with_agps.py [site_name]
"""

import sys
import os
from pathlib import Path
import pandas as pd
import numpy as np
from datetime import datetime
import shutil

# Import des modules d'analyse
from scripts.data_loader import load_all_sites
from scripts.statistics_calculator import compute_site_statistics
from scripts.multipath_analyzer import detect_rapid_variations, analyze_periodic_oscillations
from scripts.troposphere_analyzer import detect_troposphere_bias
from scripts.ionosphere_analyzer import detect_diurnal_drift
from scripts.agps_analyzer import analyze_agps_complete
from scripts.map_generator import create_comprehensive_map

def analyze_complete_gnss_with_agps(site_name=None):
    """
    Analyse complète GNSS avec détection A-GPS.
    
    Args:
        site_name: Nom du site (optionnel)
    """
    print("=== ANALYSE COMPLETE GNSS + A-GPS ===")
    
    base_path = Path(".")
    raw_path = base_path / "data" / "raw"
    outputs_path = base_path / "outputs"
    
    # Créer dossiers de sortie
    (outputs_path / "agps_analysis").mkdir(parents=True, exist_ok=True)
    (outputs_path / "complete_reports").mkdir(parents=True, exist_ok=True)
    
    # Étape 1: Conversion des fichiers bruts
    print("\n1. CONVERSION DES FICHIERS BRUTS")
    txt_files = list(raw_path.glob("*.txt"))
    nmea_files = list(raw_path.glob("*.nmea"))
    
    if not txt_files and not nmea_files:
        print("❌ Aucun fichier .txt ou .nmea trouvé")
        return
    
    print(f"✅ Trouvé {len(txt_files)} fichiers .txt et {len(nmea_files)} fichiers .nmea")
    
    # Conversion automatique
    os.system("python scripts/convert_gnss_logs.py data/raw")
    
    # Étape 2: Identifier et analyser chaque fichier converti
    converted_files = list(raw_path.glob("*_converted.csv"))
    
    all_results = {}
    
    for csv_file in converted_files:
        print(f"\n2. ANALYSE DU FICHIER: {csv_file.name}")
        
        # Charger les données
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        # Déterminer nom du site
        if site_name is None:
            timestamp = df.datetime.iloc[0].strftime("%Y%m%d_%H%M")
            current_site = f"SITE_{timestamp}"
        else:
            current_site = site_name
        
        # Créer dossier du site
        site_path = raw_path / current_site
        site_path.mkdir(exist_ok=True)
        
        # Déplacer le fichier
        final_file = site_path / f"{current_site.lower()}_data.csv"
        shutil.move(str(csv_file), str(final_file))
        
        print(f"   📁 Fichier organisé: {final_file}")
        
        # === ANALYSES COMPLÈTES ===
        
        # 1. Statistiques de base
        print(f"   📊 Calcul statistiques...")
        stats = compute_site_statistics(df, current_site)
        
        # 2. Analyse A-GPS (NOUVEAU!)
        print(f"   📡 Analyse A-GPS...")
        agps_results = analyze_agps_complete(df)
        
        # 3. Analyse multitrajets
        print(f"   🌊 Analyse multitrajets...")
        multipath = detect_rapid_variations(df)
        oscillations = analyze_periodic_oscillations(df)
        
        # 4. Analyse troposphère
        print(f"   🌡️  Analyse troposphère...")
        tropo = detect_troposphere_bias(df)
        
        # 5. Analyse ionosphère (si dataset suffisant)
        iono_results = {}
        if len(df) > 100:
            print(f"   🌌 Analyse ionosphère...")
            iono_results = detect_diurnal_drift(df)
        
        # Compilation des résultats
        complete_analysis = {
            'site_name': current_site,
            'file_info': {
                'num_points': len(df),
                'duration': str(df.datetime.max() - df.datetime.min()),
                'start_time': str(df.datetime.iloc[0]),
                'end_time': str(df.datetime.iloc[-1])
            },
            'statistics': stats,
            'agps_analysis': agps_results,
            'multipath': {
                'rapid_variations': multipath,
                'oscillations': oscillations
            },
            'troposphere': tropo,
            'ionosphere': iono_results
        }
        
        all_results[current_site] = complete_analysis
        
        # Affichage résumé
        print_site_summary(complete_analysis)
        
        # Sauvegarde résultats individuels
        save_individual_results(complete_analysis, outputs_path)
    
    # Étape 3: Analyse comparative et rapport global
    print(f"\n3. GENERATION RAPPORT GLOBAL")
    generate_global_report(all_results, outputs_path)
    
    # Étape 4: Génération carte interactive
    print(f"\n4. GENERATION CARTE INTERACTIVE")
    os.system("python scripts/ingest_and_analyze.py")
    
    print(f"\n🎉 ANALYSE COMPLETE TERMINEE!")
    print(f"📊 Rapports: outputs/complete_reports/")
    print(f"📡 Analyse A-GPS: outputs/agps_analysis/")
    print(f"🗺️  Carte: outputs/maps/gnss_campaign_map.html")

def print_site_summary(analysis):
    """Affiche un résumé de l'analyse du site."""
    site_name = analysis['site_name']
    stats = analysis['statistics']
    agps = analysis['agps_analysis']
    multipath = analysis['multipath']['rapid_variations']
    
    print(f"\n   === RÉSUMÉ {site_name} ===")
    print(f"   📍 Points: {analysis['file_info']['num_points']}")
    print(f"   📍 Durée: {analysis['file_info']['duration']}")
    print(f"   📊 RMS Horizontal: {stats['rms_horizontal_m']:.3f} m")
    print(f"   📊 Score qualité: {stats['data_quality_score']:.1f}/100")
    
    # Résumé A-GPS
    print(f"   📡 A-GPS détecté: {agps['agps_likely_used']}")
    if agps['agps_likely_used']:
        print(f"   📡 TTFF: {agps.get('ttff_seconds', 0):.1f}s")
        print(f"   📡 Qualité assistance: {agps['assistance_data_quality']}")
        print(f"   📡 Gain performance: {agps['performance_comparison']['agps_performance_gain']:.0f}%")
    
    # Résumé multitrajets
    print(f"   🌊 Multitrajets: {multipath['multipath_severity']}")
    
    print(f"   ✅ Analyse terminée")

def save_individual_results(analysis, outputs_path):
    """Sauvegarde les résultats individuels."""
    site_name = analysis['site_name']
    
    # Rapport A-GPS détaillé
    agps_report_path = outputs_path / "agps_analysis" / f"{site_name}_agps_report.txt"
    
    with open(agps_report_path, 'w', encoding='utf-8') as f:
        f.write(f"=== RAPPORT A-GPS - {site_name} ===\n\n")
        
        agps = analysis['agps_analysis']
        f.write(f"A-GPS détecté: {agps['agps_likely_used']}\n")
        f.write(f"TTFF: {agps.get('ttff_seconds', 0):.1f} secondes\n")
        f.write(f"Précision initiale: {agps.get('initial_accuracy_m', 0):.1f} m\n")
        f.write(f"Amélioration précision: {agps.get('accuracy_improvement_rate', 0):.1f}%\n")
        f.write(f"Qualité assistance: {agps['assistance_data_quality']}\n\n")
        
        f.write("Indicateurs A-GPS:\n")
        for indicator in agps.get('agps_indicators', []):
            f.write(f"- {indicator}\n")
        
        f.write("\nAssistance réseau:\n")
        network = agps.get('network_assistance', {})
        f.write(f"- Type: {network.get('assistance_type', 'unknown')}\n")
        f.write(f"- Éphémérides: {network.get('ephemeris_assistance', False)}\n")
        f.write(f"- Temps: {network.get('time_assistance', False)}\n")
        
        f.write("\nRecommandations:\n")
        for rec in agps.get('recommendations', []):
            f.write(f"- {rec}\n")
    
    print(f"   💾 Rapport A-GPS sauvé: {agps_report_path}")

def generate_global_report(all_results, outputs_path):
    """Génère un rapport global comparatif."""
    report_path = outputs_path / "complete_reports" / "global_analysis_report.txt"
    
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write("=== RAPPORT GLOBAL ANALYSE GNSS + A-GPS ===\n\n")
        
        f.write(f"Nombre de sites analysés: {len(all_results)}\n")
        f.write(f"Date d'analyse: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        # Statistiques globales A-GPS
        agps_sites = sum(1 for r in all_results.values() if r['agps_analysis']['agps_likely_used'])
        f.write(f"Sites avec A-GPS: {agps_sites}/{len(all_results)}\n")
        
        # Tableau comparatif
        f.write("\n=== TABLEAU COMPARATIF ===\n")
        f.write("Site\t\tPoints\tRMS(m)\tA-GPS\tTTFF(s)\tQualité\n")
        f.write("-" * 60 + "\n")
        
        for site_name, results in all_results.items():
            stats = results['statistics']
            agps = results['agps_analysis']
            points = results['file_info']['num_points']
            
            f.write(f"{site_name[:12]}\t{points}\t{stats['rms_horizontal_m']:.3f}\t")
            f.write(f"{agps['agps_likely_used']}\t{agps.get('ttff_seconds', 0):.1f}\t")
            f.write(f"{agps['assistance_data_quality']}\n")
        
        # Recommandations globales
        f.write("\n=== RECOMMANDATIONS GLOBALES ===\n")
        
        if agps_sites == len(all_results):
            f.write("✅ A-GPS actif sur tous les sites - Configuration optimale\n")
        elif agps_sites > len(all_results) / 2:
            f.write("⚠️  A-GPS partiellement actif - Vérifier connectivité réseau\n")
        else:
            f.write("❌ A-GPS peu actif - Problème de configuration réseau\n")
        
        # Meilleur site
        best_site = min(all_results.items(), 
                       key=lambda x: x[1]['statistics']['rms_horizontal_m'])
        f.write(f"\nMeilleur site (précision): {best_site[0]}\n")
        f.write(f"RMS: {best_site[1]['statistics']['rms_horizontal_m']:.3f} m\n")
    
    print(f"   Rapport global sauvé: {report_path}")

def generate_smartphone_qualification():
    """Génère un rapport de qualification spécialisé smartphone."""
    from scripts.smartphone_qualification_generator import SmartphoneQualificationGenerator
    
    print("\nGÉNÉRATION RAPPORT QUALIFICATION SMARTPHONE")
    print("=" * 60)
    
    # Initialisation du générateur
    generator = SmartphoneQualificationGenerator("outputs/")
    
    # Génération du rapport
    success = generator.generate_qualification_report()
    
    if success:
        print("Rapport de qualification smartphone généré avec succès!")
        print("Fichiers créés:")
        print("   • outputs/complete_reports/smartphone_qualification.txt")
        print("   • outputs/qualification/smartphone_metrics.json")
        print("   • outputs/qualification/smartphone_qualification_metrics.csv")
    else:
        print("Erreur lors de la génération du rapport")

if __name__ == "__main__":
    import sys
    
    # Vérifier les arguments de ligne de commande
    if len(sys.argv) > 1 and sys.argv[1] == "--smartphone-qualification":
        generate_smartphone_qualification()
    else:
        main()
