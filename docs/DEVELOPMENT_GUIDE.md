# Guide de Développement - Ondocéan GNSS Qualify

## 🛠️ **GUIDE DE DÉVELOPPEMENT**

Ce guide s'adresse aux développeurs souhaitant contribuer, étendre ou maintenir le système Ondocéan GNSS Qualify.

## 🏗️ **ARCHITECTURE DE DÉVELOPPEMENT**

### **Structure Modulaire**

Le système suit une architecture modulaire avec séparation claire des responsabilités :

```
📦 ondocean-qualify-GNSS/
├── 🔧 scripts/           # Modules fonctionnels
│   ├── 📊 Core/          # Classification, features, ML
│   ├── 🌍 Geo/           # Contexte géographique
│   ├── 📱 Mobile/        # Qualification smartphone
│   └── 🔄 Utils/         # Utilitaires, conversion
├── ⚙️ config/            # Configurations YAML
├── 🧪 tests/             # Tests unitaires
├── 📚 docs/              # Documentation
└── 📋 templates/         # Templates rapports
```

### **Principes de Design**

#### **1. Séparation des Préoccupations**
- **Ingestion** : Conversion et standardisation des données
- **Classification** : Logique de classification environnementale
- **Qualification** : Calculs métriques et génération rapports
- **Visualisation** : Graphiques et cartes

#### **2. Extensibilité**
- Interfaces standardisées pour nouveaux classificateurs
- Configuration externalisée (YAML)
- Plugins pour nouveaux formats de données
- API modulaire pour intégrations

#### **3. Testabilité**
- Tests unitaires pour chaque module
- Données de test synthétiques
- Validation croisée des résultats
- Benchmarks de performance

## 🔧 **ENVIRONNEMENT DE DÉVELOPPEMENT**

### **Configuration Initiale**

```bash
# Clone et setup
git clone [repository-url]
cd ondocean-qualify-GNSS

# Environnement virtuel
python -m venv .venv
source .venv/bin/activate  # Linux/Mac
.venv\Scripts\activate     # Windows

# Installation développement
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Si disponible

# Pre-commit hooks (recommandé)
pip install pre-commit
pre-commit install
```

### **Outils de Développement**

#### **Linting et Formatage**
```bash
# Black (formatage code)
pip install black
black scripts/ tests/

# Flake8 (linting)
pip install flake8
flake8 scripts/ tests/

# isort (tri imports)
pip install isort
isort scripts/ tests/
```

#### **Tests**
```bash
# pytest
pip install pytest pytest-cov
pytest tests/ -v --cov=scripts/

# Tests spécifiques
python test_smartphone_qualification.py
python test_hybrid_classifier.py
```

#### **Documentation**
```bash
# Sphinx (si utilisé)
pip install sphinx sphinx-rtd-theme
sphinx-build -b html docs/ docs/_build/
```

## 📝 **STANDARDS DE CODE**

### **Style Python**

#### **Conventions de Nommage**
```python
# Classes : PascalCase
class SmartphoneQualificationGenerator:
    pass

# Fonctions/variables : snake_case
def calculate_rms_values(df):
    rms_horizontal = 0.0
    return rms_horizontal

# Constantes : UPPER_SNAKE_CASE
MAX_HDOP_THRESHOLD = 10.0
DEFAULT_CONFIG_PATH = "config/default.yaml"

# Fichiers : snake_case.py
# smartphone_qualification_generator.py
```

#### **Documentation**
```python
def classify_site_hybrid_v2(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
    """
    Classification hybride complète d'un site GNSS.
    
    Cette méthode combine règles expertes, machine learning et validation
    géographique pour une classification robuste.
    
    Args:
        df: DataFrame avec données GNSS standardisées
            Colonnes requises: datetime, latitude_deg, longitude_deg
            Colonnes optionnelles: snr_avg, hdop, num_sats_used
        lat: Latitude moyenne du site (degrés décimaux)
        lon: Longitude moyenne du site (degrés décimaux)
        
    Returns:
        Dict contenant:
            - type (str): Type d'environnement détecté
            - confidence (float): Confiance [0.0-1.0]
            - method (str): Méthode de classification utilisée
            - expert_result (dict): Résultat règles expertes
            - ml_result (dict): Résultat ML (si utilisé)
            - geo_validation (dict): Validation géographique
            
    Raises:
        ValueError: Si les données d'entrée sont invalides
        ClassificationError: Si la classification échoue
        
    Example:
        >>> classifier = HybridIntelligentClassifier()
        >>> df = pd.read_csv("data.csv")
        >>> result = classifier.classify_site_hybrid_v2(df, 48.7089, 2.1734)
        >>> print(f"Type: {result['type']}, Confiance: {result['confidence']:.2f}")
    """
```

