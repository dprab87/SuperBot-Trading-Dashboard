"""
Advanced ML Model Manager
Supports multiple model types with flexible training and prediction
"""

import pickle
import joblib
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.calibration import CalibratedClassifierCV
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import logging

# Try to import optional advanced models
try:
    import xgboost as xgb
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

try:
    import lightgbm as lgb
    HAS_LIGHTGBM = True
except ImportError:
    HAS_LIGHTGBM = False

try:
    from tensorflow import keras
    HAS_TENSORFLOW = True
except ImportError:
    HAS_TENSORFLOW = False

from config import settings

logger = logging.getLogger(__name__)


class MLModel:
    """Base class for ML models"""

    def __init__(self, name: str, model_type: str):
        self.name = name
        self.model_type = model_type
        self.model = None
        self.scaler = StandardScaler()
        self.classes_ = []
        self.is_trained = False
        self.training_date = None
        self.performance_metrics = {}

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train the model"""
        raise NotImplementedError

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        raise NotImplementedError

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities"""
        raise NotImplementedError

    def evaluate(self, X: np.ndarray, y: np.ndarray) -> Dict[str, float]:
        """Evaluate model performance"""
        y_pred = self.predict(X)
        y_proba = self.predict_proba(X)

        metrics = {
            'accuracy': accuracy_score(y, y_pred),
            'precision': precision_score(y, y_pred, average='weighted', zero_division=0),
            'recall': recall_score(y, y_pred, average='weighted', zero_division=0),
            'f1_score': f1_score(y, y_pred, average='weighted', zero_division=0),
        }

        try:
            if len(self.classes_) == 2:
                metrics['roc_auc'] = roc_auc_score(y, y_proba[:, 1])
            else:
                metrics['roc_auc'] = roc_auc_score(y, y_proba, multi_class='ovr', average='weighted')
        except:
            metrics['roc_auc'] = 0.0

        self.performance_metrics = metrics
        return metrics

    def save(self, path: Path):
        """Save model to disk"""
        path.parent.mkdir(parents=True, exist_ok=True)

        model_data = {
            'name': self.name,
            'model_type': self.model_type,
            'model': self.model,
            'scaler': self.scaler,
            'classes_': self.classes_,
            'is_trained': self.is_trained,
            'training_date': self.training_date,
            'performance_metrics': self.performance_metrics
        }

        with open(path, 'wb') as f:
            pickle.dump(model_data, f)

        logger.info(f"Model '{self.name}' saved to {path}")

    def load(self, path: Path):
        """Load model from disk"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)

        self.name = model_data['name']
        self.model_type = model_data['model_type']
        self.model = model_data['model']
        self.scaler = model_data['scaler']
        self.classes_ = model_data['classes_']
        self.is_trained = model_data['is_trained']
        self.training_date = model_data.get('training_date')
        self.performance_metrics = model_data.get('performance_metrics', {})

        logger.info(f"Model '{self.name}' loaded from {path}")


class RandomForestModel(MLModel):
    """Random Forest Classifier with Isotonic Calibration"""

    def __init__(self, name: str = "RandomForest"):
        super().__init__(name, "random_forest")

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train Random Forest model"""
        logger.info(f"Training {self.name} model...")

        # Scale features
        X_scaled = self.scaler.fit_transform(X)

        # Create base model
        base_model = RandomForestClassifier(
            n_estimators=300,
            max_depth=12,
            min_samples_split=5,
            min_samples_leaf=2,
            random_state=42,
            class_weight='balanced_subsample',
            n_jobs=-1
        )

        # Calibrate with isotonic regression
        self.model = CalibratedClassifierCV(base_model, method='isotonic', cv=3)
        self.model.fit(X_scaled, y)

        self.classes_ = list(self.model.classes_)
        self.is_trained = True
        self.training_date = datetime.utcnow()

        logger.info(f"{self.name} training complete. Classes: {self.classes_}")

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)


