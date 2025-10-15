#!/usr/bin/env python3
"""
Classification intelligente des sites GNSS basée sur géolocalisation et signatures GNSS.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
import yaml
from pathlib import Path
from typing import Dict, Any, Tuple, List, Optional
import warnings

from scripts.gnss_feature_extractor import GNSSFeatureExtractor
from scripts.multipath_analyzer import detect_rapid_variations, analyze_periodic_oscillations, compute_snr_statistics
from scripts.agps_analyzer import analyze_agps_complete


class IntelligentSiteClassifier:
    """
    Classificateur intelligent pour déterminer le type d'environnement GNSS.
    Combine classification géographique et analyse des signatures GNSS.
    """
    
    def __init__(self, geographic_zones_config: str = None):
        """
        Initialise le classificateur.
        
        Args:
            geographic_zones_config: Chemin vers fichier de configuration des zones
        """
        self.feature_extractor = GNSSFeatureExtractor()
        self.geographic_zones = self._load_geographic_config(geographic_zones_config)
        
        # Types d'environnements supportés
        self.environment_types = [
            'REF_OPEN', 'PORT_METAL', 'URBAN_MED', 
            'URBAN_CANYON', 'CANOPY', 'PLATEAU_DRY'
        ]
    
    def _load_geographic_config(self, config_path: str) -> Dict:
        """Charge la configuration des zones géographiques."""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        # Configuration par défaut (région Saclay)
        return {
            'geographic_zones': {
                'saclay_region': {
                    'bounds': {
                        'lat_min': 48.70, 'lat_max': 48.73,
                        'lon_min': 2.20, 'lon_max': 2.28
                    },
                    'zones': [
                        {
                            'name': 'REF_OPEN',
                            'lat': 48.711042, 'lon': 2.219278,
                            'radius_km': 0.1
                        },
                        {
                            'name': 'PORT_METAL',
                            'lat_min': 48.72, 'lat_max': 48.73,
                            'lon_min': 2.26, 'lon_max': 2.28
                        },
                        {
                            'name': 'URBAN_MED',
                            'lat_min': 48.70, 'lat_max': 48.72,
                            'lon_min': 2.20, 'lon_max': 2.25
                        }
                    ]
                }
            },
            'default_classification': {
                'fallback_method': 'gnss_signatures'
            }
        }
    
    def classify_site_hybrid(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
        """
        Classification hybride combinant géolocalisation et signatures GNSS.
        
        Args:
            df: DataFrame avec données GNSS
            lat: Latitude moyenne
            lon: Longitude moyenne
            
        Returns:
            Dictionnaire avec résultat de classification
        """
        # 1. Tentative classification géographique
        geo_result = self.classify_geographic(lat, lon)
        
        # 2. Classification par signatures GNSS
        gnss_result = self.classify_from_gnss_signatures(df)
        
        # 3. Validation croisée si classification géographique disponible
        if geo_result['type'] != 'UNKNOWN':
            consistency = self._validate_classification_consistency(
                geo_result['type'], gnss_result, df
            )
            
            if consistency['confidence'] > 0.7:
                return {
                    'type': geo_result['type'],
                    'confidence': consistency['confidence'],
                    'method': 'geographic_validated',
                    'alternatives': [gnss_result],
                    'validation': consistency
                }
            else:
                # Incohérence détectée
                return {
                    'type': f"{geo_result['type']}_UNCERTAIN",
                    'confidence': consistency['confidence'],
                    'method': 'geographic_uncertain',
                    'alternatives': [gnss_result],
                    'validation': consistency,
                    'warning': 'Geographic and GNSS signatures inconsistent'
                }
        
        # 4. Classification pure GNSS si pas de géo
        return {
            'type': gnss_result['type'],
            'confidence': gnss_result['confidence'],
            'method': 'gnss_signatures',
            'alternatives': gnss_result.get('alternatives', []),
            'validation': {'method': 'gnss_only'}
        }
    
    def classify_geographic(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Classification basée sur les coordonnées géographiques.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Résultat de classification géographique
        """
        for region_name, region_config in self.geographic_zones.get('geographic_zones', {}).items():
            bounds = region_config.get('bounds', {})
            
            # Vérifier si dans les limites de la région
            if (bounds.get('lat_min', -90) <= lat <= bounds.get('lat_max', 90) and
                bounds.get('lon_min', -180) <= lon <= bounds.get('lon_max', 180)):
                
                # Chercher zone spécifique
                for zone in region_config.get('zones', []):
                    if self._point_in_zone(lat, lon, zone):
                        return {
                            'type': zone['name'],
                            'confidence': 0.9,
                            'region': region_name,
                            'zone_config': zone
                        }
                
                # Zone par défaut de la région
                default_type = region_config.get('default_type', 'UNKNOWN')
                if default_type != 'UNKNOWN':
                    return {
                        'type': default_type,
                        'confidence': 0.6,
                        'region': region_name,
                        'zone_config': None
                    }
        
        return {
            'type': 'UNKNOWN',
            'confidence': 0.0,
            'region': None,
            'zone_config': None
        }
    
    def _point_in_zone(self, lat: float, lon: float, zone: Dict) -> bool:
        """Vérifie si un point est dans une zone définie."""
        if 'radius_km' in zone:
            # Zone circulaire
            zone_lat, zone_lon = zone['lat'], zone['lon']
            distance_km = self._haversine_distance(lat, lon, zone_lat, zone_lon)
            return distance_km <= zone['radius_km']
        
        elif all(k in zone for k in ['lat_min', 'lat_max', 'lon_min', 'lon_max']):
            # Zone rectangulaire
            return (zone['lat_min'] <= lat <= zone['lat_max'] and
                    zone['lon_min'] <= lon <= zone['lon_max'])
        
        return False
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Calcule la distance haversine entre deux points en km."""
        R = 6371  # Rayon de la Terre en km
        
        lat1_rad, lon1_rad = np.radians(lat1), np.radians(lon1)
        lat2_rad, lon2_rad = np.radians(lat2), np.radians(lon2)
        
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        a = (np.sin(dlat/2)**2 + 
             np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon/2)**2)
        c = 2 * np.arcsin(np.sqrt(a))
        
        return R * c
    
    def classify_from_gnss_signatures(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Classification basée sur les signatures GNSS observées.
        
        Args:
            df: DataFrame avec données GNSS
            
        Returns:
            Résultat de classification par signatures GNSS
        """
        if len(df) < 10:
            return {
                'type': 'INSUFFICIENT_DATA',
                'confidence': 0.0,
                'reason': 'Not enough data points for classification'
            }
        
        # Extraire caractéristiques
        features = self.feature_extractor.extract_all_features(df)
        
        # Calculer scores pour chaque environnement
        scores = self._compute_environment_scores(features)
        
        # Sélectionner meilleur score
        best_env = max(scores, key=scores.get)
        best_score = scores[best_env]
        
        # Alternatives (autres scores élevés)
        sorted_scores = sorted(scores.items(), key=lambda x: x[1], reverse=True)
        alternatives = [
            {'type': env, 'score': score} 
            for env, score in sorted_scores[1:3] 
            if score > 0.3
        ]
        
        return {
            'type': best_env,
            'confidence': best_score,
            'scores': scores,
            'alternatives': alternatives,
            'features_used': features
        }
    
    def _compute_environment_scores(self, features: Dict) -> Dict[str, float]:
        """Calcule les scores pour chaque type d'environnement."""
        scores = {env: 0.0 for env in self.environment_types}
        
        multipath_features = features.get('multipath', {})
        snr_features = features.get('snr', {})
        accuracy_features = features.get('accuracy', {})
        agps_features = features.get('agps', {})
        
        # REF_OPEN : Faibles multitrajets, SNR stable
        if multipath_features.get('severity_score', 1) <= 0.3:
            scores['REF_OPEN'] += 0.4
        if snr_features.get('snr_variability_index', 1) <= 0.2:
            scores['REF_OPEN'] += 0.3
        if accuracy_features.get('mean_error_m', 999) <= 5:
            scores['REF_OPEN'] += 0.3
        
        # PLATEAU_DRY : Similaire à REF_OPEN mais altitude
        if multipath_features.get('severity_score', 1) <= 0.3:
            scores['PLATEAU_DRY'] += 0.3
        if accuracy_features.get('mean_error_m', 999) <= 6:
            scores['PLATEAU_DRY'] += 0.2
        
        # PORT_METAL : Oscillations périodiques, multitrajets élevés
        if multipath_features.get('oscillations_detected', False):
            scores['PORT_METAL'] += 0.4
            # Vérifier signature réflexions eau
            water_periods = multipath_features.get('water_reflection_signature', False)
            if water_periods:
                scores['PORT_METAL'] += 0.3
        if multipath_features.get('severity_score', 0) >= 0.6:
            scores['PORT_METAL'] += 0.3
        
        # URBAN_CANYON : Multitrajets sévères, sauts de position
        if multipath_features.get('severity_score', 0) >= 0.8:
            scores['URBAN_CANYON'] += 0.4
        if multipath_features.get('position_jumps_percent', 0) >= 5:
            scores['URBAN_CANYON'] += 0.3
        if agps_features.get('agps_detected', False):
            scores['URBAN_CANYON'] += 0.2
        if accuracy_features.get('mean_error_m', 0) >= 8:
            scores['URBAN_CANYON'] += 0.1
        
        # URBAN_MED : Multitrajets modérés, A-GPS présent
        if 0.3 <= multipath_features.get('severity_score', 0) <= 0.7:
            scores['URBAN_MED'] += 0.3
        if agps_features.get('agps_detected', False):
            scores['URBAN_MED'] += 0.3
        if 4 <= accuracy_features.get('mean_error_m', 0) <= 10:
            scores['URBAN_MED'] += 0.2
        
        # CANOPY : SNR faible, atténuation
        if snr_features.get('low_snr_percentage', 0) >= 30:
            scores['CANOPY'] += 0.4
        if snr_features.get('attenuation_signature', False):
            scores['CANOPY'] += 0.3
        if multipath_features.get('severity_score', 0) >= 0.4:
            scores['CANOPY'] += 0.2
        
        # Normaliser scores
        for env in scores:
            scores[env] = min(scores[env], 1.0)
        
        return scores
    
    def _validate_classification_consistency(self, geo_type: str, gnss_result: Dict, df: pd.DataFrame) -> Dict:
        """Valide la cohérence entre classification géographique et GNSS."""
        gnss_type = gnss_result['type']
        gnss_confidence = gnss_result['confidence']
        
        # Si types identiques
        if geo_type == gnss_type:
            return {
                'confidence': min(0.9, (0.9 + gnss_confidence) / 2),
                'consistent': True,
                'method': 'perfect_match'
            }
        
        # Vérifier compatibilité des types
        compatible_groups = [
            ['REF_OPEN', 'PLATEAU_DRY'],  # Environnements ouverts
            ['URBAN_MED', 'URBAN_CANYON'],  # Environnements urbains
        ]
        
        for group in compatible_groups:
            if geo_type in group and gnss_type in group:
                return {
                    'confidence': min(0.8, (0.7 + gnss_confidence) / 2),
                    'consistent': True,
                    'method': 'compatible_group'
                }
        
        # Types incompatibles
        return {
            'confidence': max(0.2, gnss_confidence * 0.5),
            'consistent': False,
            'method': 'inconsistent',
            'geo_type': geo_type,
            'gnss_type': gnss_type
        }