#### **Type Hints**
```python
from typing import Dict, List, Optional, Tuple, Any, Union
import pandas as pd
import numpy as np

def calculate_cep_values(
    lat_errors: np.ndarray, 
    lon_errors: np.ndarray
) -> Tuple[float, float]:
    """Calcule CEP 50% et 95%."""
    pass

def load_config(config_path: Optional[str] = None) -> Dict[str, Any]:
    """Charge configuration YAML."""
    pass
```

### **Structure des Modules**

#### **Template Module Standard**
```python
#!/usr/bin/env python3
"""
Module de [description].
[Description détaillée du module et de son rôle]

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from pathlib import Path
import warnings

# Imports locaux
from scripts.utils import load_config, validate_dataframe


class MonNouveauModule:
    """
    [Description de la classe].
    
    Cette classe implémente [fonctionnalité] pour [objectif].
    
    Attributes:
        config: Configuration du module
        initialized: État d'initialisation
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Initialise le module.
        
        Args:
            config_path: Chemin vers fichier configuration
        """
        self.config = load_config(config_path)
        self.initialized = False
        self._setup()
    
    def _setup(self) -> None:
        """Configuration interne du module."""
        # Logique d'initialisation
        self.initialized = True
    
    def process_data(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Traite les données GNSS.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Résultats du traitement
            
        Raises:
            ValueError: Si données invalides
        """
        if not self.initialized:
            raise RuntimeError("Module non initialisé")
        
        # Validation
        validate_dataframe(df)
        
        # Traitement
        results = self._internal_processing(df)
        
        return results
    
    def _internal_processing(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Logique interne de traitement."""
        # Implémentation
        pass


# Fonctions utilitaires du module
def helper_function(data: np.ndarray) -> float:
    """Fonction utilitaire."""
    pass


# Point d'entrée si exécuté directement
if __name__ == "__main__":
    # Code de test/démo
    module = MonNouveauModule()
    print("Module initialisé avec succès")
```

## 🧪 **DÉVELOPPEMENT PILOTÉ PAR LES TESTS**

### **Structure des Tests**

```
tests/
├── test_classification.py      # Tests classification
├── test_qualification.py       # Tests qualification
├── test_data_processing.py     # Tests traitement données
├── fixtures/                   # Données de test
│   ├── sample_nmea.txt
│   ├── sample_csv.csv
│   └── expected_results.json
└── conftest.py                 # Configuration pytest
```

### **Template Test**

```python
#!/usr/bin/env python3
"""
Tests pour [module].
"""

import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import shutil

from scripts.mon_module import MonNouveauModule


class TestMonNouveauModule:
    """Tests pour MonNouveauModule."""
    
    @pytest.fixture
    def sample_data(self):
        """Données de test standardisées."""
        return pd.DataFrame({
            'datetime': pd.date_range('2025-01-01', periods=100, freq='1S'),
            'latitude_deg': 48.7089 + np.random.normal(0, 0.00001, 100),
            'longitude_deg': 2.1734 + np.random.normal(0, 0.00001, 100),
            'altitude_m': 150 + np.random.normal(0, 2, 100),
            'snr_avg': np.random.normal(42, 3, 100),
            'hdop': np.abs(np.random.normal(1.5, 0.3, 100))
        })
    
    @pytest.fixture
    def module_instance(self):
        """Instance du module pour tests."""
        return MonNouveauModule()
    
    def test_initialization(self):
        """Test initialisation module."""
        module = MonNouveauModule()
        assert module.initialized is True
        assert module.config is not None
    
    def test_process_data_valid(self, module_instance, sample_data):
        """Test traitement données valides."""
        result = module_instance.process_data(sample_data)
        
        assert isinstance(result, dict)
        assert 'status' in result
        assert result['status'] == 'success'
    
    def test_process_data_invalid(self, module_instance):
        """Test traitement données invalides."""
        invalid_data = pd.DataFrame({'invalid': [1, 2, 3]})
        
        with pytest.raises(ValueError):
            module_instance.process_data(invalid_data)
    
    def test_edge_cases(self, module_instance):
        """Test cas limites."""
        # DataFrame vide
        empty_df = pd.DataFrame()
        with pytest.raises(ValueError):
            module_instance.process_data(empty_df)
        
        # Données minimales
        minimal_df = pd.DataFrame({
            'datetime': [pd.Timestamp.now()],
            'latitude_deg': [48.7089],
            'longitude_deg': [2.1734]
        })
        result = module_instance.process_data(minimal_df)
        assert result is not None
    
    def test_performance(self, module_instance, sample_data):
        """Test performance."""
        import time
        
        start_time = time.time()
        result = module_instance.process_data(sample_data)
        processing_time = time.time() - start_time
        
        # Doit traiter en moins de 1 seconde
        assert processing_time < 1.0
        assert result is not None


# Tests d'intégration
class TestIntegration:
    """Tests d'intégration."""
    
    def test_full_pipeline(self):
        """Test pipeline complet."""
        # Test avec données réelles
        pass
    
    def test_compatibility(self):
        """Test compatibilité entre modules."""
        pass


# Utilitaires de test
def create_test_data(n_points: int = 100) -> pd.DataFrame:
    """Crée données de test standardisées."""
    return pd.DataFrame({
        'datetime': pd.date_range('2025-01-01', periods=n_points, freq='1S'),
        'latitude_deg': 48.7089 + np.random.normal(0, 0.00001, n_points),
        'longitude_deg': 2.1734 + np.random.normal(0, 0.00001, n_points),
        'altitude_m': 150 + np.random.normal(0, 2, n_points)
    })


if __name__ == "__main__":
    pytest.main([__file__])
```

