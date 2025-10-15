# API Reference - Ondocéan GNSS Qualify

## 📚 **RÉFÉRENCE API COMPLÈTE**

Cette documentation présente l'API complète du système Ondocéan GNSS Qualify, organisée par modules fonctionnels.

## 🔧 **MODULES PRINCIPAUX**

### **1. Classification Intelligente**

#### **`intelligent_classifier.py`**

##### **Classe `IntelligentSiteClassifier`**
```python
class IntelligentSiteClassifier:
    """Classificateur GNSS intelligent original."""
    
    def __init__(self, config_path: str = None)
    def classify_site(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]
    def get_environment_signature(self, env_type: str) -> Dict[str, Any]
```

##### **Classe `HybridIntelligentClassifier`**
```python
class HybridIntelligentClassifier:
    """Classificateur hybride multi-niveaux."""
    
    def __init__(self, config_path: str = None)
    def classify_site_hybrid_v2(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]
    def make_final_decision(self, expert_result, ml_result, geo_validation, geo_context) -> Dict[str, Any]
    def _weighted_fusion(self, expert_result, ml_result, geo_validation, geo_context) -> Dict[str, Any]
```

**Exemple d'utilisation :**
```python
from scripts.intelligent_classifier import HybridIntelligentClassifier

classifier = HybridIntelligentClassifier()
result = classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)

print(f"Type: {result['type']}")
print(f"Confiance: {result['confidence']:.3f}")
print(f"Méthode: {result['method']}")
```

### **2. Règles Expertes**

#### **`expert_rules_classifier.py`**

##### **Classe `ExpertRulesClassifier`**
```python
class ExpertRulesClassifier:
    """Classificateur basé sur règles expertes."""
    
    def __init__(self, config_path: str = None)
    def classify_obvious_cases(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]
    def detect_ref_open_obvious(self, df: pd.DataFrame) -> Dict[str, Any]
    def detect_canopy_obvious(self, df: pd.DataFrame) -> Dict[str, Any]
    def detect_plateau_obvious(self, df: pd.DataFrame) -> Dict[str, Any]
    def detect_urban_canyon_obvious(self, df: pd.DataFrame) -> Dict[str, Any]
    def exclude_port_metal_false_positives(self, df: pd.DataFrame, geo_context: Dict) -> Dict[str, Any]
```

**Paramètres de retour :**
```python
{
    'type': str,           # Type d'environnement détecté
    'confidence': float,   # Confiance [0.0-1.0]
    'method': str,         # Méthode utilisée
    'details': dict        # Détails du calcul
}
```

### **3. Machine Learning**

#### **`ml_classifier.py`**

##### **Classe `GNSSMLClassifier`**
```python
class GNSSMLClassifier:
    """Classificateur ML avec ensemble de modèles."""
    
    def __init__(self, model_type: str = "ensemble")
    def train(self, X: np.ndarray, y: np.ndarray) -> bool
    def predict_with_confidence(self, features: Dict[str, float]) -> Dict[str, Any]
    def get_feature_importance(self) -> Dict[str, float]
    def cross_validate(self, X: np.ndarray, y: np.ndarray, cv: int = 5) -> Dict[str, float]
```

**Modèles supportés :**
- `"random_forest"` - Random Forest
- `"gradient_boosting"` - Gradient Boosting
- `"svm"` - Support Vector Machine
- `"ensemble"` - Ensemble des trois modèles

### **4. Extraction de Features**

#### **`advanced_feature_extractor.py`**

##### **Classe `AdvancedGNSSFeatureExtractor`**
```python
class AdvancedGNSSFeatureExtractor:
    """Extracteur de features GNSS avancées."""
    
    def extract_all_features(self, df: pd.DataFrame) -> Dict[str, float]
    def extract_temporal_signatures(self, df: pd.DataFrame) -> Dict[str, float]
    def extract_multipath_patterns(self, df: pd.DataFrame) -> Dict[str, float]
    def extract_snr_dynamics(self, df: pd.DataFrame) -> Dict[str, float]
    def extract_geometric_features(self, df: pd.DataFrame) -> Dict[str, float]
    def extract_contextual_ratios(self, df: pd.DataFrame) -> Dict[str, float]
```

**Features extraites :**
```python
{
    # Temporelles
    'snr_trend_slope': float,
    'hdop_stability': float,
    'position_jump_rate': float,
    
    # Multitrajets
    'multipath_severity': float,
    'snr_variability': float,
    'carrier_phase_noise': float,
    
    # Géométriques
    'satellite_geometry_quality': float,
    'elevation_diversity': float,
    'azimuth_coverage': float,
    
    # Contextuelles
    'urban_indicator': float,
    'canopy_indicator': float,
    'open_sky_ratio': float
}
```

### **5. Validation Géographique**

#### **`geographic_context_analyzer.py`**