def classify_site_complete(df: pd.DataFrame, lat: float, lon: float, 
                          config_path: str = None) -> Dict[str, Any]:
    """
    Interface principale pour classification complète d'un site.
    
    Args:
        df: DataFrame avec données GNSS
        lat: Latitude moyenne
        lon: Longitude moyenne
        config_path: Chemin vers configuration (optionnel)
        
    Returns:
        Résultat complet de classification
    """
    classifier = IntelligentSiteClassifier(config_path)
    
    try:
        result = classifier.classify_site_hybrid(df, lat, lon)
        
        # Ajouter métadonnées
        result.update({
            'coordinates': {'lat': lat, 'lon': lon},
            'data_quality': {
                'num_points': len(df),
                'duration_minutes': _compute_duration_minutes(df),
                'completeness': _assess_data_completeness(df)
            },
            'timestamp': pd.Timestamp.now().isoformat()
        })
        
        return result
        
    except Exception as e:
        warnings.warn(f"Classification failed: {str(e)}")
        return {
            'type': 'CLASSIFICATION_ERROR',
            'confidence': 0.0,
            'error': str(e),
            'coordinates': {'lat': lat, 'lon': lon}
        }


def _compute_duration_minutes(df: pd.DataFrame) -> float:
    """Calcule la durée de mesure en minutes."""
    if 'datetime' in df.columns and len(df) > 1:
        duration = df['datetime'].max() - df['datetime'].min()
        return duration.total_seconds() / 60.0
    return 0.0