### **Exécution des Tests**

```bash
# Tous les tests
pytest tests/ -v

# Tests spécifiques
pytest tests/test_classification.py -v

# Avec couverture
pytest tests/ --cov=scripts/ --cov-report=html

# Tests de performance
pytest tests/ -m "not slow"  # Exclure tests lents
```

### **Commits**

```bash
# Format recommandé
git commit -m "type(scope): description

Explication détaillée si nécessaire

Fixes #123"

# Types:
# feat: nouvelle fonctionnalité
# fix: correction bug
# docs: documentation
# style: formatage
# refactor: refactoring
# test: tests
# chore: maintenance
```

## 🔌 **EXTENSION DU SYSTÈME**

### **Ajouter un Nouveau Classificateur**

#### **1. Interface Classificateur**
```python
from abc import ABC, abstractmethod
from typing import Dict, Any
import pandas as pd

class BaseClassifier(ABC):
    """Interface base pour classificateurs."""
    
    @abstractmethod
    def classify(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
        """
        Classifie un site GNSS.
        
        Returns:
            {
                'type': str,        # Type environnement
                'confidence': float, # Confiance [0.0-1.0]
                'method': str,      # Méthode utilisée
                'details': dict     # Détails spécifiques
            }
        """
        pass
```

#### **2. Implémentation**
```python
class MonNouveauClassificateur(BaseClassifier):
    """Nouveau classificateur personnalisé."""
    
    def __init__(self, config_path: str = None):
        self.config = load_config(config_path)
        self.model = self._load_model()
    
    def classify(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
        """Implémentation classification."""
        # Extraction features
        features = self._extract_features(df)
        
        # Classification
        prediction = self.model.predict(features)
        confidence = self.model.predict_proba(features).max()
        
        return {
            'type': prediction,
            'confidence': confidence,
            'method': 'mon_nouveau_classificateur',
            'details': {
                'features_used': list(features.keys()),
                'model_version': self.model.version
            }
        }
    
    def _extract_features(self, df: pd.DataFrame) -> Dict[str, float]:
        """Extraction features spécifiques."""
        pass
    
    def _load_model(self):
        """Chargement modèle."""
        pass
```

#### **3. Intégration**
```python
# Dans intelligent_classifier.py
from scripts.mon_nouveau_classificateur import MonNouveauClassificateur

class HybridIntelligentClassifier:
    def __init__(self, config_path: str = None):
        # Classificateurs existants
        self.expert_classifier = ExpertRulesClassifier(config_path)
        self.ml_classifier = GNSSMLClassifier("ensemble")
        
        # Nouveau classificateur
        self.custom_classifier = MonNouveauClassificateur(config_path)
    
    def classify_site_hybrid_v3(self, df, lat, lon):
        """Version étendue avec nouveau classificateur."""
        # Logique intégrant le nouveau classificateur
        pass
```

### **Ajouter un Nouveau Format de Données**

