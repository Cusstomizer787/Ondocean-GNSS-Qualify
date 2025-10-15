#!/usr/bin/env python3
"""
Classificateur Machine Learning pour environnements GNSS.
Utilise des modèles ensemble pour les cas ambigus.

Copyright (c) 2025 OnDocean GNSS Qualify Project
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
from pathlib import Path
import pickle
import warnings

try:
    from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
    from sklearn.svm import SVC
    from sklearn.model_selection import train_test_split, cross_val_score
    from sklearn.preprocessing import StandardScaler
    from sklearn.metrics import classification_report, confusion_matrix
    SKLEARN_AVAILABLE = True
except ImportError:
    SKLEARN_AVAILABLE = False
    warnings.warn("scikit-learn not available. ML classifier will use fallback mode.")


class GNSSMLClassifier:
    """
    Classificateur ML pour environnements GNSS.
    """
    
    def __init__(self, model_type: str = "ensemble"):
        """
        Initialise le classificateur ML.
        
        Args:
            model_type: Type de modèle ("random_forest", "gradient_boosting", "svm", "ensemble")
        """
        self.model_type = model_type
        self.models = {}
        self.scaler = None
        self.feature_names = []
        self.class_names = ['REF_OPEN', 'URBAN_CANYON', 'PORT_METAL', 'CANOPY', 'URBAN_MED', 'PLATEAU_DRY']
        self.is_trained = False
        
        if not SKLEARN_AVAILABLE:
            warnings.warn("Using fallback classifier - install scikit-learn for full ML functionality")
    
    def train_ensemble(self, X: np.ndarray, y: np.ndarray, feature_names: List[str] = None) -> Dict[str, Any]:
        """
        Entraîne l'ensemble de modèles.
        
        Args:
            X: Features d'entraînement
            y: Labels d'entraînement
            feature_names: Noms des features
            
        Returns:
            Résultats d'entraînement
        """
        if not SKLEARN_AVAILABLE:
            return self._train_fallback(X, y)
        
        self.feature_names = feature_names or [f"feature_{i}" for i in range(X.shape[1])]
        
        # Normalisation des features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        # Division train/test
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y, test_size=0.2, random_state=42, stratify=y
        )
        
        training_results = {}
        
        # Random Forest
        if self.model_type in ["random_forest", "ensemble"]:
            rf = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42
            )
            rf.fit(X_train, y_train)
            self.models['random_forest'] = rf
            
            # Évaluation
            rf_score = rf.score(X_test, y_test)
            rf_cv_scores = cross_val_score(rf, X_scaled, y, cv=5)
            
            training_results['random_forest'] = {
                'test_score': rf_score,
                'cv_mean': rf_cv_scores.mean(),
                'cv_std': rf_cv_scores.std(),
                'feature_importance': dict(zip(self.feature_names, rf.feature_importances_))
            }
        
        # Gradient Boosting
        if self.model_type in ["gradient_boosting", "ensemble"]:
            gb = GradientBoostingClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=6,
                random_state=42
            )
            gb.fit(X_train, y_train)
            self.models['gradient_boosting'] = gb
            
            # Évaluation
            gb_score = gb.score(X_test, y_test)
            gb_cv_scores = cross_val_score(gb, X_scaled, y, cv=5)
            
            training_results['gradient_boosting'] = {
                'test_score': gb_score,
                'cv_mean': gb_cv_scores.mean(),
                'cv_std': gb_cv_scores.std(),
                'feature_importance': dict(zip(self.feature_names, gb.feature_importances_))
            }
        
        # SVM
        if self.model_type in ["svm", "ensemble"]:
            svm = SVC(
                kernel='rbf',
                C=1.0,
                gamma='scale',
                probability=True,
                random_state=42
            )
            svm.fit(X_train, y_train)
            self.models['svm'] = svm
            
            # Évaluation
            svm_score = svm.score(X_test, y_test)
            svm_cv_scores = cross_val_score(svm, X_scaled, y, cv=5)
            
            training_results['svm'] = {
                'test_score': svm_score,
                'cv_mean': svm_cv_scores.mean(),
                'cv_std': svm_cv_scores.std()
            }
        
        self.is_trained = True
        
        # Résumé global
        training_results['summary'] = {
            'n_samples': len(X),
            'n_features': X.shape[1],
            'n_classes': len(np.unique(y)),
            'class_distribution': dict(zip(*np.unique(y, return_counts=True)))
        }
        
        return training_results
    
    def predict_with_confidence(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prédiction avec niveau de confiance.
        
        Args:
            features: Dictionnaire des features
            
        Returns:
            Résultat de prédiction avec confiance
        """
        if not self.is_trained:
            return self._fallback_prediction(features)
        
        if not SKLEARN_AVAILABLE:
            return self._fallback_prediction(features)
        
        # Conversion features en array
        feature_vector = self._features_to_vector(features)
        
        if feature_vector is None:
            return {
                'type': 'UNKNOWN',
                'confidence': 0.0,
                'method': 'ml_error',
                'error': 'Could not extract feature vector'
            }
        
        # Normalisation
        feature_vector_scaled = self.scaler.transform([feature_vector])
        
        predictions = {}
        probabilities = {}
        
        # Prédictions de chaque modèle
        for model_name, model in self.models.items():
            pred = model.predict(feature_vector_scaled)[0]
            predictions[model_name] = pred
            
            if hasattr(model, 'predict_proba'):
                proba = model.predict_proba(feature_vector_scaled)[0]
                probabilities[model_name] = dict(zip(model.classes_, proba))
        
        # Fusion des prédictions (vote majoritaire pondéré)
        if self.model_type == "ensemble" and len(predictions) > 1:
            final_prediction, confidence = self._ensemble_vote(predictions, probabilities)
        else:
            # Modèle unique
            model_name = list(predictions.keys())[0]
            final_prediction = predictions[model_name]
            
            if model_name in probabilities:
                confidence = max(probabilities[model_name].values())
            else:
                confidence = 0.7  # Confiance par défaut
        
        # Alternatives (autres classes avec probabilité élevée)
        alternatives = []
        if probabilities:
            # Moyenne des probabilités
            avg_proba = {}
            for class_name in self.class_names:
                proba_values = [probabilities[model].get(class_name, 0.0) for model in probabilities]
                avg_proba[class_name] = np.mean(proba_values)
            
            # Tri par probabilité
            sorted_classes = sorted(avg_proba.items(), key=lambda x: x[1], reverse=True)
            
            # Alternatives (exclure la prédiction principale)
            for class_name, proba in sorted_classes[1:3]:
                if proba > 0.2:  # Seuil minimum
                    alternatives.append({
                        'type': class_name,
                        'probability': proba
                    })
        
        return {
            'type': final_prediction,
            'confidence': confidence,
            'method': 'ml_ensemble' if len(predictions) > 1 else f'ml_{list(predictions.keys())[0]}',
            'alternatives': alternatives,
            'model_predictions': predictions,
            'probabilities': probabilities
        }
    
    def explain_prediction(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """
        Explique une prédiction (interprétabilité).
        
        Args:
            features: Dictionnaire des features
            
        Returns:
            Explication de la prédiction
        """
        if not self.is_trained or not SKLEARN_AVAILABLE:
            return {'explanation': 'Model not trained or sklearn not available'}
        
        explanation = {}
        
        # Importance des features (Random Forest)
        if 'random_forest' in self.models:
            rf = self.models['random_forest']
            feature_importance = dict(zip(self.feature_names, rf.feature_importances_))
            
            # Top 5 features les plus importantes
            top_features = sorted(feature_importance.items(), key=lambda x: x[1], reverse=True)[:5]
            explanation['top_features'] = top_features
        
        # Valeurs des features utilisées
        feature_vector = self._features_to_vector(features)
        if feature_vector is not None:
            explanation['feature_values'] = dict(zip(self.feature_names, feature_vector))
        
        return explanation
    
    def save_model(self, filepath: str) -> None:
        """Sauvegarde le modèle entraîné."""
        if not self.is_trained:
            raise ValueError("Model must be trained before saving")
        
        model_data = {
            'models': self.models,
            'scaler': self.scaler,
            'feature_names': self.feature_names,
            'class_names': self.class_names,
            'model_type': self.model_type,
            'is_trained': self.is_trained
        }
        
        with open(filepath, 'wb') as f:
            pickle.dump(model_data, f)
    
    def load_model(self, filepath: str) -> None:
        """Charge un modèle sauvegardé."""
        with open(filepath, 'rb') as f:
            model_data = pickle.load(f)
        
        self.models = model_data['models']
        self.scaler = model_data['scaler']
        self.feature_names = model_data['feature_names']
        self.class_names = model_data['class_names']
        self.model_type = model_data['model_type']
        self.is_trained = model_data['is_trained']
    
    def _features_to_vector(self, features: Dict[str, Any]) -> Optional[np.ndarray]:
        """Convertit un dictionnaire de features en vecteur numpy."""
        try:
            if not self.feature_names:
                # Ordre par défaut des features
                expected_features = [
                    'snr_mean', 'hdop_mean', 'accuracy_mean', 'multipath_severity',
                    'position_chaos_index', 'spectral_entropy', 'dominant_frequency',
                    'sats_used_mean', 'global_quality_index', 'snr_hdop_ratio'
                ]
            else:
                expected_features = self.feature_names
            
            vector = []
            for feature_name in expected_features:
                if feature_name in features:
                    vector.append(features[feature_name])
                else:
                    vector.append(0.0)  # Valeur par défaut
            
            return np.array(vector)
        except:
            return None
    
    def _ensemble_vote(self, predictions: Dict[str, str], 
                      probabilities: Dict[str, Dict[str, float]]) -> Tuple[str, float]:
        """Vote d'ensemble pondéré."""
        # Poids des modèles
        model_weights = {
            'random_forest': 0.4,
            'gradient_boosting': 0.4,
            'svm': 0.2
        }
        
        # Accumulation des votes pondérés
        class_scores = {class_name: 0.0 for class_name in self.class_names}
        
        for model_name, prediction in predictions.items():
            weight = model_weights.get(model_name, 0.33)
            
            if model_name in probabilities:
                # Vote pondéré par probabilité
                for class_name, proba in probabilities[model_name].items():
                    class_scores[class_name] += weight * proba
            else:
                # Vote binaire pondéré
                class_scores[prediction] += weight
        
        # Meilleure classe
        best_class = max(class_scores, key=class_scores.get)
        confidence = class_scores[best_class]
        
        return best_class, confidence
    
    def _train_fallback(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Any]:
        """Entraînement fallback sans sklearn."""
        # Classificateur simple basé sur des seuils
        self.fallback_stats = {}
        
        for class_name in np.unique(y):
            class_mask = y == class_name
            class_features = X[class_mask]
            
            # Statistiques par classe
            self.fallback_stats[class_name] = {
                'mean': np.mean(class_features, axis=0),
                'std': np.std(class_features, axis=0),
                'count': np.sum(class_mask)
            }
        
        self.is_trained = True
        
        return {
            'fallback': {
                'method': 'simple_statistics',
                'n_classes': len(np.unique(y)),
                'n_samples': len(X)
            }
        }
    
    def _fallback_prediction(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Prédiction fallback sans sklearn."""
        # Classification simple basée sur des règles
        
        # Extraction de quelques features clés
        snr_mean = features.get('snr_mean', 0.0)
        hdop_mean = features.get('hdop_mean', 999.0)
        multipath_severity = features.get('multipath_severity', 0.0)
        
        # Règles simples
        if snr_mean > 40 and hdop_mean < 2.0 and multipath_severity < 0.3:
            return {'type': 'REF_OPEN', 'confidence': 0.8, 'method': 'fallback_rules'}
        elif snr_mean < 25 and multipath_severity > 0.4:
            return {'type': 'CANOPY', 'confidence': 0.7, 'method': 'fallback_rules'}
        elif multipath_severity > 0.7 and hdop_mean > 5.0:
            return {'type': 'URBAN_CANYON', 'confidence': 0.7, 'method': 'fallback_rules'}
        elif multipath_severity > 0.5:
            return {'type': 'PORT_METAL', 'confidence': 0.6, 'method': 'fallback_rules'}
        else:
            return {'type': 'URBAN_MED', 'confidence': 0.5, 'method': 'fallback_rules'}
