#!/usr/bin/env python3
"""
Validateur de cohérence entre classification GNSS et contexte géographique.
Ajuste la confiance et propose des alternatives basées sur le contexte.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import warnings


class GeoGNSSValidator:
    """
    Validateur de cohérence géographique-GNSS.
    """
    
    def __init__(self):
        """Initialise le validateur."""
        self.validation_rules = self._get_validation_rules()
    
    def validate_classification_consistency(self, classification: Dict[str, Any], 
                                          geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Valide la cohérence entre classification et contexte géographique.
        
        Args:
            classification: Résultat de classification GNSS
            geo_context: Contexte géographique
            
        Returns:
            Validation avec ajustements de confiance
        """
        env_type = classification['type']
        original_confidence = classification['confidence']
        
        validation = {
            'original_classification': env_type,
            'original_confidence': original_confidence,
            'geo_consistent': True,
            'confidence_adjustment': 1.0,
            'adjusted_confidence': original_confidence,
            'warnings': [],
            'suggestions': [],
            'geo_evidence': {}
        }
        
        # Validation spécifique par type d'environnement
        if env_type == 'PORT_METAL':
            validation = self._validate_port_metal(validation, geo_context)
        elif env_type == 'CANOPY':
            validation = self._validate_canopy(validation, geo_context)
        elif env_type == 'REF_OPEN':
            validation = self._validate_ref_open(validation, geo_context)
        elif env_type == 'URBAN_CANYON':
            validation = self._validate_urban_canyon(validation, geo_context)
        elif env_type == 'PLATEAU_DRY':
            validation = self._validate_plateau_dry(validation, geo_context)
        elif env_type == 'URBAN_MED':
            validation = self._validate_urban_med(validation, geo_context)
        
        # Calcul confiance ajustée
        validation['adjusted_confidence'] = min(1.0, 
            original_confidence * validation['confidence_adjustment'])
        
        # Détermination cohérence globale
        validation['geo_consistent'] = validation['confidence_adjustment'] >= 0.7
        
        return validation
    
    def suggest_alternatives(self, classification: Dict[str, Any], 
                           geo_context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Suggère des classifications alternatives basées sur le contexte géographique.
        
        Args:
            classification: Classification actuelle
            geo_context: Contexte géographique
            
        Returns:
            Liste d'alternatives suggérées
        """
        alternatives = []
        
        # Analyse du contexte pour suggérer des alternatives
        
        # Si forte végétation détectée
        if geo_context.get('vegetation_density', 0) > 0.6:
            alternatives.append({
                'type': 'CANOPY',
                'confidence': 0.8,
                'reason': 'High vegetation density detected',
                'geo_evidence': {'vegetation_density': geo_context.get('vegetation_density')}
            })
        
        # Si zone urbaine dense
        if geo_context.get('urban_density', 0) > 0.7:
            if geo_context.get('building_density', 0) > 0.8:
                alternatives.append({
                    'type': 'URBAN_CANYON',
                    'confidence': 0.7,
                    'reason': 'High urban and building density',
                    'geo_evidence': {
                        'urban_density': geo_context.get('urban_density'),
                        'building_density': geo_context.get('building_density')
                    }
                })
            else:
                alternatives.append({
                    'type': 'URBAN_MED',
                    'confidence': 0.6,
                    'reason': 'Moderate urban density',
                    'geo_evidence': {'urban_density': geo_context.get('urban_density')}
                })
        
        # Si plateau détecté
        elevation_context = geo_context.get('elevation_context', {})
        if elevation_context.get('is_plateau', False):
            alternatives.append({
                'type': 'PLATEAU_DRY',
                'confidence': 0.7,
                'reason': 'Plateau topography detected',
                'geo_evidence': elevation_context
            })
        
        # Si structures métalliques détectées
        if geo_context.get('metal_structures_nearby', False):
            alternatives.append({
                'type': 'PORT_METAL',
                'confidence': 0.8,
                'reason': 'Metal structures detected nearby',
                'geo_evidence': {'metal_structures_nearby': True}
            })
        
        # Si zone dégagée (faible densité urbaine et végétation)
        if (geo_context.get('urban_density', 1) < 0.3 and 
            geo_context.get('vegetation_density', 1) < 0.3):
            alternatives.append({
                'type': 'REF_OPEN',
                'confidence': 0.6,
                'reason': 'Open area with low urban and vegetation density',
                'geo_evidence': {
                    'urban_density': geo_context.get('urban_density'),
                    'vegetation_density': geo_context.get('vegetation_density')
                }
            })
        
        # Filtrer les alternatives identiques à la classification actuelle
        current_type = classification['type']
        alternatives = [alt for alt in alternatives if alt['type'] != current_type]
        
        # Trier par confiance
        alternatives.sort(key=lambda x: x['confidence'], reverse=True)
        
        return alternatives[:3]  # Top 3 alternatives
    
    def compute_confidence_adjustment(self, classification: Dict[str, Any], 
                                    geo_context: Dict[str, Any]) -> float:
        """
        Calcule l'ajustement de confiance basé sur le contexte géographique.
        
        Args:
            classification: Classification GNSS
            geo_context: Contexte géographique
            
        Returns:
            Facteur d'ajustement (0.0-2.0)
        """
        env_type = classification['type']
        adjustment = 1.0
        
        # Règles d'ajustement par environnement
        rules = self.validation_rules.get(env_type, {})
        
        for rule_name, rule in rules.items():
            geo_value = geo_context.get(rule['geo_field'], 0)
            
            if rule['condition'] == 'greater_than':
                if geo_value > rule['threshold']:
                    adjustment *= rule['positive_factor']
                else:
                    adjustment *= rule['negative_factor']
            elif rule['condition'] == 'less_than':
                if geo_value < rule['threshold']:
                    adjustment *= rule['positive_factor']
                else:
                    adjustment *= rule['negative_factor']
            elif rule['condition'] == 'equals':
                if geo_value == rule['threshold']:
                    adjustment *= rule['positive_factor']
                else:
                    adjustment *= rule['negative_factor']
        
        return np.clip(adjustment, 0.1, 2.0)
    
    def _validate_port_metal(self, validation: Dict[str, Any], 
                           geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique PORT_METAL."""
        
        # Vérifier présence de structures métalliques
        if not geo_context.get('metal_structures_nearby', False):
            validation['confidence_adjustment'] *= 0.3
            validation['warnings'].append(
                "No metal structures detected in area - PORT_METAL unlikely"
            )
            validation['suggestions'].append(
                "Consider URBAN_CANYON or CANOPY based on other characteristics"
            )
        else:
            validation['confidence_adjustment'] *= 1.2
            validation['geo_evidence']['metal_structures_confirmed'] = True
        
        # Vérifier proximité de l'eau (ports)
        if geo_context.get('water_bodies_nearby', False):
            validation['confidence_adjustment'] *= 1.3
            validation['geo_evidence']['water_proximity'] = True
        
        # Vérifier densité urbaine (ports généralement en zone urbaine)
        urban_density = geo_context.get('urban_density', 0)
        if urban_density < 0.3:
            validation['confidence_adjustment'] *= 0.7
            validation['warnings'].append(
                "Low urban density for PORT_METAL environment"
            )
        
        return validation
    
    def _validate_canopy(self, validation: Dict[str, Any], 
                        geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique CANOPY."""
        
        # Vérifier densité de végétation
        vegetation_density = geo_context.get('vegetation_density', 0)
        if vegetation_density > 0.6:
            validation['confidence_adjustment'] *= 1.4
            validation['geo_evidence']['high_vegetation_confirmed'] = True
        elif vegetation_density < 0.3:
            validation['confidence_adjustment'] *= 0.4
            validation['warnings'].append(
                "Low vegetation density detected - CANOPY unlikely"
            )
            validation['suggestions'].append(
                "Consider URBAN_MED or REF_OPEN based on urban density"
            )
        
        # Vérifier densité urbaine (canopy incompatible avec urbain dense)
        urban_density = geo_context.get('urban_density', 0)
        if urban_density > 0.7:
            validation['confidence_adjustment'] *= 0.5
            validation['warnings'].append(
                "High urban density incompatible with CANOPY"
            )
        
        return validation
    
    def _validate_ref_open(self, validation: Dict[str, Any], 
                          geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique REF_OPEN."""
        
        # Vérifier faible densité urbaine et végétation
        urban_density = geo_context.get('urban_density', 0)
        vegetation_density = geo_context.get('vegetation_density', 0)
        
        if urban_density < 0.4 and vegetation_density < 0.4:
            validation['confidence_adjustment'] *= 1.3
            validation['geo_evidence']['open_area_confirmed'] = True
        elif urban_density > 0.6 or vegetation_density > 0.6:
            validation['confidence_adjustment'] *= 0.6
            validation['warnings'].append(
                "High urban or vegetation density - not typical REF_OPEN"
            )
        
        # Vérifier absence de structures métalliques
        if geo_context.get('metal_structures_nearby', False):
            validation['confidence_adjustment'] *= 0.8
            validation['warnings'].append(
                "Metal structures nearby - may affect GNSS quality"
            )
        
        return validation
    
    def _validate_urban_canyon(self, validation: Dict[str, Any], 
                             geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique URBAN_CANYON."""
        
        # Vérifier haute densité urbaine et de bâtiments
        urban_density = geo_context.get('urban_density', 0)
        building_density = geo_context.get('building_density', 0)
        
        if urban_density > 0.7 and building_density > 0.7:
            validation['confidence_adjustment'] *= 1.4
            validation['geo_evidence']['urban_canyon_confirmed'] = True
        elif urban_density < 0.5:
            validation['confidence_adjustment'] *= 0.5
            validation['warnings'].append(
                "Low urban density - URBAN_CANYON unlikely"
            )
            validation['suggestions'].append(
                "Consider REF_OPEN or CANOPY based on vegetation"
            )
        
        # Vérifier densité routière
        road_density = geo_context.get('road_density', 0)
        if road_density > 0.6:
            validation['confidence_adjustment'] *= 1.2
            validation['geo_evidence']['high_road_density'] = True
        
        return validation
    
    def _validate_plateau_dry(self, validation: Dict[str, Any], 
                            geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique PLATEAU_DRY."""
        
        # Vérifier contexte d'élévation
        elevation_context = geo_context.get('elevation_context', {})
        is_plateau = elevation_context.get('is_plateau', False)
        estimated_elevation = elevation_context.get('estimated_elevation_m', 0)
        
        if is_plateau and estimated_elevation > 150:
            validation['confidence_adjustment'] *= 1.5
            validation['geo_evidence']['plateau_confirmed'] = True
        elif estimated_elevation < 100:
            validation['confidence_adjustment'] *= 0.6
            validation['warnings'].append(
                "Low elevation - not typical PLATEAU_DRY"
            )
        
        # Vérifier faible densité urbaine (plateaux généralement moins urbanisés)
        urban_density = geo_context.get('urban_density', 0)
        if urban_density < 0.5:
            validation['confidence_adjustment'] *= 1.2
        elif urban_density > 0.8:
            validation['confidence_adjustment'] *= 0.7
        
        return validation
    
    def _validate_urban_med(self, validation: Dict[str, Any], 
                          geo_context: Dict[str, Any]) -> Dict[str, Any]:
        """Validation spécifique URBAN_MED."""
        
        # Vérifier densité urbaine modérée
        urban_density = geo_context.get('urban_density', 0)
        building_density = geo_context.get('building_density', 0)
        
        if 0.4 <= urban_density <= 0.7 and 0.3 <= building_density <= 0.7:
            validation['confidence_adjustment'] *= 1.3
            validation['geo_evidence']['moderate_urban_confirmed'] = True
        elif urban_density > 0.8:
            validation['confidence_adjustment'] *= 0.7
            validation['suggestions'].append(
                "High urban density - consider URBAN_CANYON"
            )
        elif urban_density < 0.3:
            validation['confidence_adjustment'] *= 0.7
            validation['suggestions'].append(
                "Low urban density - consider REF_OPEN"
            )
        
        return validation
    
    def _get_validation_rules(self) -> Dict[str, Dict[str, Any]]:
        """Règles de validation par environnement."""
        return {
            'PORT_METAL': {
                'metal_structures': {
                    'geo_field': 'metal_structures_nearby',
                    'condition': 'equals',
                    'threshold': True,
                    'positive_factor': 1.3,
                    'negative_factor': 0.3
                },
                'water_proximity': {
                    'geo_field': 'water_bodies_nearby',
                    'condition': 'equals',
                    'threshold': True,
                    'positive_factor': 1.2,
                    'negative_factor': 0.9
                }
            },
            'CANOPY': {
                'vegetation_density': {
                    'geo_field': 'vegetation_density',
                    'condition': 'greater_than',
                    'threshold': 0.6,
                    'positive_factor': 1.4,
                    'negative_factor': 0.5
                },
                'urban_density': {
                    'geo_field': 'urban_density',
                    'condition': 'less_than',
                    'threshold': 0.5,
                    'positive_factor': 1.2,
                    'negative_factor': 0.6
                }
            },
            'REF_OPEN': {
                'low_urban': {
                    'geo_field': 'urban_density',
                    'condition': 'less_than',
                    'threshold': 0.4,
                    'positive_factor': 1.3,
                    'negative_factor': 0.7
                },
                'low_vegetation': {
                    'geo_field': 'vegetation_density',
                    'condition': 'less_than',
                    'threshold': 0.4,
                    'positive_factor': 1.2,
                    'negative_factor': 0.8
                }
            },
            'URBAN_CANYON': {
                'high_urban': {
                    'geo_field': 'urban_density',
                    'condition': 'greater_than',
                    'threshold': 0.7,
                    'positive_factor': 1.4,
                    'negative_factor': 0.5
                },
                'high_buildings': {
                    'geo_field': 'building_density',
                    'condition': 'greater_than',
                    'threshold': 0.7,
                    'positive_factor': 1.3,
                    'negative_factor': 0.7
                }
            },
            'PLATEAU_DRY': {
                'elevation': {
                    'geo_field': 'elevation_context.estimated_elevation_m',
                    'condition': 'greater_than',
                    'threshold': 150,
                    'positive_factor': 1.4,
                    'negative_factor': 0.6
                }
            },
            'URBAN_MED': {
                'moderate_urban': {
                    'geo_field': 'urban_density',
                    'condition': 'greater_than',
                    'threshold': 0.3,
                    'positive_factor': 1.2,
                    'negative_factor': 0.8
                }
            }
        }