#### **1. Parser Personnalisé**
```python
def parse_mon_format(file_path: str) -> pd.DataFrame:
    """
    Parse un nouveau format de données GNSS.
    
    Args:
        file_path: Chemin vers fichier
        
    Returns:
        DataFrame standardisé
    """
    # Lecture fichier
    with open(file_path, 'r') as f:
        content = f.read()
    
    # Parsing spécifique
    data = []
    for line in content.split('\n'):
        if line.startswith('$MONFORMAT'):
            parsed = parse_line_mon_format(line)
            data.append(parsed)
    
    # Conversion DataFrame
    df = pd.DataFrame(data)
    
    # Standardisation colonnes
    df = standardize_columns(df)
    
    return df

def parse_line_mon_format(line: str) -> Dict[str, Any]:
    """Parse une ligne du format."""
    fields = line.split(',')
    return {
        'timestamp': fields[1],
        'lat': float(fields[2]),
        'lon': float(fields[3]),
        # ... autres champs
    }
```

#### **2. Intégration dans DataLoader**
```python
# Dans data_loader.py
class GNSSDataLoader:
    def __init__(self):
        self.parsers = {
            '.nmea': parse_nmea_file,
            '.csv': parse_csv_file,
            '.gpx': parse_gpx_file,
            '.monformat': parse_mon_format  # Nouveau parser
        }
    
    def detect_format(self, file_path: str) -> str:
        """Détection format étendue."""
        extension = Path(file_path).suffix.lower()
        
        if extension in self.parsers:
            return extension
        
        # Détection par contenu
        with open(file_path, 'r') as f:
            first_line = f.readline()
            if first_line.startswith('$MONFORMAT'):
                return '.monformat'
        
        raise ValueError(f"Format non supporté: {file_path}")
```

### **Ajouter Nouvelles Métriques**

#### **1. Calcul Métrique**
```python
def calculate_ma_nouvelle_metrique(df: pd.DataFrame) -> Dict[str, float]:
    """
    Calcule une nouvelle métrique GNSS.
    
    Args:
        df: DataFrame avec données GNSS
        
    Returns:
        Dictionnaire avec métriques calculées
    """
    # Calculs spécifiques
    metrique_1 = df['snr_avg'].std() / df['snr_avg'].mean()
    metrique_2 = calculate_complex_metric(df)
    
    return {
        'ma_metrique_1': metrique_1,
        'ma_metrique_2': metrique_2,
        'ma_metrique_1_unit': 'ratio',
        'ma_metrique_2_unit': 'dB'
    }

def calculate_complex_metric(df: pd.DataFrame) -> float:
    """Calcul métrique complexe."""
    # Implémentation
    pass
```

#### **2. Intégration Qualification**
```python
# Dans qualification_statistics.py
def compute_extended_qualification_score(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """Score qualification étendu."""
    # Score base
    base_score = compute_qualification_score(metrics)
    
    # Contribution nouvelle métrique
    ma_metrique_score = 0.0
    if 'ma_metrique_1' in metrics:
        if metrics['ma_metrique_1'] < 0.1:
            ma_metrique_score = 100.0
        elif metrics['ma_metrique_1'] < 0.2:
            ma_metrique_score = 80.0
        else:
            ma_metrique_score = 50.0
    
    # Score final pondéré
    weights = {
        'base': 0.8,
        'ma_metrique': 0.2
    }
    
    final_score = (
        base_score['score'] * weights['base'] +
        ma_metrique_score * weights['ma_metrique']
    )
    
    return {
        **base_score,
        'score': final_score,
        'ma_metrique_score': ma_metrique_score
    }
```

## 📊 **MONITORING ET PERFORMANCE**

### **Profiling**

```python
import cProfile
import pstats
from functools import wraps

def profile_function(func):
    """Décorateur pour profiler une fonction."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        pr = cProfile.Profile()
        pr.enable()
        result = func(*args, **kwargs)
        pr.disable()
        
        stats = pstats.Stats(pr)
        stats.sort_stats('cumulative')
        stats.print_stats(10)  # Top 10
        
        return result
    return wrapper

# Usage
@profile_function
def ma_fonction_lente(df):
    # Code à profiler
    pass
```

### **Logging**

