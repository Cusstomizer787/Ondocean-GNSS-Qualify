#!/usr/bin/env python3
"""
Validateur de classification pour vérifier la cohérence des classifications GNSS.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
import yaml
from pathlib import Path
from typing import Dict, Any, List, Tuple
import warnings

from scripts.gnss_feature_extractor import GNSSFeatureExtractor
from scripts.multipath_analyzer import detect_rapid_variations, analyze_periodic_oscillations, compute_snr_statistics


class ClassificationValidator:
    """
    Validateur pour vérifier la cohérence des classifications d'environnements GNSS.
    """
    
    def __init__(self, expected_characteristics_config: str = None):
        """
        Initialise le validateur.
        
        Args:
            expected_characteristics_config: Chemin vers fichier de signatures attendues
        """
        self.feature_extractor = GNSSFeatureExtractor()
        self.expected_characteristics = self._load_expected_characteristics(expected_characteristics_config)
    
    def _load_expected_characteristics(self, config_path: str) -> Dict:
        """Charge les caractéristiques attendues par environnement."""
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return yaml.safe_load(f)
        
        # Configuration par défaut
        return {
            'environment_signatures': {
                'REF_OPEN': {
                    'multipath': {
                        'severity_max': 0.3,
                        'position_jumps_max_percent': 2,
                        'oscillations_expected': False
                    },
                    'snr': {
                        'min_avg_snr': 35,
                        'max_variability_index': 0.2,
                        'max_low_snr_percentage': 10
                    },
                    'accuracy': {
                        'max_mean_error_m': 5,
                        'max_std_error_m': 3,
                        'min_high_accuracy_percentage': 70
                    },
                    'confidence_weights': {
                        'multipath': 0.4,
                        'snr': 0.3,
                        'accuracy': 0.3
                    }
                },
                'PORT_METAL': {
                    'multipath': {
                        'severity_min': 0.5,
                        'oscillations_expected': True,
                        'water_reflection_expected': True,
                        'metallic_reflection_expected': True
                    },
                    'snr': {
                        'min_variability_index': 0.3
                    },
                    'accuracy': {
                        'max_mean_error_m': 12
                    },
                    'confidence_weights': {
                        'multipath': 0.5,
                        'oscillations': 0.3,
                        'snr': 0.2
                    }
                },
                'URBAN_CANYON': {
                    'multipath': {
                        'severity_min': 0.7,
                        'min_position_jumps_percent': 5
                    },
                    'accuracy': {
                        'min_mean_error_m': 8,
                        'max_high_accuracy_percentage': 30
                    },
                    'agps': {
                        'expected': True
                    },
                    'confidence_weights': {
                        'multipath': 0.6,
                        'accuracy': 0.3,
                        'agps': 0.1
                    }
                },
                'URBAN_MED': {
                    'multipath': {
                        'severity_min': 0.3,
                        'severity_max': 0.7
                    },
                    'accuracy': {
                        'min_mean_error_m': 4,
                        'max_mean_error_m': 10
                    },
                    'agps': {
                        'expected': True
                    },
                    'confidence_weights': {
                        'multipath': 0.4,
                        'accuracy': 0.3,
                        'agps': 0.3
                    }
                },
                'CANOPY': {
                    'snr': {
                        'min_low_snr_percentage': 30,
                        'attenuation_expected': True
                    },
                    'multipath': {
                        'severity_min': 0.4
                    },
                    'accuracy': {
                        'max_mean_error_m': 8
                    },
                    'confidence_weights': {
                        'snr': 0.5,
                        'multipath': 0.3,
                        'accuracy': 0.2
                    }
                },
                'PLATEAU_DRY': {
                    'multipath': {
                        'severity_max': 0.4
                    },
                    'accuracy': {
                        'max_mean_error_m': 6
                    },
                    'snr': {
                        'min_avg_snr': 30
                    },
                    'confidence_weights': {
                        'multipath': 0.3,
                        'accuracy': 0.4,
                        'snr': 0.3
                    }
                }
            }
        }
    
    def validate_classification(self, df: pd.DataFrame, assigned_type: str) -> Dict[str, Any]:
        """
        Valide la cohérence entre type assigné et observations GNSS.
        
        Args:
            df: DataFrame avec données GNSS
            assigned_type: Type d'environnement assigné
            
        Returns:
            Résultat de validation avec score de confiance
        """
        if assigned_type not in self.expected_characteristics.get('environment_signatures', {}):
            return {
                'confidence': 0.0,
                'valid': False,
                'reason': f'Unknown environment type: {assigned_type}',
                'inconsistencies': [],
                'recommendations': []
            }
        
        # Extraire caractéristiques observées
        observed_features = self.feature_extractor.extract_all_features(df)
        
        # Récupérer signature attendue
        expected_signature = self.expected_characteristics['environment_signatures'][assigned_type]
        
        # Calculer score de confiance
        confidence_score = self.compute_confidence_score(observed_features, expected_signature)
        
        # Identifier incohérences
        inconsistencies = self.find_inconsistencies(observed_features, expected_signature)
        
        # Générer recommandations
        recommendations = self.generate_reclassification_suggestions(observed_features, assigned_type)
        
        return {
            'confidence': confidence_score,
            'valid': confidence_score >= 0.6,
            'assigned_type': assigned_type,
            'observed_features': observed_features,
            'expected_signature': expected_signature,
            'inconsistencies': inconsistencies,
            'recommendations': recommendations,
            'validation_details': self._get_validation_details(observed_features, expected_signature)
        }
    
    def compute_confidence_score(self, observed_features: Dict, expected_signature: Dict) -> float:
        """
        Calcule un score de confiance basé sur la correspondance des caractéristiques.
        
        Args:
            observed_features: Caractéristiques observées
            expected_signature: Signature attendue
            
        Returns:
            Score de confiance (0-1)
        """
        weights = expected_signature.get('confidence_weights', {})
        total_score = 0.0
        total_weight = 0.0
        
        # Validation multipath
        if 'multipath' in weights and 'multipath' in observed_features:
            multipath_score = self._validate_multipath_features(
                observed_features['multipath'],
                expected_signature.get('multipath', {})
            )
            total_score += multipath_score * weights['multipath']
            total_weight += weights['multipath']
        
        # Validation SNR
        if 'snr' in weights and 'snr' in observed_features:
            snr_score = self._validate_snr_features(
                observed_features['snr'],
                expected_signature.get('snr', {})
            )
            total_score += snr_score * weights['snr']
            total_weight += weights['snr']
        
        # Validation précision
        if 'accuracy' in weights and 'accuracy' in observed_features:
            accuracy_score = self._validate_accuracy_features(
                observed_features['accuracy'],
                expected_signature.get('accuracy', {})
            )
            total_score += accuracy_score * weights['accuracy']
            total_weight += weights['accuracy']
        
        # Validation A-GPS
        if 'agps' in weights and 'agps' in observed_features:
            agps_score = self._validate_agps_features(
                observed_features['agps'],
                expected_signature.get('agps', {})
            )
            total_score += agps_score * weights['agps']
            total_weight += weights['agps']
        
        # Validation oscillations (spécifique PORT_METAL)
        if 'oscillations' in weights and 'multipath' in observed_features:
            osc_score = self._validate_oscillation_features(
                observed_features['multipath'],
                expected_signature.get('multipath', {})
            )
            total_score += osc_score * weights['oscillations']
            total_weight += weights['oscillations']
        
        return total_score / total_weight if total_weight > 0 else 0.0
    
    def _validate_multipath_features(self, observed: Dict, expected: Dict) -> float:
        """Valide les caractéristiques multipath."""
        score = 0.0
        checks = 0
        
        # Sévérité
        severity = observed.get('severity_score', 0)
        if 'severity_min' in expected:
            score += 1.0 if severity >= expected['severity_min'] else 0.0
            checks += 1
        if 'severity_max' in expected:
            score += 1.0 if severity <= expected['severity_max'] else 0.0
            checks += 1
        
        # Sauts de position
        jumps_percent = observed.get('position_jumps_percent', 0)
        if 'min_position_jumps_percent' in expected:
            score += 1.0 if jumps_percent >= expected['min_position_jumps_percent'] else 0.0
            checks += 1
        if 'position_jumps_max_percent' in expected:
            score += 1.0 if jumps_percent <= expected['position_jumps_max_percent'] else 0.0
            checks += 1
        
        # Oscillations
        oscillations_detected = observed.get('oscillations_detected', False)
        if 'oscillations_expected' in expected:
            expected_osc = expected['oscillations_expected']
            score += 1.0 if oscillations_detected == expected_osc else 0.0
            checks += 1
        
        # Réflexions eau
        water_reflection = observed.get('water_reflection_signature', False)
        if 'water_reflection_expected' in expected:
            expected_water = expected['water_reflection_expected']
            score += 1.0 if water_reflection == expected_water else 0.0
            checks += 1
        
        return score / checks if checks > 0 else 1.0
    
    def _validate_snr_features(self, observed: Dict, expected: Dict) -> float:
        """Valide les caractéristiques SNR."""
        score = 0.0
        checks = 0
        
        # SNR moyen
        avg_snr = observed.get('avg_snr', 0)
        if 'min_avg_snr' in expected:
            score += 1.0 if avg_snr >= expected['min_avg_snr'] else 0.0
            checks += 1
        
        # Variabilité SNR
        variability = observed.get('snr_variability_index', 0)
        if 'max_variability_index' in expected:
            score += 1.0 if variability <= expected['max_variability_index'] else 0.0
            checks += 1
        if 'min_variability_index' in expected:
            score += 1.0 if variability >= expected['min_variability_index'] else 0.0
            checks += 1
        
        # Pourcentage SNR faible
        low_snr_percent = observed.get('low_snr_percentage', 0)
        if 'max_low_snr_percentage' in expected:
            score += 1.0 if low_snr_percent <= expected['max_low_snr_percentage'] else 0.0
            checks += 1
        if 'min_low_snr_percentage' in expected:
            score += 1.0 if low_snr_percent >= expected['min_low_snr_percentage'] else 0.0
            checks += 1
        
        # Atténuation
        attenuation = observed.get('attenuation_signature', False)
        if 'attenuation_expected' in expected:
            expected_att = expected['attenuation_expected']
            score += 1.0 if attenuation == expected_att else 0.0
            checks += 1
        
        return score / checks if checks > 0 else 1.0
    
    def _validate_accuracy_features(self, observed: Dict, expected: Dict) -> float:
        """Valide les caractéristiques de précision."""
        score = 0.0
        checks = 0
        
        # Erreur moyenne
        mean_error = observed.get('mean_error_m', 0)
        if 'max_mean_error_m' in expected:
            score += 1.0 if mean_error <= expected['max_mean_error_m'] else 0.0
            checks += 1
        if 'min_mean_error_m' in expected:
            score += 1.0 if mean_error >= expected['min_mean_error_m'] else 0.0
            checks += 1
        
        # Écart-type erreur
        std_error = observed.get('std_error_m', 0)
        if 'max_std_error_m' in expected:
            score += 1.0 if std_error <= expected['max_std_error_m'] else 0.0
            checks += 1
        
        # Pourcentage haute précision
        high_acc_percent = observed.get('high_accuracy_percentage', 0)
        if 'min_high_accuracy_percentage' in expected:
            score += 1.0 if high_acc_percent >= expected['min_high_accuracy_percentage'] else 0.0
            checks += 1
        if 'max_high_accuracy_percentage' in expected:
            score += 1.0 if high_acc_percent <= expected['max_high_accuracy_percentage'] else 0.0
            checks += 1
        
        return score / checks if checks > 0 else 1.0
    
    def _validate_agps_features(self, observed: Dict, expected: Dict) -> float:
        """Valide les caractéristiques A-GPS."""
        score = 0.0
        checks = 0
        
        # A-GPS attendu
        agps_detected = observed.get('agps_detected', False)
        if 'expected' in expected:
            expected_agps = expected['expected']
            score += 1.0 if agps_detected == expected_agps else 0.0
            checks += 1
        
        return score / checks if checks > 0 else 1.0
    
    def _validate_oscillation_features(self, observed: Dict, expected: Dict) -> float:
        """Valide spécifiquement les oscillations."""
        oscillations_detected = observed.get('oscillations_detected', False)
        water_reflection = observed.get('water_reflection_signature', False)
        
        if oscillations_detected and water_reflection:
            return 1.0
        elif oscillations_detected:
            return 0.7
        else:
            return 0.0
    
    def find_inconsistencies(self, observed_features: Dict, expected_signature: Dict) -> List[str]:
        """Identifie les incohérences entre observé et attendu."""
        inconsistencies = []
        
        # Vérifier multipath
        multipath_obs = observed_features.get('multipath', {})
        multipath_exp = expected_signature.get('multipath', {})
        
        severity = multipath_obs.get('severity_score', 0)
        if 'severity_min' in multipath_exp and severity < multipath_exp['severity_min']:
            inconsistencies.append(f"Multipath severity too low: {severity:.2f} < {multipath_exp['severity_min']}")
        if 'severity_max' in multipath_exp and severity > multipath_exp['severity_max']:
            inconsistencies.append(f"Multipath severity too high: {severity:.2f} > {multipath_exp['severity_max']}")
        
        # Vérifier oscillations
        osc_obs = multipath_obs.get('oscillations_detected', False)
        osc_exp = multipath_exp.get('oscillations_expected', None)
        if osc_exp is not None and osc_obs != osc_exp:
            inconsistencies.append(f"Oscillations mismatch: observed={osc_obs}, expected={osc_exp}")
        
        # Vérifier SNR
        snr_obs = observed_features.get('snr', {})
        snr_exp = expected_signature.get('snr', {})
        
        avg_snr = snr_obs.get('avg_snr', 0)
        if 'min_avg_snr' in snr_exp and avg_snr < snr_exp['min_avg_snr']:
            inconsistencies.append(f"SNR too low: {avg_snr:.1f} < {snr_exp['min_avg_snr']}")
        
        # Vérifier A-GPS
        agps_obs = observed_features.get('agps', {})
        agps_exp = expected_signature.get('agps', {})
        
        agps_detected = agps_obs.get('agps_detected', False)
        agps_expected = agps_exp.get('expected', None)
        if agps_expected is not None and agps_detected != agps_expected:
            inconsistencies.append(f"A-GPS mismatch: observed={agps_detected}, expected={agps_expected}")
        
        return inconsistencies
    
    def generate_reclassification_suggestions(self, observed_features: Dict, current_type: str) -> List[Dict]:
        """Génère des suggestions de reclassification."""
        suggestions = []
        
        # Tester tous les autres types d'environnement
        for env_type, signature in self.expected_characteristics.get('environment_signatures', {}).items():
            if env_type == current_type:
                continue
            
            confidence = self.compute_confidence_score(observed_features, signature)
            if confidence > 0.6:  # Seuil pour suggestion
                suggestions.append({
                    'suggested_type': env_type,
                    'confidence': confidence,
                    'reason': f'Better match with {env_type} characteristics'
                })
        
        # Trier par confiance décroissante
        suggestions.sort(key=lambda x: x['confidence'], reverse=True)
        
        return suggestions[:3]  # Top 3 suggestions
    
    def _get_validation_details(self, observed_features: Dict, expected_signature: Dict) -> Dict:
        """Fournit des détails de validation pour debugging."""
        details = {}
        
        # Détails multipath
        if 'multipath' in observed_features and 'multipath' in expected_signature:
            multipath_obs = observed_features['multipath']
            multipath_exp = expected_signature['multipath']
            
            details['multipath'] = {
                'observed_severity': multipath_obs.get('severity_score', 0),
                'expected_severity_range': {
                    'min': multipath_exp.get('severity_min', 'N/A'),
                    'max': multipath_exp.get('severity_max', 'N/A')
                },
                'oscillations_match': (
                    multipath_obs.get('oscillations_detected', False) == 
                    multipath_exp.get('oscillations_expected', None)
                )
            }
        
        # Détails SNR
        if 'snr' in observed_features and 'snr' in expected_signature:
            snr_obs = observed_features['snr']
            snr_exp = expected_signature['snr']
            
            details['snr'] = {
                'observed_avg': snr_obs.get('avg_snr', 0),
                'expected_min': snr_exp.get('min_avg_snr', 'N/A'),
                'variability_observed': snr_obs.get('snr_variability_index', 0),
                'variability_expected_max': snr_exp.get('max_variability_index', 'N/A')
            }
        
        return details


def validate_site_classification_complete(df: pd.DataFrame, assigned_type: str, 
                                        config_path: str = None) -> Dict[str, Any]:
    """
    Interface principale pour validation complète d'une classification.
    
    Args:
        df: DataFrame avec données GNSS
        assigned_type: Type d'environnement assigné
        config_path: Chemin vers configuration (optionnel)
        
    Returns:
        Résultat complet de validation
    """
    validator = ClassificationValidator(config_path)
    
    try:
        result = validator.validate_classification(df, assigned_type)
        
        # Ajouter métadonnées
        result.update({
            'data_info': {
                'num_points': len(df),
                'duration_minutes': _compute_duration_minutes(df) if 'datetime' in df.columns else 0,
                'coordinates': {
                    'lat': df['latitude_deg'].mean() if 'latitude_deg' in df.columns else None,
                    'lon': df['longitude_deg'].mean() if 'longitude_deg' in df.columns else None
                }
            },
            'validation_timestamp': pd.Timestamp.now().isoformat()
        })
        
        return result
        
    except Exception as e:
        warnings.warn(f"Validation failed: {str(e)}")
        return {
            'confidence': 0.0,
            'valid': False,
            'error': str(e),
            'assigned_type': assigned_type
        }


def _compute_duration_minutes(df: pd.DataFrame) -> float:
    """Calcule la durée de mesure en minutes."""
    if len(df) > 1:
        duration = df['datetime'].max() - df['datetime'].min()
        return duration.total_seconds() / 60.0
    return 0.0