##### **Classe `GeographicContextAnalyzer`**
```python
class GeographicContextAnalyzer:
    """Analyseur de contexte géographique."""
    
    def __init__(self, offline_mode: bool = True)
    def get_context(self, lat: float, lon: float) -> Dict[str, Any]
    def get_elevation(self, lat: float, lon: float) -> float
    def get_land_use(self, lat: float, lon: float) -> str
    def get_building_density(self, lat: float, lon: float) -> float
    def get_water_proximity(self, lat: float, lon: float) -> float
```

#### **`geo_gnss_validator.py`**

##### **Classe `GeoGNSSValidator`**
```python
class GeoGNSSValidator:
    """Validateur cohérence géo-GNSS."""
    
    def validate_classification_consistency(self, classification: Dict, geo_context: Dict) -> Dict[str, Any]
    def suggest_alternatives(self, classification: Dict, geo_context: Dict) -> List[Dict[str, Any]]
    def calculate_geo_confidence_adjustment(self, classification: Dict, geo_context: Dict) -> float
```

### **6. Qualification Smartphone**

#### **`smartphone_qualification_generator.py`**

##### **Classe `SmartphoneQualificationGenerator`**
```python
class SmartphoneQualificationGenerator:
    """Générateur de rapports de qualification smartphone."""
    
    def __init__(self, data_path: str)
    def load_analysis_data(self) -> bool
    def calculate_qualification_metrics(self) -> Dict[str, Any]
    def generate_qualification_report(self) -> bool
    def export_to_formats(self, formats: List[str]) -> bool
```

**Métriques calculées :**
```python
{
    # Précision
    'rms_horizontal': float,    # RMS horizontal (m)
    'rms_vertical': float,      # RMS vertical (m)
    'cep_50': float,           # CEP 50% (m)
    'cep_95': float,           # CEP 95% (m)
    
    # Temporel
    'ttff_mean': float,        # TTFF moyen (s)
    'availability': float,     # Disponibilité (%)
    'continuity': float,       # Continuité (%)
    
    # Signal
    'snr_mean': float,         # SNR moyen (dB-Hz)
    'hdop_mean': float,        # HDOP moyen
    'satellites_used': float,  # Satellites utilisés
    
    # Qualification
    'score': float,            # Score global [0-100]
    'level': str              # Niveau (EXCELLENT/BON/ACCEPTABLE/INSUFFISANT)
}
```

#### **`qualification_statistics.py`**

##### **Fonctions Statistiques**
```python
def calculate_cep_values(lat_errors: np.ndarray, lon_errors: np.ndarray) -> Tuple[float, float]
def calculate_rms_values(df: pd.DataFrame) -> Dict[str, float]
def analyze_availability_continuity(df: pd.DataFrame) -> Dict[str, float]
def compute_qualification_score(metrics: Dict[str, Any]) -> Dict[str, Any]
def format_metrics_with_significant_figures(metrics: Dict[str, Any]) -> Dict[str, str]
def validate_data_quality(df: pd.DataFrame) -> Dict[str, Any]
```

### **7. Conversion de Données**

#### **`convert_gnss_logs.py`**

##### **Fonctions de Conversion**
```python
def parse_android_gnss_log(file_path: str) -> pd.DataFrame
def parse_nmea_file(file_path: str) -> pd.DataFrame
def convert_to_standard_format(df: pd.DataFrame) -> pd.DataFrame
def export_converted_data(df: pd.DataFrame, output_path: str) -> bool
```

#### **`data_loader.py`**

##### **Classe `GNSSDataLoader`**
```python
class GNSSDataLoader:
    """Chargeur unifié de données GNSS."""
    
    def load_file(self, file_path: str) -> pd.DataFrame
    def detect_format(self, file_path: str) -> str
    def validate_data(self, df: pd.DataFrame) -> Dict[str, Any]
    def standardize_columns(self, df: pd.DataFrame) -> pd.DataFrame
```

### **8. Analyse A-GPS**

#### **`agps_analyzer.py`**

##### **Classe `AGPSAnalyzer`**
```python
class AGPSAnalyzer:
    """Analyseur A-GPS."""
    
    def __init__(self)
    def analyze_agps_usage(self, df: pd.DataFrame) -> Dict[str, Any]
    def detect_agps_assistance(self, df: pd.DataFrame) -> bool
    def calculate_ttff_improvement(self, df: pd.DataFrame) -> float
    def analyze_ephemeris_usage(self, df: pd.DataFrame) -> Dict[str, Any]
```

### **9. Visualisations**

#### **`qualification_plots.py`**

##### **Fonctions de Visualisation**
```python
def plot_precision_distribution(df: pd.DataFrame, output_path: Path) -> bool
def plot_signal_quality_timeline(df: pd.DataFrame, output_path: Path) -> bool
def plot_qualification_radar(metrics: Dict[str, Any], output_path: Path) -> bool
def plot_availability_chart(df: pd.DataFrame, output_path: Path) -> bool
def generate_all_qualification_plots(df: pd.DataFrame, metrics: Dict, output_dir: Path) -> Dict[str, bool]
```

