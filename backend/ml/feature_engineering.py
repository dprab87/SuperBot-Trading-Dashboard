"""
Feature Engineering for ML Models
Extracts technical indicators and patterns from OHLCV data
"""
import pandas as pd
import numpy as np
from typing import Optional
import talib


class FeatureEngineer:
    """Extract features from OHLCV data for ML models"""

    def __init__(self):
        self.feature_names = []

    def extract_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """
        Extract all features from OHLCV data

        Args:
            data: DataFrame with columns [open, high, low, close, volume]

        Returns:
            DataFrame with all features
        """
        df = data.copy()

        # Price features
        df = self._add_price_features(df)

        # Volume features
        df = self._add_volume_features(df)

        # Momentum indicators
        df = self._add_momentum_features(df)

        # Trend indicators
        df = self._add_trend_features(df)

        # Volatility indicators
        df = self._add_volatility_features(df)

        # CVD features
        df = self._add_cvd_features(df)

        # Pattern features
        df = self._add_pattern_features(df)

        # Fibonacci features
        df = self._add_fibonacci_features(df)

        # Drop rows with NaN (from indicator calculations)
        df = df.dropna()

        # Store feature names
        self.feature_names = [col for col in df.columns if col not in ['open', 'high', 'low', 'close', 'volume', 'timestamp']]

        return df

    def _add_price_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add price-based features"""
        # Returns
        df['returns'] = df['close'].pct_change()
        df['log_returns'] = np.log(df['close'] / df['close'].shift(1))

        # Price ranges
        df['range'] = df['high'] - df['low']
        df['range_pct'] = df['range'] / df['close']

        # Body and wick
        df['body'] = abs(df['close'] - df['open'])
        df['body_pct'] = df['body'] / df['close']
        df['upper_wick'] = df['high'] - df[['open', 'close']].max(axis=1)
        df['lower_wick'] = df[['open', 'close']].min(axis=1) - df['low']

        # Price position in range
        df['close_position'] = (df['close'] - df['low']) / (df['high'] - df['low'])

        return df

    def _add_volume_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volume-based features"""
        # Volume changes
        df['volume_change'] = df['volume'].pct_change()
        df['volume_ma_ratio'] = df['volume'] / df['volume'].rolling(20).mean()

        # Volume profile
        df['buy_volume'] = df['volume'] * ((df['close'] - df['low']) / (df['high'] - df['low']))
        df['sell_volume'] = df['volume'] * ((df['high'] - df['close']) / (df['high'] - df['low']))
        df['volume_delta'] = df['buy_volume'] - df['sell_volume']

        # Volume weighted price
        df['vwap'] = (df['volume'] * (df['high'] + df['low'] + df['close']) / 3).cumsum() / df['volume'].cumsum()
        df['vwap_distance'] = (df['close'] - df['vwap']) / df['vwap']

        return df

    def _add_momentum_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add momentum indicators"""
        # RSI
        df['rsi_14'] = talib.RSI(df['close'], timeperiod=14)
        df['rsi_7'] = talib.RSI(df['close'], timeperiod=7)
        df['rsi_21'] = talib.RSI(df['close'], timeperiod=21)

        # Stochastic
        df['stoch_k'], df['stoch_d'] = talib.STOCH(df['high'], df['low'], df['close'])

        # MACD
        df['macd'], df['macd_signal'], df['macd_hist'] = talib.MACD(df['close'])

        # Williams %R
        df['willr'] = talib.WILLR(df['high'], df['low'], df['close'])

        # CCI
        df['cci'] = talib.CCI(df['high'], df['low'], df['close'])

        # Rate of Change
        df['roc'] = talib.ROC(df['close'], timeperiod=10)

        return df

    def _add_trend_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add trend indicators"""
        # Moving averages
        for period in [5, 10, 20, 50, 100, 200]:
            df[f'sma_{period}'] = talib.SMA(df['close'], timeperiod=period)
            df[f'ema_{period}'] = talib.EMA(df['close'], timeperiod=period)

        # MA distances
        df['price_sma20_dist'] = (df['close'] - df['sma_20']) / df['sma_20']
        df['price_ema20_dist'] = (df['close'] - df['ema_20']) / df['ema_20']

        # MA crossovers
        df['sma_5_20_cross'] = np.where(df['sma_5'] > df['sma_20'], 1, -1)
        df['ema_5_20_cross'] = np.where(df['ema_5'] > df['ema_20'], 1, -1)

        # ADX
        df['adx'] = talib.ADX(df['high'], df['low'], df['close'])
        df['plus_di'] = talib.PLUS_DI(df['high'], df['low'], df['close'])
        df['minus_di'] = talib.MINUS_DI(df['high'], df['low'], df['close'])

        # Parabolic SAR
        df['sar'] = talib.SAR(df['high'], df['low'])
        df['sar_signal'] = np.where(df['close'] > df['sar'], 1, -1)

        return df

    def _add_volatility_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add volatility indicators"""
        # Bollinger Bands
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(df['close'])
        df['bb_width'] = (df['bb_upper'] - df['bb_lower']) / df['bb_middle']
        df['bb_position'] = (df['close'] - df['bb_lower']) / (df['bb_upper'] - df['bb_lower'])

        # ATR
        df['atr'] = talib.ATR(df['high'], df['low'], df['close'])
        df['atr_pct'] = df['atr'] / df['close']

        # Historical volatility
        df['volatility_20'] = df['returns'].rolling(20).std()
        df['volatility_50'] = df['returns'].rolling(50).std()

        # Keltner Channels
        ema20 = df['ema_20']
        atr = df['atr']
        df['keltner_upper'] = ema20 + (2 * atr)
        df['keltner_lower'] = ema20 - (2 * atr)
        df['keltner_position'] = (df['close'] - df['keltner_lower']) / (df['keltner_upper'] - df['keltner_lower'])

        return df

    def _add_cvd_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add CVD (Cumulative Volume Delta) features"""
        # CVD calculation (same as Bot212)
        buy_volume = df['volume'] * ((df['close'] - df['low']) / (df['high'] - df['low']))
        sell_volume = df['volume'] * ((df['high'] - df['close']) / (df['high'] - df['low']))
        delta = buy_volume - sell_volume

        df['cvd'] = np.cumsum(delta)
        df['cvd_ma'] = df['cvd'].rolling(20).mean()
        df['cvd_std'] = df['cvd'].rolling(20).std()

        # CVD divergence detection
        df['price_high'] = df['high'].rolling(14).max()
        df['price_low'] = df['low'].rolling(14).min()
        df['cvd_high'] = df['cvd'].rolling(14).max()
        df['cvd_low'] = df['cvd'].rolling(14).min()

        # Bullish divergence: price makes lower low, CVD makes higher low
        df['bullish_divergence'] = np.where(
            (df['price_low'] < df['price_low'].shift(1)) &
            (df['cvd_low'] > df['cvd_low'].shift(1)),
            1, 0
        )

        # Bearish divergence: price makes higher high, CVD makes lower high
        df['bearish_divergence'] = np.where(
            (df['price_high'] > df['price_high'].shift(1)) &
            (df['cvd_high'] < df['cvd_high'].shift(1)),
            1, 0
        )

        # Volume explosion
        df['volume_explosion'] = np.where(df['volume'] > df['volume'].rolling(20).mean() * 3, 1, 0)

        return df

    def _add_pattern_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add candlestick pattern features"""
        # Doji
        df['doji'] = talib.CDLDOJI(df['open'], df['high'], df['low'], df['close'])

        # Hammer
        df['hammer'] = talib.CDLHAMMER(df['open'], df['high'], df['low'], df['close'])

        # Engulfing
        df['engulfing'] = talib.CDLENGULFING(df['open'], df['high'], df['low'], df['close'])

        # Morning/Evening Star
        df['morning_star'] = talib.CDLMORNINGSTAR(df['open'], df['high'], df['low'], df['close'])
        df['evening_star'] = talib.CDLEVENINGSTAR(df['open'], df['high'], df['low'], df['close'])

        # Three White Soldiers / Black Crows
        df['three_white_soldiers'] = talib.CDL3WHITESOLDIERS(df['open'], df['high'], df['low'], df['close'])
        df['three_black_crows'] = talib.CDL3BLACKCROWS(df['open'], df['high'], df['low'], df['close'])

        return df

    def _add_fibonacci_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Add Fibonacci-based features"""
        # Find swing highs and lows
        df['swing_high'] = df['high'].rolling(5, center=True).max() == df['high']
        df['swing_low'] = df['low'].rolling(5, center=True).min() == df['low']

        # Calculate Fibonacci levels from recent swing
        lookback = 50
        recent_high = df['high'].rolling(lookback).max()
        recent_low = df['low'].rolling(lookback).min()
        fib_range = recent_high - recent_low

        # Fibonacci retracement levels
        fib_levels = [0.236, 0.382, 0.5, 0.618, 0.786]
        for level in fib_levels:
            df[f'fib_{int(level*1000)}'] = recent_high - (fib_range * level)
            # Distance to Fibonacci level
            df[f'fib_{int(level*1000)}_dist'] = abs(df['close'] - df[f'fib_{int(level*1000)}']) / df['close']

        # Check if price is near Fibonacci level (within 0.5%)
        df['near_fib'] = 0
        for level in fib_levels:
            df['near_fib'] = np.where(df[f'fib_{int(level*1000)}_dist'] < 0.005, 1, df['near_fib'])

        return df

    def get_feature_matrix(self, data: pd.DataFrame) -> np.ndarray:
        """
        Get feature matrix for ML model

        Args:
            data: DataFrame with extracted features

        Returns:
            numpy array with features only
        """
        if not self.feature_names:
            raise ValueError("Features not extracted yet. Call extract_features() first.")

        return data[self.feature_names].values

    def get_feature_names(self) -> list:
        """Get list of feature names"""
        return self.feature_names.copy()
