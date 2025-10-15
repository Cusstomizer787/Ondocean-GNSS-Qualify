#!/usr/bin/env python3
"""
Script de diagnostic pour analyser le contenu des fichiers NMEA.
Usage: python diagnose_nmea.py [chemin_fichier_nmea]
"""

import sys
from pathlib import Path
import re
from collections import Counter

def diagnose_nmea_file(file_path):
    """
    Diagnostic complet d'un fichier NMEA.
    
    Args:
        file_path: Chemin vers le fichier NMEA
    """
    print(f"=== DIAGNOSTIC FICHIER NMEA ===")
    print(f"Fichier: {file_path}")
    
    if not Path(file_path).exists():
        print(f"❌ Fichier non trouvé: {file_path}")
        return
    
    # Compteurs
    total_lines = 0
    nmea_lines = 0
    message_types = Counter()
    gga_variants = Counter()
    sample_messages = {}
    
    print(f"\n📊 ANALYSE DU CONTENU...")
    
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line_num, line in enumerate(f, 1):
            total_lines += 1
            line = line.strip()
            
            # Détecter les lignes NMEA
            if '$' in line:
                nmea_lines += 1
                
                # Extraire le type de message NMEA
                nmea_match = re.search(r'\$([A-Z]{2}[A-Z]{3})', line)
                if nmea_match:
                    msg_type = nmea_match.group(1)
                    message_types[msg_type] += 1
                    
                    # Garder un échantillon de chaque type
                    if msg_type not in sample_messages:
                        sample_messages[msg_type] = line[:100] + "..." if len(line) > 100 else line
                
                # Rechercher spécifiquement les variantes GGA
                if 'GGA' in line:
                    gga_match = re.search(r'\$([A-Z]{2}GGA)', line)
                    if gga_match:
                        gga_variant = gga_match.group(1)
                        gga_variants[gga_variant] += 1
            
            # Arrêter après 1000 lignes pour l'échantillonnage
            if line_num > 1000:
                break
    
    # Résultats du diagnostic
    print(f"\n📈 STATISTIQUES:")
    print(f"   Lignes totales: {total_lines}")
    print(f"   Lignes NMEA: {nmea_lines}")
    print(f"   Pourcentage NMEA: {nmea_lines/total_lines*100:.1f}%" if total_lines > 0 else "   Pourcentage NMEA: 0%")
    
    print(f"\n📡 TYPES DE MESSAGES NMEA DÉTECTÉS:")
    if message_types:
        for msg_type, count in message_types.most_common():
            print(f"   {msg_type}: {count} messages")
    else:
        print("   ❌ Aucun message NMEA standard détecté")
    
    print(f"\n🎯 MESSAGES GGA SPÉCIFIQUEMENT:")
    if gga_variants:
        for gga_type, count in gga_variants.most_common():
            print(f"   ✅ {gga_type}: {count} messages")
    else:
        print("   ❌ AUCUN MESSAGE GGA TROUVÉ")
        print("   📋 Messages GGA attendus: GPGGA, GNGGA, GLGGA, GAGGA")
    
    print(f"\n📝 ÉCHANTILLONS DE MESSAGES:")
    for msg_type, sample in sample_messages.items():
        print(f"   {msg_type}: {sample}")
    
    # Diagnostic spécifique du problème
    print(f"\n🔍 DIAGNOSTIC DU PROBLÈME:")
    
    if not message_types:
        print("   🚨 PROBLÈME: Aucun message NMEA détecté")
        print("   💡 SOLUTIONS:")
        print("      - Vérifier l'encodage du fichier (UTF-8, ASCII)")
        print("      - Vérifier le format du fichier (peut être binaire)")
        print("      - Vérifier que c'est bien un fichier NMEA")
    
    elif not gga_variants:
        print("   🚨 PROBLÈME: Messages NMEA présents mais aucun GGA")
        print("   💡 SOLUTIONS:")
        print("      - Fichier contient d'autres types de messages NMEA")
        print("      - Application GNSS configurée pour exporter seulement certains messages")
        print("      - Essayer d'analyser d'autres types de messages (RMC, GSV)")
        
        # Suggestions basées sur les messages présents
        if 'GPRMC' in message_types or 'GNRMC' in message_types:
            print("      ✅ Messages RMC détectés - contiennent position basique")
        if 'GPGSV' in message_types or 'GNGSV' in message_types:
            print("      ✅ Messages GSV détectés - contiennent info satellites")
    
    else:
        print("   ✅ Messages GGA détectés - Le parser devrait fonctionner")
        print("   🔧 Si l'erreur persiste, vérifier:")
        print("      - Format exact des coordonnées dans GGA")
        print("      - Présence de caractères spéciaux")
        print("      - Intégrité des messages (checksum)")

