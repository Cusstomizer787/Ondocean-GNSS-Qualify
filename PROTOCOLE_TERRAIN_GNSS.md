# Protocole de Collecte GNSS - Campagne OndOcéan/ILEMS

## Vue d'ensemble
Protocole détaillé pour la collecte de données GNSS smartphone dans 6 environnements autour du plateau de Saclay.

## Matériel requis

### Équipement principal
- **Smartphone** : Android (≥v7.0) ou iOS (≥v12.0)
- **Applications GNSS** :
  - Android : GPS Test, GPS Essentials, ou GNSS Logger
  - iOS : GPS Tracks, SensorLog, ou équivalent
- **Support smartphone** : Trépied ou fixation stable
- **Carnet de terrain** : Notes météo et observations
- **Montre/chronomètre** : Synchronisation temporelle

### Équipement optionnel
- **Récepteur RTK** : ArduSimple F9P ou équivalent (référence)
- **Capteur météo** : Température, pression, humidité
- **Appareil photo** : Documentation environnement
- **Powerbank** : Alimentation longue durée

## Sites de mesure (Saclay)

### 1. REF_OPEN - Zone dégagée ⭐ PRIORITÉ 1
- **Localisation** : Campus ENSTA Paris
- **Coordonnées** : 48.711042°N, 2.219278°E
- **Accès** : Parking visiteurs ENSTA
- **Caractéristiques** : Ciel dégagé, référence
- **Durée recommandée** : 60 min (analyse ionosphérique)
- **Obstacles** : Aucun significatif
- **Remarques** : Site de référence, conditions optimales

### 2. PORT_METAL - Structures métalliques ⭐ PRIORITÉ 1
- **Localisation** : Gare RER Massy-Palaiseau
- **Coordonnées** : 48.724567°N, 2.267890°E
- **Accès** : Parvis gare, côté quais
- **Caractéristiques** : Structures métalliques, toitures
- **Durée recommandée** : 30 min
- **Obstacles** : Auvents métalliques, signalisation
- **Remarques** : Multitrajets élevés attendus

### 3. URBAN_MED - Urbain modéré
- **Localisation** : Centre-ville Palaiseau
- **Coordonnées** : 48.713456°N, 2.221234°E
- **Accès** : Place de la Victoire
- **Caractéristiques** : Rues larges, bâtiments 3-4 étages
- **Durée recommandée** : 20 min
- **Obstacles** : Façades, arbres alignés
- **Remarques** : Environnement urbain typique

### 4. URBAN_CANYON - Canyon urbain ⭐ PRIORITÉ 2
- **Localisation** : Rue étroite Palaiseau/Massy
- **Coordonnées** : 48.713456°N, 2.221234°E (à préciser)
- **Accès** : Rues piétonnes centre-ville
- **Caractéristiques** : Façades proches, effet canyon
- **Durée recommandée** : 20 min
- **Obstacles** : Bâtiments hauts, rue étroite
- **Remarques** : Conditions GNSS dégradées

### 5. CANOPY - Sous végétation
- **Localisation** : Forêt de Verrières-le-Buisson
- **Coordonnées** : À déterminer sur site
- **Accès** : Sentiers forestiers
- **Caractéristiques** : Couverture végétale dense
- **Durée recommandée** : 20 min
- **Obstacles** : Canopée, feuillage
- **Remarques** : Atténuation signal, diffusion

### 6. PLATEAU_DRY - Plateau sec
- **Localisation** : Plateau de Saclay (zone agricole)
- **Coordonnées** : À déterminer (altitude ~150m)
- **Accès** : Chemins agricoles
- **Caractéristiques** : Terrain dégagé, altitude
- **Durée recommandée** : 30 min
- **Obstacles** : Aucun
- **Remarques** : Contraste troposphérique

## Paramètres de collecte

### Configuration smartphone
- **Fréquence d'échantillonnage** : 1 Hz (recommandé)
- **Format de sortie** : CSV ou GPX
- **Colonnes requises** :
  - datetime (UTC obligatoire)
  - latitude_deg, longitude_deg (WGS84)
  - altitude_m
  - accuracy_m (précision estimée)
  - num_sats_used, num_sats_in_view
  - hdop, vdop (si disponible)
  - snr_avg (rapport signal/bruit)

### Durées de mesure
- **Minimum absolu** : 20 minutes par site
- **Recommandé standard** : 30 minutes
- **Analyse ionosphérique** : 60 minutes (REF_OPEN)
- **Sessions multiples** : Espacées de 2h minimum

### Conditions météorologiques
- **Optimal** : Ciel dégagé, vent faible
- **Acceptable** : Nuages épars, pas de précipitations
- **À éviter** : Pluie, orage, brouillard dense
- **Noter** : Température, pression, humidité, vent

## Planning recommandé

### Horaires optimaux
- **06h00-10h00** : Conditions ionosphériques calmes
- **10h00-14h00** : Acceptable, activité modérée
- **14h00-18h00** : Activité ionosphérique croissante
- **18h00-22h00** : À éviter (scintillation)

