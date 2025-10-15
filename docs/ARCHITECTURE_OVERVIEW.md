# Architecture Overview - Ondocéan GNSS Qualify

## 🏗️ **ARCHITECTURE GÉNÉRALE**

Le système Ondocéan GNSS Qualify est une plateforme complète d'analyse et de qualification des performances GNSS, particulièrement optimisée pour les smartphones et récepteurs grand public.

### **📊 Vue d'Ensemble du Système**

```mermaid
graph TB
    A[Données GNSS Brutes] --> B[Ingestion & Conversion]
    B --> C[Extraction Features]
    C --> D[Classification Hybride]
    D --> E[Analyse A-GPS]
    E --> F[Qualification Smartphone]
    F --> G[Rapports & Visualisations]
    
    subgraph "Données d'Entrée"
        A1[NMEA Files]
        A2[Android Logs]
        A3[CSV/GPX]
        A4[Données Temps Réel]
    end
    
    subgraph "Classification"
        D1[Règles Expertes]
        D2[Machine Learning]
        D3[Validation Géographique]
    end
    
    subgraph "Sorties"
        G1[Rapports Texte]
        G2[Métriques JSON]
        G3[Graphiques]
        G4[Cartes Interactives]
    end
```

## 🔧 **COMPOSANTS PRINCIPAUX**

### **1. Ingestion de Données (`scripts/`)**

#### **Convertisseurs**
- `convert_gnss_logs.py` - Conversion logs Android/NMEA vers CSV standardisé
- `data_loader.py` - Chargement unifié multi-formats
- `ingest_and_analyze.py` - Pipeline d'ingestion automatisé

#### **Extracteurs de Features**
- `gnss_feature_extractor.py` - Features GNSS de base (SNR, HDOP, satellites)
- `advanced_feature_extractor.py` - Features ML avancées (multitrajets, géométrie)

### **2. Classification Intelligente (`scripts/intelligent_classifier.py`)**

#### **Système Hybride Multi-Niveaux**
```python
class HybridIntelligentClassifier:
    """
    Classification en 4 phases:
    1. Règles expertes (seuil 0.8)
    2. Machine Learning (seuil 0.7) 
    3. Validation géographique
    4. Fusion pondérée
    """
```

#### **Composants de Classification**
- `expert_rules_classifier.py` - Règles expertes pour cas évidents
- `ml_classifier.py` - Ensemble ML (Random Forest, Gradient Boosting, SVM)
- `geographic_context_analyzer.py` - Analyse contexte géographique
- `geo_gnss_validator.py` - Validation cohérence géo-GNSS

### **3. Analyseurs Spécialisés**

#### **Analyse A-GPS**
- `agps_analyzer.py` - Détection et analyse assistance GNSS
- `ionosphere_analyzer.py` - Analyse conditions ionosphériques
- `troposphere_analyzer.py` - Analyse conditions troposphériques

#### **Analyse Qualité Signal**
- `multipath_analyzer.py` - Détection et quantification multitrajets
- `statistics_calculator.py` - Calculs statistiques avancés

### **4. Qualification Smartphone**

#### **Générateur de Rapports**
- `smartphone_qualification_generator.py` - Générateur principal
- `qualification_statistics.py` - Calculs métriques avec chiffres significatifs
- `qualification_plots.py` - Visualisations spécialisées

## 📁 **STRUCTURE DES RÉPERTOIRES**

```
ondocean-qualify-GNSS/
├── 📂 config/                    # Configurations système
│   ├── environment_signatures.yaml      # Signatures environnements
│   ├── hybrid_classifier_config.yaml    # Config classificateur hybride
│   ├── smartphone_qualification_thresholds.yaml  # Seuils qualification
│   └── geographic_zones.yaml           # Zones géographiques
│
├── 📂 scripts/                   # Modules principaux (40 fichiers)
│   ├── 🔄 Ingestion: convert_gnss_logs.py, data_loader.py
│   ├── 🧠 Classification: intelligent_classifier.py, expert_rules_classifier.py
│   ├── 🤖 ML: ml_classifier.py, advanced_feature_extractor.py
│   ├── 🌍 Géo: geographic_context_analyzer.py, geo_gnss_validator.py
│   ├── 📊 Analyse: agps_analyzer.py, multipath_analyzer.py
│   └── 📱 Qualification: smartphone_qualification_generator.py
│
├── 📂 data/                      # Données (34 éléments)
│   ├── raw/                     # Données brutes NMEA/logs
│   ├── converted/               # Données converties CSV
│   ├── test_datasets/           # Jeux de test générés
│   └── reference/               # Données de référence
│
├── 📂 outputs/                   # Résultats (17 éléments)
│   ├── complete_reports/        # Rapports complets
│   ├── qualification/           # Rapports qualification smartphone
│   ├── agps_analysis/          # Analyses A-GPS
│   ├── maps/                   # Cartes interactives
│   └── plots/                  # Graphiques
│
├── 📂 templates/                 # Templates rapports
│   ├── smartphone_qualification_template.txt
│   └── smartphone_qualification_template.json
│
├── 📂 docs/                      # Documentation (10 fichiers)
│   ├── GNSS_Messages_and_AGPS_Guide.md
│   ├── deployment_diagram.puml
│   └── ARCHITECTURE_OVERVIEW.md (ce fichier)
│
└── 📂 tests/                     # Tests unitaires
    └── test_intelligent_classifier.py
```

