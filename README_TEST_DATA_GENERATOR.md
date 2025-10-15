# Générateur de Jeux de Données GNSS de Test

## Vue d'ensemble

Le générateur de jeux de données GNSS crée des datasets réalistes pour chaque type d'environnement à classifier. Ces données servent de référence pour valider et tester le système de classification intelligente.

## 🎯 Environnements Supportés

| Environnement | Description | Caractéristiques |
|---------------|-------------|------------------|
| **REF_OPEN** | Zone dégagée | Précision: 1-5m, SNR: 35-50 dB-Hz, HDOP: 0.8-2.0 |
| **URBAN_CANYON** | Canyon urbain | Précision: 8-25m, SNR: 20-35 dB-Hz, HDOP: 3.0-8.0 |
| **PORT_METAL** | Structures métalliques | Précision: 3-12m, SNR: 25-40 dB-Hz, HDOP: 2.0-5.0 |
| **CANOPY** | Sous végétation | Précision: 5-15m, SNR: 15-30 dB-Hz, HDOP: 2.5-6.0 |
| **URBAN_MED** | Urbain modéré | Précision: 2-8m, SNR: 28-42 dB-Hz, HDOP: 1.5-4.0 |
| **PLATEAU_DRY** | Plateau sec | Précision: 1.5-6m, SNR: 32-48 dB-Hz, HDOP: 0.9-2.5 |

## 🚀 Utilisation

### Génération de tous les environnements
```bash
python generate_test_datasets.py --duration 30 --frequency 1.0
```

### Génération d'un environnement spécifique
```bash
python generate_test_datasets.py --env REF_OPEN --duration 20
```

### Génération avec validation automatique
```bash
python generate_test_datasets.py --duration 15 --validate
```

## 📊 Paramètres

| Paramètre | Description | Défaut |
|-----------|-------------|--------|
| `--duration` | Durée en minutes | 30 |
| `--frequency` | Fréquence d'échantillonnage (Hz) | 1.0 |
| `--env` | Environnement spécifique | Tous |
| `--output` | Répertoire de sortie | `data/test_datasets` |
| `--config` | Fichier de configuration | `config/test_data_profiles.yaml` |
| `--validate` | Validation avec classification | False |

## 📁 Structure des Fichiers Générés

### Nommage
```
TEST_[ENV_TYPE]_[YYYYMMDD_HHMM].csv
```

Exemples :
- `TEST_REF_OPEN_20251015_1430.csv`
- `TEST_URBAN_CANYON_20251015_1445.csv`

### Format CSV
```csv
datetime,latitude_deg,longitude_deg,altitude_m,accuracy_m,num_sats_used,num_sats_in_view,hdop,vdop,snr_avg,env_type
2025-10-15T14:30:00Z,48.711042,2.219278,152.3,3.2,8,12,1.8,2.1,42.5,REF_OPEN
```

## 🔧 Configuration

Le fichier `config/test_data_profiles.yaml` définit les caractéristiques de chaque environnement :

```yaml
REF_OPEN:
  description: "Zone dégagée - Campus ENSTA"
  coordinates:
    lat: 48.711042
    lon: 2.219278
  gnss_characteristics:
    snr_range: [35, 50]
    hdop_range: [0.8, 2.0]
    satellites_used: [8, 12]
    accuracy_range: [1.0, 5.0]
  multipath_effects:
    severity: 0.1
    position_jumps_rate: 0.02
    oscillation_probability: 0.1
```

## 🌊 Effets Réalistes Simulés

### Multitrajets
- **Oscillations de position** : Fréquence 0.1-0.5 Hz
- **Sauts de position** : Amplitude proportionnelle à la précision
- **Dégradation SNR** : Corrélée à la sévérité

### Variations Temporelles
- **Dérive ionosphérique** : Oscillation lente 4π
- **Mouvement satellites** : Variation du nombre visible
- **Conditions atmosphériques** : Modulation SNR

### Bruit Réaliste
- **Position** : Gaussien proportionnel à la précision
- **HDOP** : Corrélé inversement au nombre de satellites
- **Précision** : Distribution log-normale

## 🔍 Validation

### Validation automatique des données
```bash
python validate_test_data.py
```

### Critères de validation
- **Points minimum** : 300 (5 min à 1Hz)
- **Cohérence position** : Variation < 0.01°
- **Caractéristiques environnement** : Conformes aux profils

### Test avec classification
```bash
python test_generated_data.py
```

## 📈 Statistiques Typiques

| Environnement | Précision (m) | SNR (dB-Hz) | HDOP | Satellites |
|---------------|---------------|-------------|------|------------|
| REF_OPEN | 2.5 ± 1.3 | 46.5 ± 3.4 | 1.1 ± 0.2 | 10.0 ± 1.6 |
| URBAN_CANYON | 19.1 ± 12.4 | 30.4 ± 3.4 | 6.8 ± 1.0 | 6.0 ± 1.5 |
| PORT_METAL | 9.6 ± 7.1 | 35.7 ± 3.4 | 3.5 ± 0.6 | 7.9 ± 1.6 |
| CANOPY | 12.7 ± 8.7 | 26.1 ± 3.4 | 5.3 ± 0.6 | 5.5 ± 1.1 |
| URBAN_MED | 4.9 ± 3.0 | 38.2 ± 3.1 | 2.8 ± 0.5 | 7.9 ± 1.6 |
| PLATEAU_DRY | 3.5 ± 1.8 | 44.0 ± 3.6 | 1.3 ± 0.3 | 9.9 ± 1.6 |

## 🛠️ Scripts Utilitaires

| Script | Description |
|--------|-------------|
| `generate_test_datasets.py` | Générateur principal |
| `validate_test_data.py` | Validation des datasets |
| `test_generated_data.py` | Test avec classification |
| `scripts/test_data_generator.py` | Module générateur |

## 🎯 Cas d'Usage

### 1. Test de Performance
Générer des datasets pour mesurer la précision du classificateur :
```bash
python generate_test_datasets.py --duration 20 --validate
```

### 2. Développement d'Algorithmes
Créer des données spécifiques pour tester de nouveaux algorithmes :
```bash
python generate_test_datasets.py --env URBAN_CANYON --duration 60
```

### 3. Validation Système
Vérifier le comportement sur tous les environnements :
```bash
python generate_test_datasets.py --duration 30
python validate_test_data.py
```

## 🔬 Détails Techniques

### Génération des Coordonnées
- **Bruit gaussien** : σ = précision × 0.3 / 111000
- **Dérive lente** : Amplitude = précision × 0.5 / 111000
- **Multitrajets** : Oscillations sinusoïdales

### Génération du SNR
- **Variation temporelle** : sin(3π × t) × 0.3 + 0.7
- **Bruit haute fréquence** : σ = (max - min) × 0.1
- **Dégradation multitrajets** : Réduction proportionnelle

### Génération HDOP
- **Corrélation satellites** : HDOP ∝ 1/nb_satellites
- **Bruit** : σ = (max - min) × 0.1
- **Plage réaliste** : Clipping selon environnement

## 📝 Notes d'Implémentation

- **Reproductibilité** : Seed aléatoire basé sur l'environnement
- **Performance** : Génération vectorisée avec NumPy
- **Extensibilité** : Ajout facile de nouveaux environnements
- **Validation** : Critères automatiques par type

---

*Générateur v1.0 - Octobre 2025 - OnDocean GNSS Qualify Project*
