# 📊 Diagrammes PlantUML - Architecture GNSS Analysis

Ce dossier contient les diagrammes PlantUML pour comprendre l'architecture de la codebase d'analyse GNSS.

## 🗂️ Diagrammes Disponibles

### 1. **Architecture Overview** (`architecture_overview.puml`)
Vue d'ensemble de l'architecture système montrant :
- Modules d'entrée de données
- Pipeline de traitement
- Modules d'analyse spécialisés
- Génération des sorties

### 2. **Data Flow** (`data_flow.puml`)
Diagramme de séquence illustrant :
- Flux de données de bout en bout
- Interactions entre modules
- Étapes de transformation des données
- Génération des livrables

### 3. **Class Diagram** (`class_diagram.puml`)
Structure des classes principales :
- Modules de traitement des données
- Moteurs d'analyse (Multitrajets, Troposphère, Ionosphère)
- Générateurs de visualisation
- Pipeline principal

### 4. **Multipath Analysis Sequence** (`multipath_analysis_sequence.puml`)
Séquence détaillée de l'analyse des multitrajets :
- Détection des variations rapides
- Analyse des oscillations périodiques
- Calcul des statistiques SNR
- Génération des recommandations

### 5. **Data Structure** (`data_structure.puml`)
Modèle de données complet :
- Formats d'entrée (Android, NMEA, RINEX)
- Structure standardisée
- Résultats d'analyse
- Formats de sortie

### 6. **Deployment Diagram** (`deployment_diagram.puml`)
Architecture de déploiement :
- Environnement smartphone
- Station d'analyse
- Navigateur web
- Station de référence IGN

## 🔧 Utilisation des Diagrammes

### Visualisation en ligne
Utilisez [PlantText](https://www.planttext.com/) ou [PlantUML Online Server](http://www.plantuml.com/plantuml/uml/) :
1. Copiez le contenu d'un fichier `.puml`
2. Collez dans l'éditeur en ligne
3. Visualisez le diagramme généré

### Génération locale
Avec PlantUML installé localement :
```bash
# Générer tous les diagrammes
plantuml docs/*.puml

# Générer un diagramme spécifique
plantuml docs/architecture_overview.puml
```

### Intégration IDE
- **VS Code** : Extension PlantUML
- **IntelliJ** : Plugin PlantUML Integration
- **Eclipse** : PlantUML Plugin

## 📋 Guide de Lecture

### Pour les Développeurs
1. Commencez par **Architecture Overview** pour la vue globale
2. Consultez **Class Diagram** pour comprendre la structure du code
3. Étudiez **Data Flow** pour les interactions entre modules

### Pour les Analystes
1. **Data Structure** pour comprendre les formats de données
2. **Multipath Analysis Sequence** pour l'analyse détaillée
3. **Deployment Diagram** pour l'environnement d'exécution

### Pour les Chefs de Projet
1. **Architecture Overview** pour la vision système
2. **Deployment Diagram** pour l'infrastructure requise
3. **Data Flow** pour comprendre le processus complet

## 🎯 Points Clés de l'Architecture

### Modularité
- Chaque module d'analyse est indépendant
- Interface standardisée entre modules
- Facilite l'ajout de nouvelles analyses

### Extensibilité
- Support multi-formats d'entrée
- Pipeline configurable
- Sorties personnalisables

### Robustesse
- Validation des données à chaque étape
- Gestion d'erreurs intégrée
- Recommandations automatiques

## 🔄 Mise à Jour des Diagrammes

Lors de modifications du code :
1. Mettre à jour les diagrammes correspondants
2. Vérifier la cohérence entre diagrammes
3. Documenter les changements architecturaux

## 📚 Références

- [PlantUML Language Reference](https://plantuml.com/guide)
- [PlantUML Themes](https://plantuml.com/theme)
- [Diagramming Best Practices](https://plantuml.com/commons)
