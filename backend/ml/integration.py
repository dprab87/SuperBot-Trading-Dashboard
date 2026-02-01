"""
ML Integration with Trading Strategies
Provides ML predictions to enhance strategy signals
"""
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional, Tuple
import logging

from .model_manager import ModelManager
from .feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)


class MLPredictor:
    """
    ML integration for trading strategies

    Provides probability predictions and confidence scores
    """

    def __init__(self, config):
        """
        Args:
            config: Configuration object with ML settings
        """
        self.config = config
        self.model_manager = ModelManager("models")
        self.feature_engineer = FeatureEngineer()

        # Load existing trained models
        self._load_existing_models()

    def _load_existing_models(self):
        """Load pre-trained models from previous bots"""
        # FIX: Use relative paths from config instead of hardcoded absolute paths
        base_path = Path(self.config.ml_models_path) if hasattr(self.config, 'ml_models_path') else Path("models")

        # Check for trained models in project directory
        trained_model_paths = [
            base_path / "trained_model.joblib",
            base_path / "model_BTCUSDT.pkl",
            base_path / "model_ETHUSDT.pkl",
        ]

        for model_path in trained_model_paths:
            if model_path.exists():
                try:
                    # Extract symbol from filename if present
                    if "BTCUSDT" in str(model_path):
                        model_name = "BTC_model"
                    elif "ETHUSDT" in str(model_path):
                        model_name = "ETH_model"
                    else:
                        model_name = "general_model"

                    self.model_manager.load_existing_model(model_path, model_name)
                    logger.info(f"Loaded existing model: {model_name} from {model_path}")
                except Exception as e:
                    logger.error(f"Failed to load model from {model_path}: {e}")

    def get_prediction(
        self,
        symbol: str,
        data: pd.DataFrame,
        side: str
    ) -> Dict:
        """
        Get ML prediction for a trading signal

        Args:
            symbol: Trading symbol
            data: OHLCV DataFrame
            side: 'long' or 'short'

        Returns:
            Dict with prediction results:
            {
                'probability': float (0-1),
                'confidence': float (0-100),
                'should_trade': bool,
                'suggested_size': float (0-1),
                'feature_importance': dict
            }
        """
        try:
            # Extract features
            features_df = self.feature_engineer.extract_features(data)

            if len(features_df) == 0:
                return self._default_prediction()

            # Get latest features
            X = features_df[self.feature_engineer.feature_names].iloc[-1:].values

            # Get predictions from ensemble
            if len(self.model_manager.models) == 0:
                logger.warning("No trained models available. Using default prediction.")
                return self._default_prediction()

            # Ensemble prediction
            probabilities = self.model_manager.ensemble_predict(X, voting='soft')

            # For binary classification: probability of success
            prob_success = probabilities[0][1] if len(probabilities[0]) > 1 else probabilities[0][0]

            # Calculate confidence (0-100)
            confidence = self._calculate_confidence(prob_success, features_df)

            # Determine if should trade (based on threshold)
            min_confidence = self.config.ml_min_confidence if hasattr(self.config, 'ml_min_confidence') else 0.60
            should_trade = confidence >= (min_confidence * 100)

            # Suggest position size (higher confidence = larger size)
            suggested_size = self._calculate_position_size(confidence)

            return {
                'probability': float(prob_success),
                'confidence': float(confidence),
                'should_trade': bool(should_trade),
                'suggested_size': float(suggested_size),
                'model_count': len(self.model_manager.models)
            }

        except Exception as e:
            logger.error(f"ML prediction failed: {e}", exc_info=True)
            return self._default_prediction()

    def _calculate_confidence(
        self,
        probability: float,
        features_df: pd.DataFrame
    ) -> float:
        """
        Calculate confidence score (0-100) based on probability and market conditions

        Args:
            probability: Model probability (0-1)
            features_df: DataFrame with extracted features

        Returns:
            Confidence score (0-100)
        """
        # Base confidence from probability
        # Map 0.5-1.0 to 0-100 (probabilities below 0.5 are not actionable)
        if probability < 0.5:
            base_confidence = 0
        else:
            base_confidence = (probability - 0.5) * 200  # Scale 0.5-1.0 to 0-100

        # Adjust for market conditions
        latest = features_df.iloc[-1]

        # Higher confidence with:
        # - Strong volume
        # - Low volatility (more predictable)
        # - Strong trend
        # - RSI not overbought/oversold

        adjustments = 0

        # Volume check
        if 'volume_ma_ratio' in latest:
            if latest['volume_ma_ratio'] > 1.5:
                adjustments += 5  # Good volume

        # Volatility check
        if 'volatility_20' in latest:
            if latest['volatility_20'] < 0.02:
                adjustments += 5  # Low volatility

        # Trend strength
        if 'adx' in latest:
            if latest['adx'] > 25:
                adjustments += 5  # Strong trend

        # RSI check
        if 'rsi_14' in latest:
            rsi = latest['rsi_14']
            if 40 <= rsi <= 60:
                adjustments += 5  # Neutral RSI (good for entry)
            elif rsi < 30 or rsi > 70:
                adjustments -= 10  # Extreme RSI (risky)

        # CVD divergence (strong signal)
        if 'bullish_divergence' in latest and latest['bullish_divergence'] == 1:
            adjustments += 10
        if 'bearish_divergence' in latest and latest['bearish_divergence'] == 1:
            adjustments += 10

        # Volume explosion
        if 'volume_explosion' in latest and latest['volume_explosion'] == 1:
            adjustments += 5

        confidence = base_confidence + adjustments

        # Clamp to 0-100
        confidence = max(0, min(100, confidence))

        return confidence

    def _calculate_position_size(self, confidence: float) -> float:
        """
        Calculate suggested position size based on confidence

        Args:
            confidence: Confidence score (0-100)

        Returns:
            Position size multiplier (0-1)
        """
        # Linear scaling: 60% confidence = 0.5x, 100% confidence = 1.0x
        if confidence < 60:
            return 0
        else:
            return (confidence - 60) / 40 * 0.5 + 0.5

    def _default_prediction(self) -> Dict:
        """Return default prediction when ML fails"""
        return {
            'probability': 0.5,
            'confidence': 0.0,
            'should_trade': False,
            'suggested_size': 0.0,
            'model_count': 0
        }

    def train_model_for_symbol(
        self,
        symbol: str,
        data: pd.DataFrame,
        side: str = 'long'
    ) -> Dict:
        """
        Train a new model for a specific symbol

        Args:
            symbol: Trading symbol
            data: Historical OHLCV data (must have sufficient history)
            side: 'long' or 'short'

        Returns:
            Dict with training results
        """
        try:
            from .labeling import TripleBarrierLabeler

            logger.info(f"Training model for {symbol}...")

            # Extract features
            features_df = self.feature_engineer.extract_features(data)

            # Generate labels
            labeler = TripleBarrierLabeler(
                profit_target_pct=self.config.ml_profit_target if hasattr(self.config, 'ml_profit_target') else 5.0,
                stop_loss_pct=self.config.ml_stop_loss if hasattr(self.config, 'ml_stop_loss') else 2.0,
                time_limit_bars=self.config.ml_time_limit if hasattr(self.config, 'ml_time_limit') else 100
            )

            labeled_df = labeler.generate_labels(features_df, side=side)

            # Balance samples
            balanced_df = labeler.get_balanced_samples(labeled_df)

            # Filter overlapping
            filtered_df = labeler.filter_overlapping_events(balanced_df)

            if len(filtered_df) < 100:
                logger.warning(f"Insufficient samples for training: {len(filtered_df)}")
                return {'success': False, 'reason': 'insufficient_data'}

            # Prepare training data
            X = filtered_df[self.feature_engineer.feature_names].values
            y = filtered_df['label'].values

            # Train model
            model_name = f"{symbol}_{side}_model"
            metrics = self.model_manager.train_model(
                model_name=model_name,
                model_type='random_forest',
                X=X,
                y=y,
                save_path=Path(f"backend/ml/trained_models/{model_name}.pkl")
            )

            logger.info(f"Model trained successfully for {symbol}: {metrics}")

            return {
                'success': True,
                'model_name': model_name,
                'metrics': metrics,
                'samples': len(filtered_df)
            }

        except Exception as e:
            logger.error(f"Model training failed for {symbol}: {e}", exc_info=True)
            return {'success': False, 'reason': str(e)}

    def get_model_performance(self) -> Dict:
        """Get performance metrics for all loaded models"""
        return {
            'model_count': len(self.model_manager.models),
            'models': list(self.model_manager.models.keys())
        }
