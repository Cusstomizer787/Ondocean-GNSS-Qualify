# Guide Utilisateur - Ondocéan GNSS Qualify

## 🚀 **GUIDE D'UTILISATION COMPLET**

Ce guide vous accompagne dans l'utilisation du système Ondocéan GNSS Qualify pour analyser et qualifier les performances GNSS de vos appareils.

## 📋 **PRÉREQUIS**

### **Environnement Technique**
- **Python 3.8+** installé
- **Environnement virtuel** recommandé
- **Espace disque** : 500MB minimum
- **RAM** : 2GB minimum

### **Installation**
```bash
# Cloner le projet
git clone [repository-url]
cd ondocean-qualify-GNSS

# Créer environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
# ou
.venv\Scripts\activate     # Windows

# Installer dépendances
pip install -r requirements.txt
```

### **Dépendances Principales**
```
pandas>=1.5.0
numpy>=1.21.0
matplotlib>=3.5.0
PyYAML>=6.0
requests>=2.28.0
scikit-learn>=1.1.0  # Optionnel pour ML complet
```

## 📱 **ACQUISITION DE DONNÉES SMARTPHONE**

### **Étape 1 : Préparation du Smartphone**

#### **Configuration Android**
```
Paramètres → Localisation → Mode : "Haute précision"
Paramètres → Localisation → Améliorer la précision → Wi-Fi : Activé
Paramètres → Localisation → Améliorer la précision → Bluetooth : Activé
Paramètres → Batterie → Optimisation batterie → GPS Test : Désactiver
```

#### **Applications Recommandées**
1. **GPSTest** (Gratuit, Open Source)
   - Installation : Google Play Store
   - Export NMEA natif
   - Affichage détaillé satellites

2. **GPS Essentials** (Alternative)
   - Interface complète
   - Export GPX/KML
   - Cartes intégrées

### **Étape 2 : Acquisition des Données**

#### **Procédure Standard**
```bash
1. Ouvrir GPSTest
2. Aller dans Settings → Logging → Enable NMEA logging
3. Choisir emplacement de test (zone dégagée recommandée)
4. Démarrer enregistrement
5. Attendre acquisition signal (TTFF)
6. Maintenir position 10-30 minutes
7. Arrêter et sauvegarder
```

#### **Conditions Optimales**
- **Durée** : 10 minutes minimum, 30 minutes idéal
- **Fréquence** : 1 Hz minimum, 5 Hz recommandé
- **Météo** : Ciel dégagé, pas de précipitations
- **Position** : Éviter obstacles (bâtiments, arbres)

### **Étape 3 : Export des Données**

#### **Formats Supportés**
- **NMEA** (.nmea, .txt) - Recommandé
- **CSV** avec colonnes standardisées
- **GPX/KML** - Support limité
- **Android Logs** - Via ADB

#### **Structure CSV Attendue**
```csv
datetime,latitude_deg,longitude_deg,altitude_m,accuracy_m,snr_avg,hdop,num_sats_used
2025-10-15 16:30:00,48.7089,2.1734,150.2,2.5,42.3,1.2,9
2025-10-15 16:30:01,48.7089,2.1734,150.1,2.3,42.1,1.2,9
```

## 🔧 **UTILISATION DU SYSTÈME**

### **Analyse Complète (Recommandée)**

#### **Placement des Fichiers**
```bash
# Copier vos fichiers dans
data/raw/
├── mon_smartphone_test1.nmea
├── mon_smartphone_test2.csv
└── test_urbain.gpx
```

#### **Lancement Analyse**
```bash
# Analyse complète avec A-GPS
python analyze_complete_with_agps.py

# Qualification smartphone spécialisée
python analyze_complete_with_agps.py --smartphone-qualification
```

#### **Résultats Générés**
```
outputs/
├── complete_reports/
│   ├── global_analysis_report.txt
│   └── smartphone_qualification.txt
├── qualification/
│   ├── smartphone_metrics.json
│   └── smartphone_qualification_metrics.csv
├── agps_analysis/
│   └── SITE_*_agps_report.txt
└── maps/
    └── gnss_campaign_map.html
```

### **Analyse Personnalisée**