def _assess_data_completeness(df: pd.DataFrame) -> float:
    """Évalue la complétude des données (0-1)."""
    required_cols = ['latitude_deg', 'longitude_deg', 'accuracy_m']
    optional_cols = ['hdop', 'vdop', 'num_sats_used', 'snr_avg']
    
    completeness = 0.0
    
    # Colonnes requises (70% du score)
    for col in required_cols:
        if col in df.columns and not df[col].isna().all():
            completeness += 0.7 / len(required_cols)
    
    # Colonnes optionnelles (30% du score)
    for col in optional_cols:
        if col in df.columns and not df[col].isna().all():
            completeness += 0.3 / len(optional_cols)
    
    return min(completeness, 1.0)


class HybridIntelligentClassifier:
    """
    Classificateur hybride combinant règles expertes, ML et validation géographique.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialise le classificateur hybride.
        
        Args:
            config_path: Chemin vers la configuration
        """
        # Import des composants
        from scripts.expert_rules_classifier import ExpertRulesClassifier
        from scripts.advanced_feature_extractor import AdvancedGNSSFeatureExtractor
        from scripts.ml_classifier import GNSSMLClassifier
        from scripts.geographic_context_analyzer import GeographicContextAnalyzer
        from scripts.geo_gnss_validator import GeoGNSSValidator
        
        # Initialisation des composants
        self.expert_classifier = ExpertRulesClassifier(config_path)
        self.feature_extractor = AdvancedGNSSFeatureExtractor()
        self.ml_classifier = GNSSMLClassifier("ensemble")
        self.geo_analyzer = GeographicContextAnalyzer(offline_mode=True)
        self.geo_validator = GeoGNSSValidator()
        
        # Configuration
        self.expert_threshold = 0.8
        self.ml_threshold = 0.7
        self.geo_weight = 0.3
    
    def classify_site_hybrid_v2(self, df: pd.DataFrame, lat: float, lon: float) -> Dict[str, Any]:
        """
        Classification hybride complète.
        
        Args:
            df: DataFrame avec données GNSS
            lat: Latitude moyenne
            lon: Longitude moyenne
            
        Returns:
            Résultat de classification hybride
        """
        # Phase 1: Règles expertes
        expert_result = self.expert_classifier.classify_obvious_cases(df, lat, lon)
        
        if expert_result['confidence'] > self.expert_threshold:
            # Cas évident - validation géographique légère
            geo_context = self.geo_analyzer.get_context(lat, lon)
            geo_validation = self.geo_validator.validate_classification_consistency(
                expert_result, geo_context
            )
            
            return {
                'type': expert_result['type'],
                'confidence': geo_validation['adjusted_confidence'],
                'method': 'expert_rules_validated',
                'expert_result': expert_result,
                'geo_validation': geo_validation,
                'alternatives': self.geo_validator.suggest_alternatives(expert_result, geo_context)
            }
        
        # Phase 2: ML pour cas ambigus
        features = self.feature_extractor.extract_all_features(df)
        ml_result = self.ml_classifier.predict_with_confidence(features)
        
        # Phase 3: Validation géographique
        geo_context = self.geo_analyzer.get_context(lat, lon)
        geo_validation = self.geo_validator.validate_classification_consistency(
            ml_result, geo_context
        )
        
        # Phase 4: Décision finale
        return self.make_final_decision(expert_result, ml_result, geo_validation, geo_context)
    
    def make_final_decision(self, expert_result: Dict[str, Any], ml_result: Dict[str, Any],
                           geo_validation: Dict[str, Any], geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prend la décision finale en fusionnant tous les résultats.
        
        Args:
            expert_result: Résultat règles expertes
            ml_result: Résultat ML
            geo_validation: Validation géographique
            geo_context: Contexte géographique
            
        Returns:
            Décision finale
        """
        # Si ML fiable et géo cohérente
        if (ml_result['confidence'] > self.ml_threshold and 
            geo_validation['geo_consistent']):
            
            return {
                'type': ml_result['type'],
                'confidence': geo_validation['adjusted_confidence'],
                'method': 'ml_geo_validated',
                'expert_result': expert_result,
                'ml_result': ml_result,
                'geo_validation': geo_validation,
                'alternatives': self.geo_validator.suggest_alternatives(ml_result, geo_context)
            }
        
        # Fusion pondérée expert + ML + géo
        else:
            return self._weighted_fusion(expert_result, ml_result, geo_validation, geo_context)
    
    def _weighted_fusion(self, expert_result: Dict[str, Any], ml_result: Dict[str, Any],
                        geo_validation: Dict[str, Any], geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Fusion pondérée des résultats."""
        
        # Scores par type d'environnement
        env_scores = {}
        
        # Contribution expert
        if expert_result['type'] != 'AMBIGUOUS':
            expert_weight = 0.4
            env_scores[expert_result['type']] = expert_result['confidence'] * expert_weight
        
        # Contribution ML
        ml_weight = 0.4
        if ml_result['type'] in env_scores:
            env_scores[ml_result['type']] += ml_result['confidence'] * ml_weight
        else:
            env_scores[ml_result['type']] = ml_result['confidence'] * ml_weight
        
        # Contribution géographique (alternatives)
        geo_weight = 0.2
        alternatives = self.geo_validator.suggest_alternatives(ml_result, geo_context)
        for alt in alternatives:
            if alt['type'] in env_scores:
                env_scores[alt['type']] += alt['confidence'] * geo_weight
            else:
                env_scores[alt['type']] = alt['confidence'] * geo_weight
        
        # Meilleur score
        if env_scores:
            best_type = max(env_scores, key=env_scores.get)
            best_confidence = env_scores[best_type]
        else:
            best_type = ml_result['type']
            best_confidence = ml_result['confidence'] * 0.5
        
        # Ajustement géographique final
        final_classification = {'type': best_type, 'confidence': best_confidence}
        final_geo_validation = self.geo_validator.validate_classification_consistency(
            final_classification, geo_context
        )
        
        return {
            'type': best_type,
            'confidence': final_geo_validation['adjusted_confidence'],
            'method': 'hybrid_weighted_fusion',
            'expert_result': expert_result,
            'ml_result': ml_result,
            'geo_validation': final_geo_validation,
            'fusion_scores': env_scores,
            'alternatives': alternatives
        }