### Séquence de collecte (1 journée)
```
07h00-08h00 : REF_OPEN (60 min) - Référence + ionosphère
08h30-09h00 : PORT_METAL (30 min) - Multitrajets
09h30-09h50 : URBAN_MED (20 min) - Urbain modéré
10h30-10h50 : URBAN_CANYON (20 min) - Canyon
11h30-11h50 : CANOPY (20 min) - Végétation
12h30-13h00 : PLATEAU_DRY (30 min) - Troposphère
```

### Planning multi-jours
- **Jour 1** : Sites prioritaires (REF_OPEN, PORT_METAL, URBAN_CANYON)
- **Jour 2** : Sites complémentaires (URBAN_MED, CANOPY, PLATEAU_DRY)
- **Jour 3** : Répétition conditions différentes (météo, heure)

## Procédure de mesure

### Préparation (10 min avant)
1. **Vérifier équipement** : Batterie, espace stockage
2. **Configurer application** : Fréquence 1Hz, format CSV
3. **Positionner smartphone** : Stable, écran vers le ciel
4. **Noter conditions** : Météo, obstacles, heure
5. **Synchroniser heure** : UTC de référence

### Pendant la mesure
1. **Démarrer enregistrement** : Noter heure de début
2. **Maintenir position** : Éviter mouvements brusques
3. **Observer environnement** : Noter événements particuliers
4. **Surveiller qualité** : Nombre satellites, précision
5. **Documenter** : Photos environnement si nécessaire

### Fin de mesure
1. **Arrêter enregistrement** : Noter heure de fin
2. **Vérifier fichier** : Taille, format, intégrité
3. **Sauvegarder** : Copie de sécurité immédiate
4. **Nommer fichier** : Convention `SITE_YYYYMMDD_HHMM.csv`
5. **Compléter fiche** : Observations, conditions

## Format des données

### Nommage des fichiers
```
REF_OPEN_20241013_0800.csv
PORT_METAL_20241013_0900.csv
URBAN_CANYON_20241013_1030.csv
```

### Structure CSV requise
```csv
datetime,latitude_deg,longitude_deg,altitude_m,accuracy_m,num_sats_used,num_sats_in_view,hdop,vdop,snr_avg,env_type,remarks
2024-10-13T08:00:00Z,48.711042,2.219278,152.3,3.2,8,12,1.8,2.1,42.5,REF_OPEN,Clear sky
```

### Validation sur site
- **Nombre de points** : ≥1200 pour 20 min à 1Hz
- **Coordonnées cohérentes** : Pas de sauts >100m
- **Précision acceptable** : <50m pour 90% des points
- **Satellites suffisants** : ≥4 utilisés, ≥6 visibles

## Fiche de terrain

### Informations générales
- **Date** : ___________
- **Opérateur** : ___________
- **Smartphone** : Marque/Modèle ___________
- **Application** : ___________
- **Version** : ___________

### Par site de mesure
- **Site** : ___________
- **Heure début** : ___________
- **Heure fin** : ___________
- **Durée effective** : ___________
- **Météo** : T°___ P°___ H°___ Vent___
- **Obstacles visibles** : ___________
- **Événements particuliers** : ___________
- **Qualité subjective** : Excellent/Bon/Moyen/Mauvais
- **Fichier généré** : ___________

## Contrôle qualité

### Critères d'acceptation
- **Durée minimum** : 20 min effectives
- **Continuité** : <5% de points manquants
- **Précision** : Médiane <20m
- **HDOP** : Médiane <5.0
- **Satellites** : Moyenne ≥6 visibles

### Actions si qualité insuffisante
1. **Répéter mesure** : Même site, conditions similaires
2. **Changer position** : Décaler de 10-20m
3. **Attendre conditions** : Météo plus favorable
4. **Documenter problème** : Pour analyse ultérieure

## Sécurité et réglementation

### Précautions
- **Sécurité routière** : Attention circulation
- **Propriété privée** : Autorisation si nécessaire
- **Équipement** : Surveillance matériel
- **Météo** : Conditions dangereuses

### Réglementation
- **Données personnelles** : Pas de géolocalisation sensible
- **Vie privée** : Éviter zones résidentielles privées
- **Autorisation** : Campus, gares (si requis)

## Traitement post-collecte

### Immédiat (sur site)
1. **Vérification fichiers** : Intégrité, taille
2. **Sauvegarde** : Cloud ou support externe
3. **Nommage** : Convention établie
4. **Fiche terrain** : Complète et lisible

### Retour laboratoire
1. **Archivage** : Structure de dossiers
2. **Validation** : Scripts de contrôle qualité
3. **Analyse** : Pipeline automatique
4. **Rapport** : Génération résultats

## Contacts et support

### Urgence technique
- **Support IT** : [À définir]
- **Responsable campagne** : [À définir]

### Validation scientifique
- **ILEMS** : [Contact]
- **OndOcéan** : [Contact]

---
*Protocole v1.0 - Octobre 2024 - Usage interne OndOcéan/ILEMS*