#### **`map_generator.py`**

##### **Classe `InteractiveMapGenerator`**
```python
class InteractiveMapGenerator:
    """Générateur de cartes interactives."""
    
    def create_trajectory_map(self, df: pd.DataFrame, output_path: str) -> bool
    def add_classification_overlay(self, classification_results: Dict) -> None
    def add_quality_indicators(self, quality_metrics: Dict) -> None
    def export_map(self, format: str = "html") -> bool
```

## 🔄 **FLUX D'UTILISATION TYPIQUE**

### **1. Analyse Complète**
```python
# Script principal
python analyze_complete_with_agps.py

# Ou programmatiquement
from scripts.convert_gnss_logs import parse_android_gnss_log
from scripts.intelligent_classifier import HybridIntelligentClassifier
from scripts.smartphone_qualification_generator import SmartphoneQualificationGenerator

# Conversion
df = parse_android_gnss_log("data/raw/gnss_log.txt")

# Classification
classifier = HybridIntelligentClassifier()
result = classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)

# Qualification
generator = SmartphoneQualificationGenerator("outputs/")
generator.generate_qualification_report()
```

### **2. Classification Personnalisée**
```python
from scripts.intelligent_classifier import HybridIntelligentClassifier
import pandas as pd

# Chargement données
df = pd.read_csv("mon_fichier.csv")
df['datetime'] = pd.to_datetime(df['datetime'])

# Classification
classifier = HybridIntelligentClassifier()
lat_mean = df['latitude_deg'].mean()
lon_mean = df['longitude_deg'].mean()

result = classifier.classify_site_hybrid_v2(df, lat_mean, lon_mean)

print(f"Environnement: {result['type']}")
print(f"Confiance: {result['confidence']:.1%}")
print(f"Méthode: {result['method']}")
```

### **3. Qualification Smartphone**
```python
from scripts.smartphone_qualification_generator import SmartphoneQualificationGenerator

# Génération rapport
generator = SmartphoneQualificationGenerator("outputs/")
success = generator.generate_qualification_report()

if success:
    print("Rapports générés:")
    print("• outputs/complete_reports/smartphone_qualification.txt")
    print("• outputs/qualification/smartphone_metrics.json")
    print("• outputs/qualification/smartphone_qualification_metrics.csv")
```

## ⚙️ **CONFIGURATION**

### **Fichiers de Configuration**

#### **`config/environment_signatures.yaml`**
```yaml
environments:
  REF_OPEN:
    snr_min: 40.0
    hdop_max: 2.0
    satellites_min: 8
    
expert_rules:
  ref_open_obvious:
    snr_threshold: 42.0
    hdop_threshold: 1.5
    satellites_threshold: 9
```

#### **`config/smartphone_qualification_thresholds.yaml`**
```yaml
precision_thresholds:
  excellent: 1.0      # RMS < 1.0m
  good: 3.0           # RMS < 3.0m
  acceptable: 5.0     # RMS < 5.0m

score_weights:
  precision: 0.4      # 40%
  temporal: 0.2       # 20%
  signal: 0.2         # 20%
  availability: 0.2   # 20%
```

## 🚨 **GESTION D'ERREURS**

### **Exceptions Personnalisées**
```python
class GNSSDataError(Exception):
    """Erreur données GNSS invalides."""
    pass

class ClassificationError(Exception):
    """Erreur lors de la classification."""
    pass

class QualificationError(Exception):
    """Erreur génération rapport qualification."""
    pass
```

### **Codes de Retour**
- `0` - Succès
- `1` - Erreur données d'entrée
- `2` - Erreur traitement
- `3` - Erreur génération sortie

## 📊 **FORMATS DE DONNÉES**

### **DataFrame Standard**
```python
# Colonnes requises
columns = [
    'datetime',          # pd.Timestamp
    'latitude_deg',      # float
    'longitude_deg',     # float
    'altitude_m',        # float
    'accuracy_m',        # float (optionnel)
    'snr_avg',          # float (optionnel)
    'hdop',             # float (optionnel)
    'num_sats_used'     # int (optionnel)
]
```

### **Résultat Classification**
```python
{
    'type': str,                    # Type environnement
    'confidence': float,            # Confiance [0.0-1.0]
    'method': str,                  # Méthode utilisée
    'expert_result': dict,          # Résultat règles expertes
    'ml_result': dict,              # Résultat ML
    'geo_validation': dict,         # Validation géographique
    'alternatives': list            # Alternatives possibles
}
```

---

*API Reference mise à jour le 2025-10-15*  
*Copyright (c) 2025 Ondocéan GNSS Qualify Project*