#### **Script Python Personnalisé**
```python
#!/usr/bin/env python3
from scripts.intelligent_classifier import HybridIntelligentClassifier
from scripts.smartphone_qualification_generator import SmartphoneQualificationGenerator
import pandas as pd

# Chargement données
df = pd.read_csv("data/raw/mes_donnees.csv")
df['datetime'] = pd.to_datetime(df['datetime'])

# Classification environnement
classifier = HybridIntelligentClassifier()
lat_mean = df['latitude_deg'].mean()
lon_mean = df['longitude_deg'].mean()

result = classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)

print(f"🌍 Environnement détecté: {result['type']}")
print(f"🎯 Confiance: {result['confidence']:.1%}")
print(f"🔧 Méthode: {result['method']}")

# Génération rapport qualification
generator = SmartphoneQualificationGenerator("outputs/")
success = generator.generate_qualification_report()

if success:
    print("✅ Rapport de qualification généré avec succès!")
```

## 📊 **INTERPRÉTATION DES RÉSULTATS**

### **Rapport de Qualification Smartphone**

#### **Métriques Principales**
```
=== PERFORMANCE POSITIONNELLE ===
RMS Horizontal: 0.359 m          # Précision horizontale
RMS Vertical: 0.220 m            # Précision verticale
CEP 50%: 0.30 m                  # 50% des points dans ce rayon
CEP 95%: 0.65 m                  # 95% des points dans ce rayon

=== PERFORMANCE TEMPORELLE ===
TTFF Moyen: 2.0 s                # Temps premier fix
Disponibilité: 95.0%             # Signal disponible
Continuité: 90.0%                # Sans interruption

=== QUALITÉ SIGNAL ===
SNR Moyen: 43.1 dB-Hz           # Force du signal
HDOP Moyen: 1.75                 # Géométrie satellites
Satellites: 8.3                  # Nombre utilisé

=== QUALIFICATION GLOBALE ===
Score: 96/100                    # Score global
Niveau: EXCELLENT                # Niveau qualification
```

#### **Interprétation des Niveaux**
- **EXCELLENT (90-100)** : Performance exceptionnelle, usage professionnel possible
- **BON (75-89)** : Bonne performance, navigation standard
- **ACCEPTABLE (60-74)** : Performance correcte, usage basique
- **INSUFFISANT (<60)** : Performance limitée, révision nécessaire

### **Classification d'Environnement**

#### **Types Détectés**
- **REF_OPEN** : Zone de référence dégagée (idéal)
- **URBAN_MED** : Urbain modéré (bon)
- **URBAN_CANYON** : Canyon urbain (difficile)
- **PORT_METAL** : Port avec structures métalliques (très difficile)
- **CANOPY** : Sous couvert végétal (difficile)
- **PLATEAU_DRY** : Plateau sec (bon)

#### **Méthodes de Classification**
- **expert_rules_validated** : Règles expertes avec validation géo
- **ml_geo_validated** : Machine Learning validé géographiquement
- **hybrid_weighted_fusion** : Fusion pondérée de toutes les méthodes

## 🎯 **CAS D'USAGE TYPIQUES**

### **1. Qualification Smartphone Personnel**

**Objectif** : Évaluer les performances GNSS de mon smartphone

**Procédure** :
1. Acquérir 15 minutes de données en zone dégagée
2. Placer fichier dans `data/raw/`
3. Lancer `python analyze_complete_with_agps.py --smartphone-qualification`
4. Consulter `outputs/complete_reports/smartphone_qualification.txt`

**Résultat attendu** : Score et niveau de qualification avec recommandations

### **2. Comparaison Multi-Appareils**

**Objectif** : Comparer plusieurs smartphones/récepteurs

**Procédure** :
1. Acquérir données même lieu, même durée pour chaque appareil
2. Nommer fichiers explicitement : `smartphone_A.nmea`, `smartphone_B.nmea`
3. Traiter séparément chaque fichier
4. Comparer scores et métriques dans les rapports CSV

### **3. Analyse Environnementale**

**Objectif** : Comprendre l'impact de l'environnement sur les performances

**Procédure** :
1. Acquérir données dans différents environnements
2. Analyser avec classification automatique
3. Comparer performances par type d'environnement
4. Utiliser cartes interactives pour visualisation

### **4. Validation A-GPS**

**Objectif** : Vérifier l'efficacité de l'assistance A-GPS

**Procédure** :
1. Test avec A-GPS activé
2. Test avec A-GPS désactivé (mode avion puis GPS seul)
3. Comparer TTFF et disponibilité
4. Consulter rapports A-GPS détaillés

