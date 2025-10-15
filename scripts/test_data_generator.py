#!/usr/bin/env python3
"""
Générateur de jeux de données GNSS réalistes pour tests de classification.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Tuple
import yaml


class GNSSTestDataGenerator:
    """
    Générateur de données GNSS réalistes pour chaque type d'environnement.
    """
    
    def __init__(self, config_path: str = None):
        """
        Initialise le générateur avec les profils d'environnements.
        
        Args:
            config_path: Chemin vers le fichier de configuration des profils
        """
        if config_path and Path(config_path).exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                loaded_profiles = yaml.safe_load(f)
                # Filtrer seulement les profils d'environnements
                self.profiles = {k: v for k, v in loaded_profiles.items() 
                               if k in ['REF_OPEN', 'URBAN_CANYON', 'PORT_METAL', 'CANOPY', 'URBAN_MED', 'PLATEAU_DRY']}
        else:
            self.profiles = self._get_default_profiles()
    
    def _get_default_profiles(self) -> Dict[str, Any]:
        """Profils par défaut pour chaque environnement."""
        return {
            'REF_OPEN': {
                'description': 'Zone dégagée - conditions optimales',
                'coordinates': {'lat': 48.711042, 'lon': 2.219278},
                'snr_range': [35, 50],
                'hdop_range': [0.8, 2.0],
                'satellites_used': [8, 12],
                'satellites_visible': [12, 16],
                'accuracy_range': [1.0, 5.0],
                'multipath_severity': 0.1,
                'position_jumps_rate': 0.02,
                'oscillation_probability': 0.1
            },
            'URBAN_CANYON': {
                'description': 'Canyon urbain - multitrajets sévères',
                'coordinates': {'lat': 48.860000, 'lon': 2.350000},
                'snr_range': [20, 35],
                'hdop_range': [3.0, 8.0],
                'satellites_used': [4, 8],
                'satellites_visible': [6, 10],
                'accuracy_range': [8.0, 25.0],
                'multipath_severity': 0.8,
                'position_jumps_rate': 0.15,
                'oscillation_probability': 0.7
            },
            'PORT_METAL': {
                'description': 'Structures métalliques - réflexions périodiques',
                'coordinates': {'lat': 48.724567, 'lon': 2.267890},
                'snr_range': [25, 40],
                'hdop_range': [2.0, 5.0],
                'satellites_used': [6, 10],
                'satellites_visible': [8, 12],
                'accuracy_range': [3.0, 12.0],
                'multipath_severity': 0.6,
                'position_jumps_rate': 0.25,
                'oscillation_probability': 0.8
            },
            'CANOPY': {
                'description': 'Sous végétation - atténuation signal',
                'coordinates': {'lat': 48.710000, 'lon': 2.250000},
                'snr_range': [15, 30],
                'hdop_range': [2.5, 6.0],
                'satellites_used': [4, 7],
                'satellites_visible': [6, 9],
                'accuracy_range': [5.0, 15.0],
                'multipath_severity': 0.4,
                'position_jumps_rate': 0.20,
                'oscillation_probability': 0.5
            },
            'URBAN_MED': {
                'description': 'Urbain modéré - conditions intermédiaires',
                'coordinates': {'lat': 48.713456, 'lon': 2.221234},
                'snr_range': [28, 42],
                'hdop_range': [1.5, 4.0],
                'satellites_used': [6, 10],
                'satellites_visible': [9, 13],
                'accuracy_range': [2.0, 8.0],
                'multipath_severity': 0.3,
                'position_jumps_rate': 0.08,
                'oscillation_probability': 0.3
            },
            'PLATEAU_DRY': {
                'description': 'Plateau sec - effets troposphériques',
                'coordinates': {'lat': 48.720000, 'lon': 2.240000},
                'snr_range': [32, 48],
                'hdop_range': [0.9, 2.5],
                'satellites_used': [8, 12],
                'satellites_visible': [11, 15],
                'accuracy_range': [1.5, 6.0],
                'multipath_severity': 0.2,
                'position_jumps_rate': 0.05,
                'oscillation_probability': 0.2
            }
        }
    
    def generate_environment_data(self, env_type: str, duration_minutes: int = 30, 
                                frequency_hz: float = 1.0) -> pd.DataFrame:
        """
        Génère des données GNSS réalistes pour un environnement donné.
        
        Args:
            env_type: Type d'environnement (REF_OPEN, URBAN_CANYON, etc.)
            duration_minutes: Durée de la session en minutes
            frequency_hz: Fréquence d'échantillonnage en Hz
            
        Returns:
            DataFrame avec données GNSS réalistes
        """
        if env_type not in self.profiles:
            raise ValueError(f"Environnement {env_type} non supporté")
        
        profile = self.profiles[env_type]
        num_points = int(duration_minutes * 60 * frequency_hz)
        
        # Génération de la base temporelle
        start_time = datetime.now().replace(second=0, microsecond=0)
        timestamps = [start_time + timedelta(seconds=i/frequency_hz) for i in range(num_points)]
        
        # Coordonnées de base
        base_lat = profile['coordinates']['lat']
        base_lon = profile['coordinates']['lon']
        
        # Génération des données selon le profil
        data = {
            'datetime': timestamps,
            'latitude_deg': self._generate_positions(base_lat, profile, num_points, 'lat'),
            'longitude_deg': self._generate_positions(base_lon, profile, num_points, 'lon'),
            'altitude_m': self._generate_altitude(profile, num_points),
            'accuracy_m': self._generate_accuracy(profile, num_points),
            'num_sats_used': self._generate_satellites_used(profile, num_points),
            'num_sats_in_view': self._generate_satellites_visible(profile, num_points),
            'hdop': self._generate_hdop(profile, num_points),
            'vdop': self._generate_vdop(profile, num_points),
            'snr_avg': self._generate_snr(profile, num_points),
            'env_type': [env_type] * num_points
        }
        
        df = pd.DataFrame(data)
        
        # Ajout des effets spécifiques à l'environnement
        df = self._add_multipath_effects(df, profile)
        df = self._add_position_jumps(df, profile)
        df = self._add_periodic_oscillations(df, profile)
        
        return df
    
    def _generate_positions(self, base_coord: float, profile: Dict, num_points: int, 
                          coord_type: str) -> np.ndarray:
        """Génère les coordonnées avec bruit réaliste."""
        # Bruit de base proportionnel à la précision
        if 'gnss_characteristics' in profile:
            accuracy_factor = np.mean(profile['gnss_characteristics']['accuracy_range']) / 111000
        else:
            accuracy_factor = np.mean(profile['accuracy_range']) / 111000
        
        # Bruit gaussien de base
        base_noise = np.random.normal(0, accuracy_factor * 0.3, num_points)
        
        # Dérive lente (effet ionosphérique/troposphérique)
        drift_amplitude = accuracy_factor * 0.5
        drift = drift_amplitude * np.sin(np.linspace(0, 4*np.pi, num_points))
        
        return base_coord + base_noise + drift
    
    def _generate_altitude(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère l'altitude avec variations réalistes."""
        base_altitude = 150.0  # Altitude de base région Saclay
        
        # Variation selon l'environnement
        if 'PLATEAU' in profile.get('description', ''):
            base_altitude += 50.0
        
        # Bruit proportionnel à la précision verticale
        if 'gnss_characteristics' in profile:
            v_accuracy = np.mean(profile['gnss_characteristics']['accuracy_range']) * 1.5
        else:
            v_accuracy = np.mean(profile['accuracy_range']) * 1.5
        noise = np.random.normal(0, v_accuracy * 0.5, num_points)
        
        return base_altitude + noise
    
    def _generate_accuracy(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère la précision estimée."""
        # Support pour structure YAML avec gnss_characteristics
        if 'gnss_characteristics' in profile:
            min_acc, max_acc = profile['gnss_characteristics']['accuracy_range']
        else:
            min_acc, max_acc = profile['accuracy_range']
        
        # Distribution log-normale pour réalisme
        mean_log = np.log(np.sqrt(min_acc * max_acc))
        std_log = np.log(max_acc / min_acc) / 4
        
        accuracy = np.random.lognormal(mean_log, std_log, num_points)
        return np.clip(accuracy, min_acc, max_acc * 2)
    
    def _generate_satellites_used(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère le nombre de satellites utilisés."""
        if 'gnss_characteristics' in profile:
            min_sats, max_sats = profile['gnss_characteristics']['satellites_used']
        else:
            min_sats, max_sats = profile['satellites_used']
        
        # Variation temporelle réaliste
        base_trend = np.sin(np.linspace(0, 2*np.pi, num_points)) * 0.5 + 0.5
        base_sats = min_sats + (max_sats - min_sats) * base_trend
        
        # Ajout de variations discrètes
        noise = np.random.randint(-1, 2, num_points)
        sats = np.round(base_sats + noise).astype(int)
        
        return np.clip(sats, 4, max_sats)
    
    def _generate_satellites_visible(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère le nombre de satellites visibles."""
        sats_used = self._generate_satellites_used(profile, num_points)
        if 'gnss_characteristics' in profile:
            min_vis, max_vis = profile['gnss_characteristics']['satellites_visible']
        else:
            min_vis, max_vis = profile['satellites_visible']
        
        # Toujours plus de satellites visibles qu'utilisés
        additional = np.random.randint(1, 5, num_points)
        sats_visible = sats_used + additional
        
        return np.clip(sats_visible, sats_used, max_vis)
    
    def _generate_hdop(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère le HDOP."""
        if 'gnss_characteristics' in profile:
            min_hdop, max_hdop = profile['gnss_characteristics']['hdop_range']
        else:
            min_hdop, max_hdop = profile['hdop_range']
        
        # Corrélation inverse avec le nombre de satellites
        sats_used = self._generate_satellites_used(profile, num_points)
        base_hdop = max_hdop - (sats_used - 4) * (max_hdop - min_hdop) / 8
        
        # Ajout de bruit
        noise = np.random.normal(0, (max_hdop - min_hdop) * 0.1, num_points)
        hdop = base_hdop + noise
        
        return np.clip(hdop, min_hdop, max_hdop * 1.5)
    
    def _generate_vdop(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère le VDOP (généralement 1.5x HDOP)."""
        hdop = self._generate_hdop(profile, num_points)
        vdop_factor = np.random.uniform(1.2, 1.8, num_points)
        return hdop * vdop_factor
    
    def _generate_snr(self, profile: Dict, num_points: int) -> np.ndarray:
        """Génère le SNR moyen."""
        if 'gnss_characteristics' in profile:
            min_snr, max_snr = profile['gnss_characteristics']['snr_range']
        else:
            min_snr, max_snr = profile['snr_range']
        
        # Variation temporelle (conditions atmosphériques)
        time_variation = np.sin(np.linspace(0, 3*np.pi, num_points)) * 0.3 + 0.7
        base_snr = min_snr + (max_snr - min_snr) * time_variation
        
        # Bruit haute fréquence
        noise = np.random.normal(0, (max_snr - min_snr) * 0.1, num_points)
        snr = base_snr + noise
        
        return np.clip(snr, 0, max_snr * 1.2)
    
    def _add_multipath_effects(self, df: pd.DataFrame, profile: Dict) -> pd.DataFrame:
        """Ajoute les effets de multitrajets."""
        if 'multipath_effects' in profile:
            severity = profile['multipath_effects']['severity']
        else:
            severity = profile['multipath_severity']
        
        if severity > 0.1:
            # Oscillations de position
            oscillation_freq = np.random.uniform(0.1, 0.5)  # Hz
            time_array = np.arange(len(df)) / len(df) * 2 * np.pi
            
            multipath_lat = severity * 0.00001 * np.sin(oscillation_freq * time_array)
            multipath_lon = severity * 0.00001 * np.cos(oscillation_freq * time_array * 1.3)
            
            df['latitude_deg'] += multipath_lat
            df['longitude_deg'] += multipath_lon
            
            # Dégradation SNR
            snr_degradation = severity * np.random.uniform(0.5, 2.0, len(df))
            df['snr_avg'] -= snr_degradation
        
        return df
    
    def _add_position_jumps(self, df: pd.DataFrame, profile: Dict) -> pd.DataFrame:
        """Ajoute des sauts de position réalistes."""
        if 'multipath_effects' in profile:
            jump_rate = profile['multipath_effects']['position_jumps_rate']
        else:
            jump_rate = profile['position_jumps_rate']
        num_jumps = int(len(df) * jump_rate)
        
        if num_jumps > 0:
            jump_indices = np.random.choice(len(df), num_jumps, replace=False)
            
            for idx in jump_indices:
                # Amplitude du saut proportionnelle à la précision
                jump_amplitude = df.loc[idx, 'accuracy_m'] * np.random.uniform(2, 5)
                
                # Direction aléatoire
                angle = np.random.uniform(0, 2*np.pi)
                lat_jump = jump_amplitude * np.cos(angle) / 111000
                lon_jump = jump_amplitude * np.sin(angle) / (111000 * np.cos(np.radians(df.loc[idx, 'latitude_deg'])))
                
                df.loc[idx, 'latitude_deg'] += lat_jump
                df.loc[idx, 'longitude_deg'] += lon_jump
                df.loc[idx, 'accuracy_m'] *= np.random.uniform(2, 4)
        
        return df
    
    def _add_periodic_oscillations(self, df: pd.DataFrame, profile: Dict) -> pd.DataFrame:
        """Ajoute des oscillations périodiques (structures métalliques)."""
        if 'multipath_effects' in profile:
            osc_prob = profile['multipath_effects']['oscillation_probability']
            severity = profile['multipath_effects']['severity']
        else:
            osc_prob = profile['oscillation_probability']
            severity = profile['multipath_severity']
        
        if osc_prob > np.random.random():
            # Fréquence d'oscillation caractéristique
            freq = np.random.uniform(0.05, 0.2)  # Hz
            time_array = np.arange(len(df))
            
            # Amplitude proportionnelle à la sévérité des multitrajets
            amplitude = severity * 0.00002
            
            oscillation = amplitude * np.sin(2 * np.pi * freq * time_array)
            df['latitude_deg'] += oscillation
            df['longitude_deg'] += oscillation * 0.7  # Légèrement différent
        
        return df
    
    def generate_all_environments(self, duration_minutes: int = 30, 
                                frequency_hz: float = 1.0) -> Dict[str, pd.DataFrame]:
        """
        Génère des jeux de données pour tous les environnements.
        
        Args:
            duration_minutes: Durée par environnement
            frequency_hz: Fréquence d'échantillonnage
            
        Returns:
            Dictionnaire {env_type: DataFrame}
        """
        datasets = {}
        
        for env_type in self.profiles.keys():
            print(f"Génération données {env_type}...")
            datasets[env_type] = self.generate_environment_data(
                env_type, duration_minutes, frequency_hz
            )
        
        return datasets
    
    def save_datasets(self, datasets: Dict[str, pd.DataFrame], 
                     output_dir: str = "data/test_datasets") -> None:
        """
        Sauvegarde les jeux de données générés.
        
        Args:
            datasets: Dictionnaire des datasets
            output_dir: Répertoire de sortie
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        
        for env_type, df in datasets.items():
            filename = f"TEST_{env_type}_{timestamp}.csv"
            filepath = output_path / filename
            
            df.to_csv(filepath, index=False)
            print(f"✅ Sauvé: {filepath}")
            print(f"   Points: {len(df)}, Durée: {df.datetime.max() - df.datetime.min()}")