class XGBoostModel(MLModel):
    """XGBoost Classifier"""

    def __init__(self, name: str = "XGBoost"):
        super().__init__(name, "xgboost")
        if not HAS_XGBOOST:
            raise ImportError("XGBoost not installed. Install with: pip install xgboost")

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train XGBoost model"""
        logger.info(f"Training {self.name} model...")

        X_scaled = self.scaler.fit_transform(X)

        # Encode labels
        from sklearn.preprocessing import LabelEncoder
        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)
        self.classes_ = list(self.label_encoder.classes_)

        # Train XGBoost
        self.model = xgb.XGBClassifier(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.05,
            subsample=0.8,
            colsample_bytree=0.8,
            random_state=42,
            n_jobs=-1,
            use_label_encoder=False
        )

        self.model.fit(X_scaled, y_encoded)
        self.is_trained = True
        self.training_date = datetime.utcnow()

        logger.info(f"{self.name} training complete")

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        y_pred = self.model.predict(X_scaled)
        return self.label_encoder.inverse_transform(y_pred)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)


class LightGBMModel(MLModel):
    """LightGBM Classifier"""

    def __init__(self, name: str = "LightGBM"):
        super().__init__(name, "lightgbm")
        if not HAS_LIGHTGBM:
            raise ImportError("LightGBM not installed. Install with: pip install lightgbm")

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train LightGBM model"""
        logger.info(f"Training {self.name} model...")

        X_scaled = self.scaler.fit_transform(X)

        from sklearn.preprocessing import LabelEncoder
        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)
        self.classes_ = list(self.label_encoder.classes_)

        self.model = lgb.LGBMClassifier(
            n_estimators=200,
            max_depth=8,
            learning_rate=0.05,
            num_leaves=31,
            random_state=42,
            n_jobs=-1
        )

        self.model.fit(X_scaled, y_encoded)
        self.is_trained = True
        self.training_date = datetime.utcnow()

        logger.info(f"{self.name} training complete")

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        y_pred = self.model.predict(X_scaled)
        return self.label_encoder.inverse_transform(y_pred)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        return self.model.predict_proba(X_scaled)


class NeuralNetworkModel(MLModel):
    """Neural Network Classifier (TensorFlow/Keras)"""

    def __init__(self, name: str = "NeuralNetwork"):
        super().__init__(name, "neural_network")
        if not HAS_TENSORFLOW:
            raise ImportError("TensorFlow not installed. Install with: pip install tensorflow")

    def fit(self, X: np.ndarray, y: np.ndarray):
        """Train Neural Network model"""
        logger.info(f"Training {self.name} model...")

        X_scaled = self.scaler.fit_transform(X)

        from sklearn.preprocessing import LabelEncoder
        from tensorflow.keras.utils import to_categorical

        self.label_encoder = LabelEncoder()
        y_encoded = self.label_encoder.fit_transform(y)
        self.classes_ = list(self.label_encoder.classes_)

        y_categorical = to_categorical(y_encoded)
        num_classes = len(self.classes_)
        input_dim = X_scaled.shape[1]

        # Build model
        self.model = keras.Sequential([
            keras.layers.Dense(128, activation='relu', input_dim=input_dim),
            keras.layers.Dropout(0.3),
            keras.layers.Dense(64, activation='relu'),
            keras.layers.Dropout(0.2),
            keras.layers.Dense(32, activation='relu'),
            keras.layers.Dense(num_classes, activation='softmax')
        ])

        self.model.compile(
            optimizer='adam',
            loss='categorical_crossentropy',
            metrics=['accuracy']
        )

        # Train
        self.model.fit(
            X_scaled, y_categorical,
            epochs=50,
            batch_size=32,
            validation_split=0.2,
            verbose=0
        )

        self.is_trained = True
        self.training_date = datetime.utcnow()

        logger.info(f"{self.name} training complete")

    def predict(self, X: np.ndarray) -> np.ndarray:
        """Make predictions"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        y_proba = self.model.predict(X_scaled, verbose=0)
        y_pred = np.argmax(y_proba, axis=1)
        return self.label_encoder.inverse_transform(y_pred)

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict probabilities"""
        if not self.is_trained:
            raise RuntimeError(f"Model {self.name} not trained")
        X_scaled = self.scaler.transform(X)
        return self.model.predict(X_scaled, verbose=0)


