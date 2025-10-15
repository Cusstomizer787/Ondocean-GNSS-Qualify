#!/usr/bin/env python3
"""
Script automatisé pour traiter de nouveaux fichiers GNSS.
Usage: python process_new_files.py [site_name]
"""

import sys
import os
from pathlib import Path
import pandas as pd
from datetime import datetime
import shutil

def process_new_gnss_files(site_name=None):
    """
    Traite automatiquement les nouveaux fichiers GNSS.
    
    Args:
        site_name: Nom du site (optionnel, auto-détecté sinon)
    """
    print("=== TRAITEMENT AUTOMATIQUE NOUVEAUX FICHIERS GNSS ===")
    
    base_path = Path(".")
    raw_path = base_path / "data" / "raw"
    
    # Étape 1: Identifier les nouveaux fichiers
    print("\n1. Recherche des nouveaux fichiers...")
    txt_files = list(raw_path.glob("*.txt"))
    nmea_files = list(raw_path.glob("*.nmea"))
    
    if not txt_files and not nmea_files:
        print("❌ Aucun nouveau fichier .txt ou .nmea trouvé dans data/raw/")
        return
    
    print(f"✅ Trouvé {len(txt_files)} fichiers .txt et {len(nmea_files)} fichiers .nmea")
    
    # Étape 2: Conversion vers CSV
    print("\n2. Conversion vers CSV standardisé...")
    os.system("python scripts/convert_gnss_logs.py data/raw")
    
    # Étape 3: Identifier les CSV convertis
    converted_files = list(raw_path.glob("*_converted.csv"))
    if not converted_files:
        print("❌ Aucun fichier CSV converti trouvé")
        return
    
    print(f"✅ {len(converted_files)} fichiers convertis")
    
    # Étape 4: Analyser et déterminer le type de dataset
    for csv_file in converted_files:
        print(f"\n3. Analyse du fichier: {csv_file.name}")
        
        # Charger pour analyse
        df = pd.read_csv(csv_file)
        df['datetime'] = pd.to_datetime(df['datetime'])
        
        num_points = len(df)
        duration = df.datetime.max() - df.datetime.min()
        
        print(f"   - Points: {num_points}")
        print(f"   - Durée: {duration}")
        print(f"   - Position: {df.latitude_deg.mean():.6f}, {df.longitude_deg.mean():.6f}")
        
        # Déterminer le nom du site
        if site_name is None:
            timestamp = df.datetime.iloc[0].strftime("%Y%m%d_%H%M")
            if num_points > 1000:
                site_name = f"LONG_SESSION_{timestamp}"
            else:
                site_name = f"SHORT_SESSION_{timestamp}"
        
        # Étape 5: Créer le dossier du site et déplacer
        site_path = raw_path / site_name
        site_path.mkdir(exist_ok=True)
        
        final_file = site_path / f"{site_name.lower()}_data.csv"
        shutil.move(str(csv_file), str(final_file))
        
        print(f"✅ Fichier déplacé vers: {final_file}")
        
        # Étape 6: Analyse appropriée
        print(f"\n4. Lancement de l'analyse...")
        
        if num_points > 1000:
            print("   → Dataset long détecté, analyse complète...")
            # Modifier temporairement analyze_long_data.py pour ce fichier
            create_temp_analysis_script(final_file, site_name)
            os.system("python temp_analysis.py")
        else:
            print("   → Dataset court détecté, analyse rapide...")
            create_temp_quick_analysis(final_file, site_name)
            os.system("python temp_quick_analysis.py")
    
    # Étape 7: Pipeline complet
    print(f"\n5. Lancement du pipeline complet...")
    os.system("python scripts/ingest_and_analyze.py")
    
    # Nettoyage
    cleanup_temp_files()
    
    print(f"\n🎉 TRAITEMENT TERMINÉ!")
    print(f"📊 Résultats disponibles dans: outputs/")
    print(f"🗺️  Carte interactive: outputs/maps/gnss_campaign_map.html")
    print(f"📈 Métriques: outputs/metrics/site_statistics.csv")

def create_temp_analysis_script(csv_file, site_name):
    """Crée un script d'analyse temporaire pour le fichier spécifique."""
    script_content = f'''
import pandas as pd
from scripts.statistics_calculator import compute_site_statistics
from scripts.multipath_analyzer import detect_rapid_variations
from scripts.troposphere_analyzer import detect_troposphere_bias

df = pd.read_csv(r"{csv_file}")
df['datetime'] = pd.to_datetime(df['datetime'])

print(f"=== ANALYSE {site_name} ===")
print(f"Points: {{len(df)}}")
print(f"Durée: {{df.datetime.max() - df.datetime.min()}}")

stats = compute_site_statistics(df, "{site_name}")
print(f"RMS Horizontal: {{stats['rms_horizontal_m']:.3f}} m")
print(f"Score qualité: {{stats['data_quality_score']:.1f}}/100")

multipath = detect_rapid_variations(df)
print(f"Multitrajets: {{multipath['multipath_severity']}}")

tropo = detect_troposphere_bias(df)
print(f"Biais troposphère: {{tropo['altitude_bias_m']:.2f}} m")
'''
    
    with open("temp_analysis.py", "w") as f:
        f.write(script_content)

def create_temp_quick_analysis(csv_file, site_name):
    """Crée un script d'analyse rapide."""
    script_content = f'''
import pandas as pd
from scripts.statistics_calculator import compute_site_statistics

df = pd.read_csv(r"{csv_file}")
df['datetime'] = pd.to_datetime(df['datetime'])

print(f"=== ANALYSE RAPIDE {site_name} ===")
print(f"Points: {{len(df)}}")
print(f"Position: {{df.latitude_deg.mean():.6f}}, {{df.longitude_deg.mean():.6f}}")
print(f"Précision moyenne: {{df.accuracy_m.mean():.1f}} m")

stats = compute_site_statistics(df, "{site_name}")
print(f"RMS Horizontal: {{stats['rms_horizontal_m']:.3f}} m")
print(f"Score qualité: {{stats['data_quality_score']:.1f}}/100")
'''
    
    with open("temp_quick_analysis.py", "w") as f:
        f.write(script_content)

def cleanup_temp_files():
    """Nettoie les fichiers temporaires."""
    temp_files = ["temp_analysis.py", "temp_quick_analysis.py"]
    for temp_file in temp_files:
        if os.path.exists(temp_file):
            os.remove(temp_file)

if __name__ == "__main__":
    site_name = sys.argv[1] if len(sys.argv) > 1 else None
    process_new_gnss_files(site_name)
