#!/usr/bin/env python3
"""
Tests unitaires pour le classificateur intelligent GNSS.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import unittest
import pandas as pd
import numpy as np
from pathlib import Path
import sys
import tempfile
import yaml

# Ajouter le chemin des scripts
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

from intelligent_classifier import IntelligentSiteClassifier, classify_site_complete
from gnss_feature_extractor import GNSSFeatureExtractor


class TestIntelligentClassifier(unittest.TestCase):
    """Tests pour le classificateur intelligent."""
    
    def setUp(self):
        """Initialisation des tests."""
        self.classifier = IntelligentSiteClassifier()
        
        # Données de test REF_OPEN (faibles multitrajets, bon SNR)
        self.ref_open_data = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01 10:00:00', periods=100, freq='1S'),
            'latitude_deg': np.random.normal(48.711042, 0.00001, 100),
            'longitude_deg': np.random.normal(2.219278, 0.00001, 100),
            'altitude_m': np.random.normal(150, 2, 100),
            'accuracy_m': np.random.normal(3, 1, 100),
            'hdop': np.random.normal(1.2, 0.3, 100),
            'vdop': np.random.normal(1.5, 0.4, 100),
            'num_sats_used': np.random.randint(8, 12, 100),
            'snr_avg': np.random.normal(40, 3, 100)
        })
        
        # Données de test URBAN_CANYON (multitrajets élevés, A-GPS)
        self.urban_canyon_data = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01 10:00:00', periods=100, freq='1S'),
            'latitude_deg': np.random.normal(48.85, 0.0001, 100),
            'longitude_deg': np.random.normal(2.35, 0.0001, 100),
            'altitude_m': np.random.normal(50, 10, 100),
            'accuracy_m': np.random.normal(12, 5, 100),
            'hdop': np.random.normal(3.5, 1, 100),
            'vdop': np.random.normal(4.0, 1.2, 100),
            'num_sats_used': np.random.randint(4, 8, 100),
            'snr_avg': np.random.normal(30, 8, 100)
        })
        
        # Ajouter variations pour simuler multitrajets
        position_jumps = np.random.choice([0, 1], size=100, p=[0.9, 0.1])
        self.urban_canyon_data.loc[position_jumps == 1, 'latitude_deg'] += np.random.normal(0, 0.0002, sum(position_jumps))
        self.urban_canyon_data.loc[position_jumps == 1, 'longitude_deg'] += np.random.normal(0, 0.0002, sum(position_jumps))
    
    def test_geographic_classification(self):
        """Test de la classification géographique."""
        # Test zone connue (Saclay)
        result = self.classifier.classify_geographic(48.711042, 2.219278)
        self.assertEqual(result['type'], 'REF_OPEN')
        self.assertGreater(result['confidence'], 0.8)
        
        # Test zone inconnue
        result = self.classifier.classify_geographic(45.0, 5.0)
        self.assertEqual(result['type'], 'UNKNOWN')
        self.assertEqual(result['confidence'], 0.0)
    
    def test_gnss_signatures_classification(self):
        """Test de la classification par signatures GNSS."""
        # Test données REF_OPEN
        result = self.classifier.classify_from_gnss_signatures(self.ref_open_data)
        self.assertIn(result['type'], ['REF_OPEN', 'PLATEAU_DRY'])  # Environnements similaires
        self.assertGreater(result['confidence'], 0.3)
        
        # Test données URBAN_CANYON
        result = self.classifier.classify_from_gnss_signatures(self.urban_canyon_data)
        self.assertIn(result['type'], ['URBAN_CANYON', 'URBAN_MED'])
        self.assertGreater(result['confidence'], 0.3)
    
    def test_hybrid_classification(self):
        """Test de la classification hybride."""
        # Test avec correspondance géographique
        result = self.classifier.classify_site_hybrid(
            self.ref_open_data, 48.711042, 2.219278
        )
        self.assertEqual(result['type'], 'REF_OPEN')
        self.assertGreater(result['confidence'], 0.6)
        self.assertEqual(result['method'], 'geographic_validated')
        
        # Test sans correspondance géographique
        result = self.classifier.classify_site_hybrid(
            self.urban_canyon_data, 45.0, 5.0
        )
        self.assertNotEqual(result['type'], 'UNKNOWN')
        self.assertEqual(result['method'], 'gnss_signatures')
    
    def test_haversine_distance(self):
        """Test du calcul de distance haversine."""
        # Distance entre deux points connus
        distance = self.classifier._haversine_distance(
            48.711042, 2.219278,  # ENSTA
            48.724567, 2.267890   # Massy-Palaiseau
        )
        self.assertGreater(distance, 0)
        self.assertLess(distance, 10)  # Moins de 10 km
    
    def test_insufficient_data(self):
        """Test avec données insuffisantes."""
        small_data = self.ref_open_data.head(5)
        result = self.classifier.classify_from_gnss_signatures(small_data)
        self.assertEqual(result['type'], 'INSUFFICIENT_DATA')
        self.assertEqual(result['confidence'], 0.0)
    
    def test_classify_site_complete(self):
        """Test de l'interface principale."""
        result = classify_site_complete(
            self.ref_open_data, 48.711042, 2.219278
        )
        
        self.assertIn('type', result)
        self.assertIn('confidence', result)
        self.assertIn('coordinates', result)
        self.assertIn('data_quality', result)
        
        # Vérifier métadonnées
        self.assertEqual(result['coordinates']['lat'], 48.711042)
        self.assertEqual(result['coordinates']['lon'], 2.219278)
        self.assertEqual(result['data_quality']['num_points'], 100)


