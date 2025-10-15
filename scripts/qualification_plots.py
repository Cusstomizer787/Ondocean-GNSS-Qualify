#!/usr/bin/env python3
"""
Générateur de graphiques pour la qualification GNSS smartphone.
Crée des visualisations standardisées des performances.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from typing import Dict, Any, Optional
import warnings

# Configuration matplotlib pour éviter les warnings
plt.style.use('default')
warnings.filterwarnings('ignore', category=UserWarning, module='matplotlib')


def plot_precision_distribution(df: pd.DataFrame, output_path: Path) -> bool:
    """
    Génère un histogramme de la distribution des erreurs de position.
    
    Args:
        df: DataFrame avec données GNSS
        output_path: Chemin de sortie pour le graphique
        
    Returns:
        True si génération réussie
    """
    try:
        if len(df) < 10:
            return False
        
        # Calcul des erreurs de position
        ref_lat = df['latitude_deg'].mean()
        ref_lon = df['longitude_deg'].mean()
        
        lat_errors = (df['latitude_deg'] - ref_lat) * 111000
        lon_errors = (df['longitude_deg'] - ref_lon) * 111000 * np.cos(np.radians(ref_lat))
        radial_errors = np.sqrt(lat_errors**2 + lon_errors**2)
        
        # Création du graphique
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
        
        # Histogramme des erreurs radiales
        ax1.hist(radial_errors, bins=20, alpha=0.7, color='skyblue', edgecolor='black')
        ax1.axvline(np.percentile(radial_errors, 50), color='red', linestyle='--', 
                   label=f'CEP 50%: {np.percentile(radial_errors, 50):.2f}m')
        ax1.axvline(np.percentile(radial_errors, 95), color='orange', linestyle='--',
                   label=f'CEP 95%: {np.percentile(radial_errors, 95):.2f}m')
        ax1.set_xlabel('Erreur Radiale (m)')
        ax1.set_ylabel('Fréquence')
        ax1.set_title('Distribution des Erreurs de Position')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # Scatter plot des erreurs
        ax2.scatter(lon_errors, lat_errors, alpha=0.6, s=20)
        ax2.set_xlabel('Erreur Longitude (m)')
        ax2.set_ylabel('Erreur Latitude (m)')
        ax2.set_title('Dispersion des Erreurs de Position')
        ax2.grid(True, alpha=0.3)
        ax2.axis('equal')
        
        # Cercles CEP
        circle_50 = plt.Circle((0, 0), np.percentile(radial_errors, 50), 
                              fill=False, color='red', linestyle='--', alpha=0.7)
        circle_95 = plt.Circle((0, 0), np.percentile(radial_errors, 95), 
                              fill=False, color='orange', linestyle='--', alpha=0.7)
        ax2.add_patch(circle_50)
        ax2.add_patch(circle_95)
        
        plt.tight_layout()
        plt.savefig(output_path / 'precision_distribution.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except Exception as e:
        warnings.warn(f"Erreur génération graphique précision: {e}")
        return False


def plot_signal_quality_timeline(df: pd.DataFrame, output_path: Path) -> bool:
    """
    Génère un graphique temporel de la qualité du signal.
    
    Args:
        df: DataFrame avec données GNSS
        output_path: Chemin de sortie
        
    Returns:
        True si génération réussie
    """
    try:
        if len(df) < 10:
            return False
        
        # Préparation des données
        df_sorted = df.sort_values('datetime').copy()
        
        # Création du graphique
        fig, axes = plt.subplots(3, 1, figsize=(12, 10), sharex=True)
        
        # SNR
        if 'snr_avg' in df_sorted.columns:
            axes[0].plot(df_sorted['datetime'], df_sorted['snr_avg'], 'b-', alpha=0.7)
            axes[0].axhline(35, color='orange', linestyle='--', alpha=0.7, label='Seuil Bon (35 dB-Hz)')
            axes[0].axhline(40, color='green', linestyle='--', alpha=0.7, label='Seuil Excellent (40 dB-Hz)')
            axes[0].set_ylabel('SNR (dB-Hz)')
            axes[0].set_title('Évolution de la Qualité du Signal GNSS')
            axes[0].legend()
            axes[0].grid(True, alpha=0.3)
        
        # HDOP
        if 'hdop' in df_sorted.columns:
            axes[1].plot(df_sorted['datetime'], df_sorted['hdop'], 'r-', alpha=0.7)
            axes[1].axhline(2, color='green', linestyle='--', alpha=0.7, label='Seuil Excellent (2.0)')
            axes[1].axhline(5, color='orange', linestyle='--', alpha=0.7, label='Seuil Bon (5.0)')
            axes[1].set_ylabel('HDOP')
            axes[1].legend()
            axes[1].grid(True, alpha=0.3)
        
        # Nombre de satellites
        if 'num_sats_used' in df_sorted.columns:
            axes[2].plot(df_sorted['datetime'], df_sorted['num_sats_used'], 'g-', alpha=0.7)
            axes[2].axhline(4, color='red', linestyle='--', alpha=0.7, label='Minimum (4)')
            axes[2].axhline(8, color='green', linestyle='--', alpha=0.7, label='Excellent (8+)')
            axes[2].set_ylabel('Satellites Utilisés')
            axes[2].set_xlabel('Temps')
            axes[2].legend()
            axes[2].grid(True, alpha=0.3)
        
        # Formatage des axes temporels
        for ax in axes:
            ax.tick_params(axis='x', rotation=45)
        
        plt.tight_layout()
        plt.savefig(output_path / 'signal_quality_timeline.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except Exception as e:
        warnings.warn(f"Erreur génération timeline signal: {e}")
        return False


def plot_qualification_radar(metrics: Dict[str, Any], output_path: Path) -> bool:
    """
    Génère un graphique radar des performances de qualification.
    
    Args:
        metrics: Métriques de qualification
        output_path: Chemin de sortie
        
    Returns:
        True si génération réussie
    """
    try:
        # Données pour le radar
        categories = ['Précision', 'Temporel', 'Signal', 'Disponibilité']
        
        # Récupération des scores composants
        component_scores = metrics.get('component_scores', {})
        values = [
            component_scores.get('precision', 0),
            component_scores.get('temporal', 0), 
            component_scores.get('signal', 0),
            component_scores.get('availability', 0)
        ]
        
        # Fermeture du radar
        values += values[:1]
        
        # Angles pour le radar
        angles = np.linspace(0, 2 * np.pi, len(categories), endpoint=False).tolist()
        angles += angles[:1]
        
        # Création du graphique
        fig, ax = plt.subplots(figsize=(8, 8), subplot_kw=dict(projection='polar'))
        
        # Tracé du radar
        ax.plot(angles, values, 'o-', linewidth=2, label='Performance', color='blue')
        ax.fill(angles, values, alpha=0.25, color='blue')
        
        # Lignes de référence
        ax.plot(angles, [100] * len(angles), '--', alpha=0.5, color='green', label='Excellent (100)')
        ax.plot(angles, [75] * len(angles), '--', alpha=0.5, color='orange', label='Bon (75)')
        ax.plot(angles, [60] * len(angles), '--', alpha=0.5, color='red', label='Acceptable (60)')
        
        # Configuration
        ax.set_xticks(angles[:-1])
        ax.set_xticklabels(categories)
        ax.set_ylim(0, 100)
        ax.set_yticks([20, 40, 60, 80, 100])
        ax.set_yticklabels(['20', '40', '60', '80', '100'])
        ax.grid(True)
        
        # Titre et légende
        score = metrics.get('score', 0)
        level = metrics.get('level', 'UNKNOWN')
        ax.set_title(f'Qualification GNSS Smartphone\nScore Global: {score:.0f}/100 ({level})', 
                    size=14, fontweight='bold', pad=20)
        ax.legend(loc='upper right', bbox_to_anchor=(1.2, 1.0))
        
        plt.tight_layout()
        plt.savefig(output_path / 'qualification_radar.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except Exception as e:
        warnings.warn(f"Erreur génération radar: {e}")
        return False


def plot_availability_chart(df: pd.DataFrame, output_path: Path) -> bool:
    """
    Génère un graphique de disponibilité du signal.
    
    Args:
        df: DataFrame avec données GNSS
        output_path: Chemin de sortie
        
    Returns:
        True si génération réussie
    """
    try:
        if len(df) < 10:
            return False
        
        # Préparation des données
        df_sorted = df.sort_values('datetime').copy()
        
        # Détection des gaps
        time_diffs = df_sorted['datetime'].diff().dt.total_seconds()
        expected_interval = time_diffs.median()
        gaps = time_diffs > (2 * expected_interval)
        
        # Création du graphique
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        
        # Disponibilité temporelle
        availability_mask = np.ones(len(df_sorted))
        gap_indices = np.where(gaps)[0]
        
        for gap_idx in gap_indices:
            availability_mask[gap_idx] = 0
        
        ax1.plot(df_sorted['datetime'], availability_mask, 'g-', linewidth=2)
        ax1.fill_between(df_sorted['datetime'], availability_mask, alpha=0.3, color='green')
        ax1.set_ylabel('Signal Disponible')
        ax1.set_title('Disponibilité du Signal GNSS')
        ax1.set_ylim(-0.1, 1.1)
        ax1.grid(True, alpha=0.3)
        
        # Nombre de satellites dans le temps
        if 'num_sats_used' in df_sorted.columns:
            ax2.plot(df_sorted['datetime'], df_sorted['num_sats_used'], 'b-', alpha=0.7)
            ax2.axhline(4, color='red', linestyle='--', alpha=0.7, label='Minimum (4)')
            ax2.axhline(8, color='green', linestyle='--', alpha=0.7, label='Optimal (8+)')
            ax2.set_ylabel('Satellites Utilisés')
            ax2.set_xlabel('Temps')
            ax2.legend()
            ax2.grid(True, alpha=0.3)
        
        # Statistiques
        availability_pct = (1 - gaps.sum() / len(df_sorted)) * 100
        continuity_pct = availability_pct  # Simplification
        
        # Texte informatif
        info_text = f'Disponibilité: {availability_pct:.1f}%\nContinuité: {continuity_pct:.1f}%\nGaps détectés: {gaps.sum()}'
        ax1.text(0.02, 0.98, info_text, transform=ax1.transAxes, 
                verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(output_path / 'availability_chart.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except Exception as e:
        warnings.warn(f"Erreur génération graphique disponibilité: {e}")
        return False


def generate_all_qualification_plots(df: pd.DataFrame, metrics: Dict[str, Any], 
                                   output_dir: Path) -> Dict[str, bool]:
    """
    Génère tous les graphiques de qualification.
    
    Args:
        df: DataFrame avec données GNSS
        metrics: Métriques de qualification
        output_dir: Répertoire de sortie
        
    Returns:
        Dictionnaire avec statut de chaque graphique
    """
    # Création du répertoire
    plots_dir = output_dir / "qualification_plots"
    plots_dir.mkdir(exist_ok=True)
    
    results = {}
    
    # Génération de chaque graphique
    results['precision_distribution'] = plot_precision_distribution(df, plots_dir)
    results['signal_quality_timeline'] = plot_signal_quality_timeline(df, plots_dir)
    results['qualification_radar'] = plot_qualification_radar(metrics, plots_dir)
    results['availability_chart'] = plot_availability_chart(df, plots_dir)
    
    # Graphique de synthèse
    results['summary_chart'] = create_summary_chart(metrics, plots_dir)
    
    return results


def create_summary_chart(metrics: Dict[str, Any], output_path: Path) -> bool:
    """
    Crée un graphique de synthèse avec toutes les métriques principales.
    
    Args:
        metrics: Métriques de qualification
        output_path: Chemin de sortie
        
    Returns:
        True si génération réussie
    """
    try:
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
        
        # Score global (gauge)
        score = metrics.get('score', 0)
        level = metrics.get('level', 'UNKNOWN')
        
        # Gauge du score
        theta = np.linspace(0, np.pi, 100)
        r = np.ones_like(theta)
        
        ax1 = plt.subplot(2, 2, 1, projection='polar')
        ax1.plot(theta, r, 'k-', linewidth=8, alpha=0.3)
        
        # Couleur selon le niveau
        colors = {'EXCELLENT': 'green', 'BON': 'orange', 'ACCEPTABLE': 'yellow', 'INSUFFISANT': 'red'}
        color = colors.get(level, 'gray')
        
        score_theta = np.linspace(0, np.pi * score / 100, int(score))
        score_r = np.ones_like(score_theta)
        ax1.plot(score_theta, score_r, color=color, linewidth=8)
        
        ax1.set_ylim(0, 1.2)
        ax1.set_title(f'Score Global\n{score:.0f}/100\n{level}', fontweight='bold')
        ax1.set_rticks([])
        ax1.set_thetagrids([0, 45, 90, 135, 180], ['0', '25', '50', '75', '100'])
        
        # Métriques principales (barres)
        ax2 = plt.subplot(2, 2, 2)
        categories = ['Précision', 'Temporel', 'Signal', 'Disponibilité']
        component_scores = metrics.get('component_scores', {})
        values = [
            component_scores.get('precision', 0),
            component_scores.get('temporal', 0),
            component_scores.get('signal', 0),
            component_scores.get('availability', 0)
        ]
        
        bars = ax2.bar(categories, values, color=['blue', 'green', 'orange', 'red'], alpha=0.7)
        ax2.set_ylim(0, 100)
        ax2.set_ylabel('Score')
        ax2.set_title('Scores par Composant')
        ax2.grid(True, alpha=0.3)
        
        # Ajout des valeurs sur les barres
        for bar, value in zip(bars, values):
            ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 2,
                    f'{value:.0f}', ha='center', va='bottom', fontweight='bold')
        
        # Métriques techniques
        ax3 = plt.subplot(2, 2, 3)
        tech_labels = ['RMS H.', 'SNR', 'HDOP', 'Satellites']
        tech_values = [
            metrics.get('rms_horizontal', 0),
            metrics.get('snr_mean', 0),
            metrics.get('hdop_mean', 0),
            metrics.get('satellites_used', 0)
        ]
        tech_units = ['m', 'dB-Hz', '', '']
        
        y_pos = np.arange(len(tech_labels))
        ax3.barh(y_pos, tech_values, alpha=0.7)
        ax3.set_yticks(y_pos)
        ax3.set_yticklabels(tech_labels)
        ax3.set_xlabel('Valeur')
        ax3.set_title('Métriques Techniques')
        
        # Ajout des valeurs et unités
        for i, (value, unit) in enumerate(zip(tech_values, tech_units)):
            ax3.text(value + max(tech_values) * 0.02, i, f'{value:.1f} {unit}',
                    va='center', fontweight='bold')
        
        # Informations générales
        ax4 = plt.subplot(2, 2, 4)
        ax4.axis('off')
        
        info_text = f"""
QUALIFICATION GNSS SMARTPHONE

Points analysés: {metrics.get('points_analyzed', 0)}
Durée test: {metrics.get('duration_minutes', 0):.1f} min
Date: {metrics.get('test_date', 'N/A')}

PERFORMANCE:
• RMS Horizontal: {metrics.get('rms_horizontal', 0):.3f} m
• TTFF Moyen: {metrics.get('ttff_mean', 0):.1f} s
• Disponibilité: {metrics.get('availability', 0):.1f}%

NIVEAU: {level}
SCORE: {score:.0f}/100
        """
        
        ax4.text(0.1, 0.9, info_text, transform=ax4.transAxes, fontsize=10,
                verticalalignment='top', fontfamily='monospace',
                bbox=dict(boxstyle='round,pad=0.5', facecolor='lightgray', alpha=0.8))
        
        plt.tight_layout()
        plt.savefig(output_path / 'qualification_summary.png', dpi=300, bbox_inches='tight')
        plt.close()
        
        return True
        
    except Exception as e:
        warnings.warn(f"Erreur génération graphique synthèse: {e}")
        return False