## 🔍 **DIAGNOSTIC ET DÉPANNAGE**

### **Problèmes Courants**

#### **"Aucun fichier trouvé"**
```bash
# Vérifier présence fichiers
ls data/raw/

# Vérifier formats supportés
# Acceptés: .nmea, .txt, .csv, .gpx
```

#### **"Données insuffisantes"**
```bash
# Vérifier durée minimum
# Requis: >600 points (10 min à 1 Hz)
# Recommandé: >1800 points (30 min à 1 Hz)
```

#### **"Erreur colonnes manquantes"**
```bash
# Vérifier colonnes CSV requises:
# - datetime (format ISO ou timestamp)
# - latitude_deg (degrés décimaux)
# - longitude_deg (degrés décimaux)
# - altitude_m (optionnel mais recommandé)
```

#### **"Classification AMBIGUOUS"**
```bash
# Causes possibles:
# - Données trop courtes (<10 min)
# - Environnement mixte/transition
# - Qualité signal dégradée
# - Position instable

# Solutions:
# - Augmenter durée acquisition
# - Choisir environnement homogène
# - Vérifier conditions météo
```

### **Validation des Données**

#### **Script de Diagnostic**
```bash
# Diagnostic fichier NMEA
python diagnose_nmea.py data/raw/mon_fichier.nmea

# Validation données test
python validate_test_data.py
```

#### **Critères de Qualité**
- **Durée** : >10 minutes
- **Points** : >600 mesures
- **Continuité** : <10% de gaps
- **Précision** : Accuracy <50m
- **Satellites** : >4 en moyenne

## 📈 **OPTIMISATION DES PERFORMANCES**

### **Améliorer la Précision**

#### **Configuration Smartphone**
```
1. Activer tous les systèmes GNSS (GPS, Galileo, GLONASS, BeiDou)
2. Maintenir connexion réseau pour A-GPS
3. Désactiver économie d'énergie pendant test
4. Utiliser support stable (trépied smartphone)
```

#### **Conditions d'Acquisition**
```
1. Choisir zone dégagée (>15° élévation libre)
2. Éviter heures ionosphère perturbée (midi solaire)
3. Attendre stabilisation signal (2-3 minutes)
4. Maintenir position fixe pendant acquisition
```

### **Améliorer la Classification**

#### **Données Contextuelles**
```
1. Ajouter métadonnées environnement
2. Prendre photos du site
3. Noter conditions météo
4. Documenter obstacles visibles
```

#### **Durée Optimale par Environnement**
- **REF_OPEN** : 10 minutes suffisants
- **URBAN** : 20 minutes recommandés
- **CANOPY** : 30 minutes nécessaires
- **PORT** : 15 minutes avec mobilité

## 📋 **CHECKLIST QUALIFICATION**

### **Avant Acquisition**
- [ ] Smartphone configuré (haute précision)
- [ ] A-GPS activé (connexion réseau)
- [ ] Application GPS installée et testée
- [ ] Emplacement choisi et accessible
- [ ] Conditions météo favorables
- [ ] Batterie smartphone >50%

### **Pendant Acquisition**
- [ ] Signal acquis (TTFF confirmé)
- [ ] Position stable maintenue
- [ ] Durée minimum respectée (>10 min)
- [ ] Qualité signal surveillée (SNR >30)
- [ ] Aucune interruption majeure

### **Après Acquisition**
- [ ] Fichier sauvegardé et nommé
- [ ] Données copiées dans data/raw/
- [ ] Analyse lancée avec succès
- [ ] Rapports générés et consultés
- [ ] Résultats documentés

## 🎓 **FORMATION ET RESSOURCES**

### **Documentation Technique**
- `docs/ARCHITECTURE_OVERVIEW.md` - Architecture système
- `docs/API_REFERENCE.md` - Référence API complète
- `docs/GNSS_Messages_and_AGPS_Guide.md` - Guide GNSS/A-GPS

### **Exemples et Tutoriels**
- `demo_intelligent_classification.py` - Démo classification
- `test_smartphone_qualification.py` - Tests qualification
- `README_TEST_DATA_GENERATOR.md` - Génération données test

### **Support**
- Issues GitHub pour bugs et questions
- Documentation en ligne mise à jour
- Exemples de données dans `data/reference/`

---

*Guide Utilisateur mis à jour le 2025-10-15*  
*Copyright (c) 2025 Ondocéan GNSS Qualify Project*
