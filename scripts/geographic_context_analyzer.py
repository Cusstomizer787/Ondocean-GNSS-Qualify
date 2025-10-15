#!/usr/bin/env python3
"""
Analyseur de contexte géographique pour validation des classifications GNSS.
Utilise des sources de données géographiques pour valider la cohérence.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
import warnings
from pathlib import Path
import json

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    warnings.warn("requests not available. Geographic context will use offline mode.")


class GeographicContextAnalyzer:
    """
    Analyseur de contexte géographique pour validation GNSS.
    """
    
    def __init__(self, offline_mode: bool = False):
        """
        Initialise l'analyseur géographique.
        
        Args:
            offline_mode: Mode hors ligne (utilise données locales)
        """
        self.offline_mode = offline_mode or not REQUESTS_AVAILABLE
        self.cache = {}
        self.offline_data = self._load_offline_data()
    
    def get_context(self, lat: float, lon: float, radius: int = 500) -> Dict[str, Any]:
        """
        Obtient le contexte géographique complet.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius: Rayon de recherche en mètres
            
        Returns:
            Contexte géographique
        """
        context = {
            'coordinates': {'lat': lat, 'lon': lon},
            'radius': radius,
            'metal_structures_nearby': False,
            'vegetation_density': 0.0,
            'urban_density': 0.0,
            'elevation_context': {},
            'water_bodies_nearby': False,
            'building_density': 0.0,
            'road_density': 0.0
        }
        
        # Structures métalliques
        context['metal_structures_nearby'] = self.get_metal_structures_nearby(lat, lon, radius)
        
        # Densité de végétation
        context['vegetation_density'] = self.get_vegetation_density(lat, lon)
        
        # Densité urbaine
        context['urban_density'] = self.get_urban_density(lat, lon)
        
        # Contexte d'élévation
        context['elevation_context'] = self.get_elevation_context(lat, lon)
        
        # Plans d'eau
        context['water_bodies_nearby'] = self.get_water_bodies_nearby(lat, lon, radius)
        
        # Densité de bâtiments
        context['building_density'] = self.get_building_density(lat, lon, radius)
        
        # Densité routière
        context['road_density'] = self.get_road_density(lat, lon, radius)
        
        return context
    
    def get_metal_structures_nearby(self, lat: float, lon: float, radius: int) -> bool:
        """
        Détecte les structures métalliques à proximité.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius: Rayon de recherche
            
        Returns:
            True si structures métalliques détectées
        """
        if self.offline_mode:
            return self._get_metal_structures_offline(lat, lon, radius)
        
        # Cache key
        cache_key = f"metal_{lat:.6f}_{lon:.6f}_{radius}"
        if cache_key in self.cache:
            return self.cache[cache_key]
        
        try:
            # Requête Overpass API (OpenStreetMap)
            overpass_query = f"""
            [out:json][timeout:25];
            (
              way["railway"="rail"](around:{radius},{lat},{lon});
              way["building"="train_station"](around:{radius},{lat},{lon});
              way["amenity"="fuel"](around:{radius},{lat},{lon});
              way["man_made"="mast"](around:{radius},{lat},{lon});
              way["man_made"="tower"](around:{radius},{lat},{lon});
              way["power"="line"](around:{radius},{lat},{lon});
              way["barrier"="fence"]["material"="metal"](around:{radius},{lat},{lon});
            );
            out geom;
            """
            
            url = "http://overpass-api.de/api/interpreter"
            response = requests.post(url, data=overpass_query, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                has_metal = len(data.get('elements', [])) > 0
                self.cache[cache_key] = has_metal
                return has_metal
            else:
                # Fallback sur données offline
                return self._get_metal_structures_offline(lat, lon, radius)
                
        except Exception as e:
            warnings.warn(f"Error querying metal structures: {e}")
            return self._get_metal_structures_offline(lat, lon, radius)
    
    def get_vegetation_density(self, lat: float, lon: float) -> float:
        """
        Estime la densité de végétation (0-1).
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Densité de végétation (0=aucune, 1=dense)
        """
        if self.offline_mode:
            return self._get_vegetation_density_offline(lat, lon)
        
        # Estimation basée sur la région (Île-de-France)
        # Zone de test autour de Saclay
        saclay_center = (48.7089, 2.1734)
        distance_to_saclay = self._haversine_distance(lat, lon, *saclay_center)
        
        # Modèle simple basé sur la distance aux zones connues
        if distance_to_saclay < 5:  # 5km de Saclay
            # Zones connues
            if self._is_near_forest(lat, lon):
                return 0.8  # Forêt dense
            elif self._is_urban_area(lat, lon):
                return 0.2  # Zone urbaine
            else:
                return 0.4  # Zone mixte
        else:
            return 0.3  # Valeur par défaut
    
    def get_urban_density(self, lat: float, lon: float) -> float:
        """
        Estime la densité urbaine (0-1).
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Densité urbaine (0=rural, 1=urbain dense)
        """
        # Estimation basée sur la proximité aux centres urbains
        paris_center = (48.8566, 2.3522)
        distance_to_paris = self._haversine_distance(lat, lon, *paris_center)
        
        # Modèle de densité urbaine
        if distance_to_paris < 10:  # Centre Paris
            return 0.9
        elif distance_to_paris < 20:  # Proche banlieue
            return 0.7
        elif distance_to_paris < 40:  # Banlieue éloignée (Saclay)
            return 0.4
        else:
            return 0.2  # Zone rurale
    
    def get_elevation_context(self, lat: float, lon: float) -> Dict[str, Any]:
        """
        Obtient le contexte d'élévation.
        
        Args:
            lat: Latitude
            lon: Longitude
            
        Returns:
            Contexte d'élévation
        """
        # Estimation basée sur la topographie connue de la région
        # Plateau de Saclay ~150-200m
        saclay_center = (48.7089, 2.1734)
        distance_to_saclay = self._haversine_distance(lat, lon, *saclay_center)
        
        if distance_to_saclay < 10:  # Région Saclay
            estimated_elevation = 150 + np.random.normal(0, 20)  # 150m ± 20m
            is_plateau = True
        else:
            estimated_elevation = 100 + np.random.normal(0, 30)  # Plaine
            is_plateau = False
        
        return {
            'estimated_elevation_m': max(0, estimated_elevation),
            'is_plateau': is_plateau,
            'elevation_variability': 'low' if is_plateau else 'medium'
        }
    
    def get_water_bodies_nearby(self, lat: float, lon: float, radius: int) -> bool:
        """
        Détecte les plans d'eau à proximité.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius: Rayon de recherche
            
        Returns:
            True si plan d'eau détecté
        """
        # Seine et autres cours d'eau en Île-de-France
        seine_points = [
            (48.8566, 2.3522),  # Paris
            (48.8200, 2.2500),  # Boulogne
            (48.7500, 2.1500),  # Sèvres
        ]
        
        for water_lat, water_lon in seine_points:
            distance = self._haversine_distance(lat, lon, water_lat, water_lon) * 1000  # en mètres
            if distance < radius * 2:  # Zone d'influence élargie
                return True
        
        return False
    
    def get_building_density(self, lat: float, lon: float, radius: int) -> float:
        """
        Estime la densité de bâtiments.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius: Rayon
            
        Returns:
            Densité de bâtiments (0-1)
        """
        urban_density = self.get_urban_density(lat, lon)
        
        # Corrélation avec densité urbaine
        if urban_density > 0.8:
            return 0.9  # Très dense
        elif urban_density > 0.6:
            return 0.7  # Dense
        elif urban_density > 0.4:
            return 0.5  # Modéré
        elif urban_density > 0.2:
            return 0.3  # Faible
        else:
            return 0.1  # Très faible
    
    def get_road_density(self, lat: float, lon: float, radius: int) -> float:
        """
        Estime la densité routière.
        
        Args:
            lat: Latitude
            lon: Longitude
            radius: Rayon
            
        Returns:
            Densité routière (0-1)
        """
        # Corrélation avec densité urbaine
        urban_density = self.get_urban_density(lat, lon)
        
        # Ajustement pour les axes majeurs (A86, N118, etc.)
        major_roads = [
            (48.7200, 2.2000),  # N118
            (48.7500, 2.1800),  # A86
        ]
        
        road_bonus = 0.0
        for road_lat, road_lon in major_roads:
            distance = self._haversine_distance(lat, lon, road_lat, road_lon) * 1000
            if distance < 1000:  # 1km d'un axe majeur
                road_bonus = 0.2
                break
        
        return min(1.0, urban_density * 0.8 + road_bonus)
    
    def _load_offline_data(self) -> Dict[str, Any]:
        """Charge les données géographiques offline."""
        # Données simplifiées pour la région de test
        return {
            'known_metal_structures': [
                {'lat': 48.7246, 'lon': 2.2679, 'type': 'train_station'},  # Gare Massy
                {'lat': 48.7100, 'lon': 2.2100, 'type': 'power_line'},     # Ligne électrique
            ],
            'forest_areas': [
                {'lat': 48.7000, 'lon': 2.2500, 'radius': 2000},  # Forêt de Verrières
            ],
            'urban_centers': [
                {'lat': 48.8566, 'lon': 2.3522, 'radius': 10000},  # Paris
                {'lat': 48.7200, 'lon': 2.2200, 'radius': 3000},   # Palaiseau
            ]
        }
    
    def _get_metal_structures_offline(self, lat: float, lon: float, radius: int) -> bool:
        """Version offline de détection des structures métalliques."""
        for structure in self.offline_data['known_metal_structures']:
            distance = self._haversine_distance(lat, lon, structure['lat'], structure['lon']) * 1000
            if distance < radius:
                return True
        return False
    
    def _get_vegetation_density_offline(self, lat: float, lon: float) -> float:
        """Version offline de densité de végétation."""
        # Vérifier proximité des forêts
        for forest in self.offline_data['forest_areas']:
            distance = self._haversine_distance(lat, lon, forest['lat'], forest['lon']) * 1000
            if distance < forest['radius']:
                return 0.8  # Dense
        
        # Vérifier zones urbaines
        for urban in self.offline_data['urban_centers']:
            distance = self._haversine_distance(lat, lon, urban['lat'], urban['lon']) * 1000
            if distance < urban['radius']:
                return 0.2  # Faible
        
        return 0.4  # Modéré par défaut
    
    def _is_near_forest(self, lat: float, lon: float) -> bool:
        """Vérifie si proche d'une forêt."""
        forest_areas = [
            (48.7000, 2.2500),  # Forêt de Verrières
            (48.6800, 2.1800),  # Autres zones boisées
        ]
        
        for forest_lat, forest_lon in forest_areas:
            distance = self._haversine_distance(lat, lon, forest_lat, forest_lon)
            if distance < 2:  # 2km
                return True
        return False
    
    def _is_urban_area(self, lat: float, lon: float) -> bool:
        """Vérifie si en zone urbaine."""
        urban_centers = [
            (48.8566, 2.3522),  # Paris
            (48.7200, 2.2200),  # Palaiseau
            (48.7300, 2.2100),  # Orsay
        ]
        
        for urban_lat, urban_lon in urban_centers:
            distance = self._haversine_distance(lat, lon, urban_lat, urban_lon)
            if distance < 5:  # 5km
                return True
        return False
    
    def _haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """
        Calcule la distance haversine entre deux points.
        
        Returns:
            Distance en kilomètres
        """
        R = 6371  # Rayon de la Terre en km
        
        lat1_rad = np.radians(lat1)
        lat2_rad = np.radians(lat2)
        dlat = np.radians(lat2 - lat1)
        dlon = np.radians(lon2 - lon1)
        
        a = (np.sin(dlat/2)**2 + 
             np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(dlon/2)**2)
        c = 2 * np.arcsin(np.sqrt(a))
        
        return R * c