class ModelManager:
    """
    Manages multiple ML models
    Supports ensemble predictions and model selection
    """

    def __init__(self, models_dir: str = "models"):
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(exist_ok=True)

        self.models: Dict[str, MLModel] = {}
        self.active_model_name: Optional[str] = None

        logger.info(f"ModelManager initialized. Models directory: {self.models_dir}")

    def add_model(self, model: MLModel):
        """Add a model to the manager"""
        self.models[model.name] = model
        logger.info(f"Model '{model.name}' added to manager")

    def create_default_models(self):
        """Create all available default models"""
        logger.info("Creating default models...")

        # Always available: RandomForest
        self.add_model(RandomForestModel("RandomForest"))

        # Optional: XGBoost
        if HAS_XGBOOST:
            self.add_model(XGBoostModel("XGBoost"))
            logger.info("XGBoost model added")

        # Optional: LightGBM
        if HAS_LIGHTGBM:
            self.add_model(LightGBMModel("LightGBM"))
            logger.info("LightGBM model added")

        # Optional: Neural Network
        if HAS_TENSORFLOW:
            self.add_model(NeuralNetworkModel("NeuralNetwork"))
            logger.info("Neural Network model added")

        logger.info(f"Total models available: {len(self.models)}")

    def train_model(self, model_name: str, X: np.ndarray, y: np.ndarray):
        """Train a specific model"""
        if model_name not in self.models:
            raise ValueError(f"Model '{model_name}' not found")

        model = self.models[model_name]
        model.fit(X, y)

        # Save trained model
        model_path = self.models_dir / f"{model_name}.pkl"
        model.save(model_path)

        logger.info(f"Model '{model_name}' trained and saved")

    def train_all_models(self, X: np.ndarray, y: np.ndarray):
        """Train all available models"""
        logger.info(f"Training {len(self.models)} models...")

        for model_name, model in self.models.items():
            try:
                logger.info(f"Training {model_name}...")
                self.train_model(model_name, X, y)
            except Exception as e:
                logger.error(f"Error training {model_name}: {e}")

        logger.info("All models trained")

    def evaluate_all_models(self, X: np.ndarray, y: np.ndarray) -> Dict[str, Dict]:
        """Evaluate all trained models"""
        results = {}

        for model_name, model in self.models.items():
            if not model.is_trained:
                logger.warning(f"Model '{model_name}' not trained, skipping evaluation")
                continue

            try:
                metrics = model.evaluate(X, y)
                results[model_name] = metrics
                logger.info(f"{model_name} - Accuracy: {metrics['accuracy']:.4f}, F1: {metrics['f1_score']:.4f}")
            except Exception as e:
                logger.error(f"Error evaluating {model_name}: {e}")

        return results

    def predict(self, model_name: str, X: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """Make predictions with a specific model"""
        if model_name not in self.models:
            raise ValueError(f"Model '{model_name}' not found")

        model = self.models[model_name]
        predictions = model.predict(X)
        probabilities = model.predict_proba(X)

        return predictions, probabilities

    def ensemble_predict(self, X: np.ndarray, voting: str = 'soft') -> Tuple[np.ndarray, np.ndarray]:
        """
        Ensemble prediction from all trained models

        Args:
            X: Features
            voting: 'soft' (average probabilities) or 'hard' (majority vote)

        Returns:
            predictions, averaged_probabilities
        """
        trained_models = [m for m in self.models.values() if m.is_trained]

        if not trained_models:
            raise RuntimeError("No trained models available for ensemble")

        if voting == 'soft':
            # Average probabilities
            all_probas = []
            for model in trained_models:
                probas = model.predict_proba(X)
                all_probas.append(probas)

            avg_probas = np.mean(all_probas, axis=0)
            predictions = trained_models[0].classes_[np.argmax(avg_probas, axis=1)]

            return predictions, avg_probas

        else:  # hard voting
            # Majority vote
            all_preds = []
            for model in trained_models:
                preds = model.predict(X)
                all_preds.append(preds)

            from scipy.stats import mode
            predictions, _ = mode(all_preds, axis=0)
            predictions = predictions.flatten()

            # Get average probabilities anyway
            all_probas = [m.predict_proba(X) for m in trained_models]
            avg_probas = np.mean(all_probas, axis=0)

            return predictions, avg_probas

    def load_model(self, model_name: str, path: Optional[Path] = None):
        """Load a model from disk"""
        if path is None:
            path = self.models_dir / f"{model_name}.pkl"

        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")

        model = RandomForestModel(model_name)  # Create placeholder
        model.load(path)

        self.models[model_name] = model
        logger.info(f"Model '{model_name}' loaded from {path}")

    def load_existing_model(self, path: Path, model_name: Optional[str] = None):
        """Load an existing trained model (e.g., from Bot214)"""
        if not path.exists():
            raise FileNotFoundError(f"Model file not found: {path}")

        if model_name is None:
            model_name = path.stem

        try:
            # Try to load with joblib first
            model_data = joblib.load(path)

            # Create model wrapper
            model = RandomForestModel(model_name)
            model.model = model_data
            model.is_trained = True
            model.training_date = datetime.fromtimestamp(path.stat().st_mtime)

            self.models[model_name] = model
            logger.info(f"Existing model '{model_name}' loaded from {path}")

        except Exception as e:
            logger.error(f"Error loading model from {path}: {e}")
            raise

    def set_active_model(self, model_name: str):
        """Set the active model for predictions"""
        if model_name not in self.models:
            raise ValueError(f"Model '{model_name}' not found")

        self.active_model_name = model_name
        logger.info(f"Active model set to: {model_name}")

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about all models"""
        info = {}

        for model_name, model in self.models.items():
            info[model_name] = {
                'type': model.model_type,
                'is_trained': model.is_trained,
                'training_date': model.training_date.isoformat() if model.training_date else None,
                'classes': model.classes_,
                'performance': model.performance_metrics
            }

        return info


# Global model manager instance
model_manager = ModelManager(models_dir=str(Path(settings.log_file).parent.parent / "models"))