```python
import logging
from pathlib import Path

def setup_logging(level: str = "INFO", log_file: str = None):
    """Configure le système de logging."""
    log_format = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
    
    handlers = [logging.StreamHandler()]
    if log_file:
        handlers.append(logging.FileHandler(log_file))
    
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=handlers
    )

# Usage dans modules
logger = logging.getLogger(__name__)

def ma_fonction(df):
    logger.info("Début traitement données")
    logger.debug(f"DataFrame shape: {df.shape}")
    
    try:
        result = process_data(df)
        logger.info("Traitement réussi")
        return result
    except Exception as e:
        logger.error(f"Erreur traitement: {e}")
        raise
```

### **Métriques de Performance**

```python
import time
from contextlib import contextmanager

@contextmanager
def measure_time(operation_name: str):
    """Context manager pour mesurer temps d'exécution."""
    start_time = time.time()
    try:
        yield
    finally:
        end_time = time.time()
        duration = end_time - start_time
        logger.info(f"{operation_name} completed in {duration:.3f}s")

# Usage
with measure_time("Classification hybride"):
    result = classifier.classify_site_hybrid_v2(df, lat, lon)
```

## 🚀 **DÉPLOIEMENT ET DISTRIBUTION**

### **Packaging**

#### **setup.py**
```python
from setuptools import setup, find_packages

setup(
    name="ondocean-gnss-qualify",
    version="2.0.0",
    description="Système de qualification GNSS pour smartphones",
    long_description=open("README.md").read(),
    long_description_content_type="text/markdown",
    author="Ondocéan Team",
    author_email="contact@ondocean.com",
    url="https://github.com/ondocean/gnss-qualify",
    packages=find_packages(),
    install_requires=[
        "pandas>=1.5.0",
        "numpy>=1.21.0",
        "matplotlib>=3.5.0",
        "PyYAML>=6.0",
        "requests>=2.28.0",
    ],
    extras_require={
        "ml": ["scikit-learn>=1.1.0"],
        "dev": ["pytest>=7.0", "black>=22.0", "flake8>=4.0"],
    },
    entry_points={
        "console_scripts": [
            "gnss-qualify=scripts.analyze_complete_with_agps:main",
            "gnss-smartphone=scripts.smartphone_qualification_generator:main",
        ],
    },
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
    ],
    python_requires=">=3.8",
)
```

#### **pyproject.toml** (Alternative moderne)
```toml
[build-system]
requires = ["setuptools>=45", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "ondocean-gnss-qualify"
version = "2.0.0"
description = "Système de qualification GNSS pour smartphones"
readme = "README.md"
authors = [{name = "Ondocéan Team", email = "contact@ondocean.com"}]
license = {text = "MIT"}
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Science/Research",
    "Programming Language :: Python :: 3.8",
]
requires-python = ">=3.8"
dependencies = [
    "pandas>=1.5.0",
    "numpy>=1.21.0",
    "matplotlib>=3.5.0",
    "PyYAML>=6.0",
    "requests>=2.28.0",
]

[project.optional-dependencies]
ml = ["scikit-learn>=1.1.0"]
dev = ["pytest>=7.0", "black>=22.0", "flake8>=4.0"]

[project.scripts]
gnss-qualify = "scripts.analyze_complete_with_agps:main"
gnss-smartphone = "scripts.smartphone_qualification_generator:main"
```

### **Docker**

#### **Dockerfile**
```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Code application
COPY . .

# Point d'entrée
ENTRYPOINT ["python", "analyze_complete_with_agps.py"]
```

#### **docker-compose.yml**
```yaml
version: '3.8'

services:
  gnss-qualify:
    build: .
    volumes:
      - ./data:/app/data
      - ./outputs:/app/outputs
    environment:
      - PYTHONPATH=/app
    command: ["--smartphone-qualification"]
```

### **CI/CD**

#### **GitHub Actions** (`.github/workflows/ci.yml`)
```yaml
name: CI

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: [3.8, 3.9, '3.10']

    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python ${{ matrix.python-version }}
      uses: actions/setup-python@v3
      with:
        python-version: ${{ matrix.python-version }}
    
    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-cov
    
    - name: Lint with flake8
      run: |
        pip install flake8
        flake8 scripts/ tests/ --count --select=E9,F63,F7,F82 --show-source --statistics
    
    - name: Test with pytest
      run: |
        pytest tests/ -v --cov=scripts/ --cov-report=xml
    
    - name: Upload coverage
      uses: codecov/codecov-action@v3
      with:
        file: ./coverage.xml
```

---

*Guide de Développement mis à jour le 2025-10-15*  
*Copyright (c) 2025 Ondocéan GNSS Qualify Project*