class TestGNSSFeatureExtractor(unittest.TestCase):
    """Tests pour l'extracteur de caractéristiques GNSS."""
    
    def setUp(self):
        """Initialisation des tests."""
        self.extractor = GNSSFeatureExtractor()
        
        # Données de test avec caractéristiques connues
        self.test_data = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01 10:00:00', periods=50, freq='1S'),
            'latitude_deg': np.random.normal(48.711042, 0.00001, 50),
            'longitude_deg': np.random.normal(2.219278, 0.00001, 50),
            'accuracy_m': np.random.normal(5, 2, 50),
            'hdop': np.random.normal(1.5, 0.5, 50),
            'vdop': np.random.normal(2.0, 0.6, 50),
            'num_sats_used': np.random.randint(6, 12, 50),
            'snr_avg': np.random.normal(35, 5, 50)
        })
    
    def test_extract_all_features(self):
        """Test d'extraction complète des caractéristiques."""
        features = self.extractor.extract_all_features(self.test_data)
        
        # Vérifier présence des catégories principales
        self.assertIn('multipath', features)
        self.assertIn('snr', features)
        self.assertIn('accuracy', features)
        self.assertIn('agps', features)
        self.assertIn('temporal', features)
    
    def test_multipath_features(self):
        """Test d'extraction des caractéristiques multipath."""
        features = self.extractor.extract_multipath_features(self.test_data)
        
        self.assertIn('severity_score', features)
        self.assertIn('position_jumps_percent', features)
        self.assertIn('oscillations_detected', features)
        self.assertIsInstance(features['severity_score'], float)
        self.assertGreaterEqual(features['position_jumps_percent'], 0)
    
    def test_snr_features(self):
        """Test d'extraction des caractéristiques SNR."""
        features = self.extractor.extract_snr_features(self.test_data)
        
        self.assertIn('avg_snr', features)
        self.assertIn('snr_variability_index', features)
        self.assertIn('snr_stability_score', features)
        self.assertGreater(features['avg_snr'], 0)
    
    def test_accuracy_features(self):
        """Test d'extraction des caractéristiques de précision."""
        features = self.extractor.extract_accuracy_features(self.test_data)
        
        self.assertIn('mean_error_m', features)
        self.assertIn('std_error_m', features)
        self.assertIn('high_accuracy_percentage', features)
        self.assertGreater(features['mean_error_m'], 0)
    
    def test_temporal_features(self):
        """Test d'extraction des caractéristiques temporelles."""
        features = self.extractor.extract_temporal_features(self.test_data)
        
        self.assertIn('duration_minutes', features)
        self.assertIn('sampling_frequency', features)
        self.assertGreater(features['duration_minutes'], 0)
        self.assertGreater(features['sampling_frequency'], 0)
    
    def test_insufficient_data(self):
        """Test avec données insuffisantes."""
        small_data = self.test_data.head(3)
        features = self.extractor.extract_all_features(small_data)
        
        self.assertIn('error', features)
        self.assertEqual(features['error'], 'insufficient_data')
    
    def test_feature_vector_extraction(self):
        """Test d'extraction du vecteur de caractéristiques."""
        from gnss_feature_extractor import extract_feature_vector
        
        vector = extract_feature_vector(self.test_data)
        
        self.assertIsInstance(vector, list)
        self.assertGreater(len(vector), 10)  # Au moins 10 caractéristiques
        self.assertTrue(all(isinstance(x, (int, float)) for x in vector))