## 🔄 **FLUX DE DONNÉES**

### **Pipeline Principal**

1. **Ingestion** (`analyze_complete_with_agps.py`)
   ```
   Données Brutes → Conversion → Standardisation → Validation
   ```

2. **Classification** (`intelligent_classifier.py`)
   ```
   Features → Règles Expertes → ML → Validation Géo → Décision
   ```

3. **Qualification** (`smartphone_qualification_generator.py`)
   ```
   Métriques → Calculs → Formatage → Rapports Multi-formats
   ```

### **Points d'Entrée Principaux**

```bash
# Analyse complète avec A-GPS
python analyze_complete_with_agps.py

# Qualification smartphone spécialisée  
python analyze_complete_with_agps.py --smartphone-qualification

# Test classificateur hybride
python test_hybrid_classifier.py

# Évaluation performances
python evaluate_hybrid_performance.py
```

## 🎯 **ENVIRONNEMENTS SUPPORTÉS**

### **Types de Classification**
- `REF_OPEN` - Zone de référence dégagée
- `URBAN_CANYON` - Canyon urbain dense
- `URBAN_MED` - Urbain modéré
- `PORT_METAL` - Port avec structures métalliques
- `CANOPY` - Sous couvert végétal
- `PLATEAU_DRY` - Plateau sec dégagé

### **Métriques de Qualification**
- **Précision** : RMS Horizontal/Vertical, CEP 50%/95%
- **Temporel** : TTFF, Disponibilité, Continuité
- **Signal** : SNR, HDOP, Nombre satellites
- **Score Global** : 0-100 avec niveaux (Excellent/Bon/Acceptable/Insuffisant)

## 🔧 **TECHNOLOGIES UTILISÉES**

### **Langages & Frameworks**
- **Python 3.8+** - Langage principal
- **Pandas** - Manipulation données
- **NumPy** - Calculs numériques
- **Scikit-learn** - Machine Learning
- **Matplotlib** - Visualisations
- **PyYAML** - Configuration
- **Requests** - APIs géographiques

### **Formats de Données**
- **NMEA 0183** - Standard maritime GNSS
- **Android GNSS Logs** - Logs système Android
- **CSV/JSON** - Échange de données
- **GPX/KML** - Formats géographiques

## 📊 **MÉTRIQUES & CHIFFRES SIGNIFICATIFS**

### **Justification Technique**
- **RMS (3 chiffres)** : Précision GPS civil ~1-5m, résolution 1mm
- **TTFF (1 décimale)** : Variation typique ±0.5s
- **SNR (1 décimale)** : Variation ±1 dB-Hz suffisante
- **HDOP (2 décimales)** : Seuils critiques à 0.1 près
- **Pourcentages (1 décimale)** : Résolution pratique 0.1%

### **Seuils de Qualification**
```yaml
EXCELLENT: RMS<1.0m, TTFF<5s, SNR>40dB-Hz, Disponibilité>99%
BON:       RMS<3.0m, TTFF<15s, SNR>35dB-Hz, Disponibilité>95%
ACCEPTABLE: RMS<5.0m, TTFF<30s, SNR>30dB-Hz, Disponibilité>90%
```

## 🚀 **ÉVOLUTIONS RÉCENTES**

### **Système Hybride (v2.0)**
- Classification multi-niveaux avec fusion intelligente
- Validation géographique automatique
- Gestion des cas ambigus par ML

### **Qualification Smartphone (v1.0)**
- Rapports spécialisés smartphones
- Chiffres significatifs justifiés techniquement
- Export multi-formats (TXT/JSON/CSV)
- Visualisations dédiées

### **Tests & Validation**
- Jeux de test synthétiques
- Validation croisée classificateurs
- Tests de performance comparative

## 📈 **PERFORMANCES SYSTÈME**

### **Précision Classification**
- **Baseline** : ~50% (classificateur original)
- **Hybride** : ~50% (en cours d'optimisation)
- **Cible** : >80% pour environnements standards

### **Temps de Traitement**
- **Conversion** : <5s pour 1000 points
- **Classification** : <2s par site
- **Qualification** : <3s génération complète

---

*Architecture mise à jour le 2025-10-15*  
*Copyright (c) 2025 Ondocéan GNSS Qualify Project*