def check_nmea_parsing_compatibility(file_path):
    """
    Teste la compatibilité avec le parser actuel.
    """
    print(f"\n🧪 TEST DE COMPATIBILITÉ PARSER...")
    
    compatible_lines = 0
    total_gga = 0
    
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            line = line.strip()
            
            # Test du pattern utilisé dans convert_gnss_logs.py
            if '$GPGGA' in line or '$GNGGA' in line:
                total_gga += 1
                
                # Test de parsing basique
                if line.startswith('$'):
                    parts = line.split(',')
                    if len(parts) >= 15:  # Condition du parser
                        lat_raw = parts[2]
                        lon_raw = parts[4]
                        if lat_raw and lon_raw:
                            compatible_lines += 1
    
    print(f"   Messages GGA trouvés: {total_gga}")
    print(f"   Messages compatibles parser: {compatible_lines}")
    
    if total_gga == 0:
        print("   ❌ Aucun message GGA compatible détecté")
    elif compatible_lines == 0:
        print("   ⚠️  Messages GGA présents mais format incompatible")
    else:
        print(f"   ✅ {compatible_lines}/{total_gga} messages compatibles")

def suggest_alternative_parsing(file_path):
    """
    Suggère des alternatives de parsing.
    """
    print(f"\n💡 ALTERNATIVES DE PARSING:")
    
    # Chercher d'autres types de messages utiles
    alternatives = {
        'RMC': 'Recommended Minimum Course - Position + vitesse + cap',
        'GLL': 'Geographic Position - Latitude/Longitude',
        'VTG': 'Track Made Good and Ground Speed',
        'GSA': 'GPS DOP and Active Satellites',
        'GSV': 'GPS Satellites in View'
    }
    
    found_alternatives = []
    
    with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
        content = f.read()
        
        for alt_type, description in alternatives.items():
            if f'${alt_type}' in content or f'GP{alt_type}' in content or f'GN{alt_type}' in content:
                found_alternatives.append((alt_type, description))
    
    if found_alternatives:
        print("   Messages alternatifs disponibles:")
        for alt_type, desc in found_alternatives:
            print(f"   ✅ {alt_type}: {desc}")
        
        if 'RMC' in [alt[0] for alt in found_alternatives]:
            print("\n   🎯 RECOMMANDATION: Utiliser RMC comme alternative à GGA")
            print("      RMC contient position, vitesse et timestamp")
    else:
        print("   ❌ Aucune alternative NMEA standard trouvée")

if __name__ == "__main__":
    # Chercher automatiquement les fichiers NMEA si aucun spécifié
    if len(sys.argv) > 1:
        nmea_file = sys.argv[1]
    else:
        # Chercher dans data/raw/
        raw_path = Path("data/raw")
        nmea_files = list(raw_path.glob("*.nmea"))
        
        if nmea_files:
            nmea_file = str(nmea_files[0])
            print(f"Fichier NMEA trouvé automatiquement: {nmea_file}")
        else:
            print("❌ Aucun fichier NMEA trouvé dans data/raw/")
            print("Usage: python diagnose_nmea.py [chemin_fichier.nmea]")
            sys.exit(1)
    
    # Lancer le diagnostic
    diagnose_nmea_file(nmea_file)
    check_nmea_parsing_compatibility(nmea_file)
    suggest_alternative_parsing(nmea_file)