class TestConfigurationFiles(unittest.TestCase):
    """Tests pour les fichiers de configuration."""
    
    def test_geographic_zones_config(self):
        """Test de la configuration des zones géographiques."""
        config_path = Path(__file__).parent.parent / "config" / "geographic_zones.yaml"
        
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            self.assertIn('geographic_zones', config)
            self.assertIn('saclay_region', config['geographic_zones'])
            
            # Vérifier structure zone Saclay
            saclay = config['geographic_zones']['saclay_region']
            self.assertIn('bounds', saclay)
            self.assertIn('zones', saclay)
            
            # Vérifier au moins une zone définie
            self.assertGreater(len(saclay['zones']), 0)
    
    def test_environment_signatures_config(self):
        """Test de la configuration des signatures d'environnements."""
        config_path = Path(__file__).parent.parent / "config" / "environment_signatures.yaml"
        
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            self.assertIn('environment_signatures', config)
            
            # Vérifier présence des environnements principaux
            signatures = config['environment_signatures']
            expected_envs = ['REF_OPEN', 'PORT_METAL', 'URBAN_CANYON', 'URBAN_MED', 'CANOPY', 'PLATEAU_DRY']
            
            for env in expected_envs:
                self.assertIn(env, signatures)
                self.assertIn('expected_characteristics', signatures[env])
                self.assertIn('confidence_weights', signatures[env])


class TestIntegration(unittest.TestCase):
    """Tests d'intégration du système complet."""
    
    def test_end_to_end_classification(self):
        """Test de bout en bout du système de classification."""
        # Créer données de test
        test_data = pd.DataFrame({
            'datetime': pd.date_range('2025-01-01 10:00:00', periods=30, freq='1S'),
            'latitude_deg': np.random.normal(48.711042, 0.00001, 30),
            'longitude_deg': np.random.normal(2.219278, 0.00001, 30),
            'accuracy_m': np.random.normal(4, 1, 30),
            'hdop': np.random.normal(1.2, 0.3, 30),
            'num_sats_used': np.random.randint(8, 12, 30),
            'snr_avg': np.random.normal(38, 3, 30)
        })
        
        # Classification complète
        result = classify_site_complete(test_data, 48.711042, 2.219278)
        
        # Vérifications
        self.assertIsInstance(result, dict)
        self.assertIn('type', result)
        self.assertIn('confidence', result)
        self.assertNotEqual(result['type'], 'CLASSIFICATION_ERROR')
        
        # Validation si disponible
        try:
            from classification_validator import validate_site_classification_complete
            
            validation = validate_site_classification_complete(test_data, result['type'])
            self.assertIsInstance(validation, dict)
            self.assertIn('confidence', validation)
            
        except ImportError:
            pass  # Module de validation non disponible


if __name__ == '__main__':
    # Créer dossier tests s'il n'existe pas
    test_dir = Path(__file__).parent
    test_dir.mkdir(exist_ok=True)
    
    # Exécuter les tests
    unittest.main(verbosity=2)
