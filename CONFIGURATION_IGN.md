# Configuration Accès IGN - Géoportail

## Obtention d'une clé API IGN gratuite

### Étape 1 : Création du compte
1. Aller sur [https://geoservices.ign.fr/](https://geoservices.ign.fr/)
2. Cliquer sur "S'inscrire" ou "Créer un compte"
3. Remplir le formulaire d'inscription
4. Valider l'email de confirmation

### Étape 2 : Création d'une application
1. Se connecter à l'espace personnel
2. Aller dans "Mes applications"
3. Cliquer sur "Créer une nouvelle application"
4. Remplir les informations :
   - **Nom** : "GNSS Campaign Analysis"
   - **Description** : "Analyse campagne qualification GNSS smartphone"
   - **URL** : http://localhost (pour usage local)
   - **Type** : Application web

### Étape 3 : Sélection des couches
Cocher les couches suivantes (gratuites) :
- ✅ **GEOGRAPHICALGRIDSYSTEMS.PLANIGNV2** (Plan IGN v2)
- ✅ **ORTHOIMAGERY.ORTHOPHOTOS** (Photos aériennes)
- ✅ **GEOGRAPHICALGRIDSYSTEMS.MAPS** (Cartes IGN)

### Étape 4 : Récupération de la clé
1. Valider la création de l'application
2. Noter la **clé API** générée (format : `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`)
3. Cette clé permet 1 000 000 requêtes/mois (largement suffisant)

## Configuration dans le code

### Méthode 1 : Modification directe
Éditer le fichier `scripts/map_generator.py` ligne 20 :

```python
IGN_API_KEY = "votre-cle-api-ici"  # Remplacer par votre clé
```

### Méthode 2 : Variable d'environnement (recommandé)
1. Créer un fichier `.env` à la racine du projet :
```bash
IGN_API_KEY=votre-cle-api-ici
```

2. Modifier `map_generator.py` pour utiliser la variable :
```python
import os
from dotenv import load_dotenv

load_dotenv()
IGN_API_KEY = os.getenv('IGN_API_KEY', 'choisirgeoportail')
```

3. Installer python-dotenv :
```bash
pip install python-dotenv
```

## Test de la configuration

### Vérification manuelle
Tester l'URL dans un navigateur :
```
https://wxs.ign.fr/VOTRE_CLE/geoportail/wmts?SERVICE=WMTS&REQUEST=GetCapabilities&VERSION=1.0.0
```

### Test avec le pipeline
```bash
cd scripts
python ingest_and_analyze.py
```

Vérifier que la carte interactive `outputs/maps/gnss_campaign_map.html` s'affiche correctement avec les tuiles IGN.

## Fallback automatique

Le système utilise automatiquement OpenStreetMap si :
- La clé IGN est invalide
- Le quota est dépassé
- Le service IGN est indisponible

Aucune action requise, le fallback est transparent.

## Limites et quotas

### Clé gratuite IGN
- **Requêtes/mois** : 1 000 000
- **Requêtes/seconde** : 10
- **Usage** : Non commercial uniquement

### Estimation consommation
Pour une campagne GNSS typique :
- **Points de mesure** : ~6000 (6 sites × 1000 points)
- **Tuiles carte** : ~200-500 selon zoom
- **Total estimé** : <1000 requêtes/campagne

## Dépannage

### Erreur "Invalid API key"
1. Vérifier la clé dans le code
2. Contrôler les couches autorisées
3. Vérifier que l'application est active

### Cartes vides ou grises
1. Ouvrir la console navigateur (F12)
2. Chercher erreurs 403/401 (authentification)
3. Vérifier la connectivité internet

### Quota dépassé
1. Vérifier usage dans l'espace IGN
2. Attendre le renouvellement mensuel
3. Utiliser le fallback OpenStreetMap

## Support

### Documentation officielle
- [Guide IGN WMTS](https://geoservices.ign.fr/documentation/services/api-et-services-ogc/images-tuilees-wmts-ogc)
- [Exemples d'intégration](https://geoservices.ign.fr/documentation/services/utilisation-web)

### Contact IGN
- Support technique : [support.geoservices@ign.fr](mailto:support.geoservices@ign.fr)
- Documentation : [https://geoservices.ign.fr/documentation](https://geoservices.ign.fr/documentation)

---
*Configuration IGN v1.0 - Octobre 2024*
