"""
Fibonacci + Channel Strategy (Bot214 Logic)
Detects parallel channels + Fibonacci confluences + liquidity grabs
"""

from datetime import datetime
from typing import Optional, Dict, List, Tuple
import pandas as pd
import numpy as np
import talib
import logging

from .base import BaseStrategy, Signal

logger = logging.getLogger(__name__)


class FibChannelStrategy(BaseStrategy):
    """
    Fibonacci + Channel Strategy

    Combines parallel channel detection, Fibonacci retracements,
    and liquidity grab detection for high-probability entries.
    Based on Bot214 production logic.
    """

    def __init__(self, config: Dict, ml_predictor=None):
        super().__init__("Fibonacci + Channel", config)

        # Strategy parameters
        self.quality_min = config.get('fib_channel_quality_min', 0.25)
        self.max_slope_deg = config.get('fib_channel_max_slope_deg', 6.0)
        self.max_atr_ratio = config.get('fib_channel_max_atr_ratio', 0.35)
        self.require_liquidity_grab = config.get('fib_require_liquidity_grab', True)

        # ML integration
        self.ml_predictor = ml_predictor
        self.use_ml = config.get('use_ml', True) and ml_predictor is not None

        # Fibonacci levels
        self.fib_levels = [0.236, 0.382, 0.5, 0.618, 0.786]

    async def scan(
        self,
        symbol: str,
        timeframe: str,
        data: pd.DataFrame
    ) -> Optional[Signal]:
        """Scan for Fibonacci + Channel signals"""

        if len(data) < 200:
            return None

        # Calculate indicators
        data = self._add_indicators(data)

        # Detect parallel channels
        channels = self.detect_channels(data)

        if not channels:
            return None

        # Get best channel
        best_channel = self._get_best_channel(channels, data)

        if not best_channel:
            return None

        # Calculate Fibonacci levels
        fib_levels = self._calculate_fibonacci_levels(data)

        # Detect liquidity grabs
        liquidity_grabs = self._detect_liquidity_grabs(data)

        # Check for confluence
        current_price = float(data['close'].iloc[-1])

        # Determine signal side
        side = self._determine_signal_side(
            best_channel, fib_levels, liquidity_grabs, current_price, data
        )

        if not side:
            return None

        # Calculate confidence
        confidence = self.calculate_confidence(
            data,
            side=side,
            channel=best_channel,
            fib_levels=fib_levels,
            liquidity_grabs=liquidity_grabs,
            symbol=symbol
        )

        if confidence < self.min_confidence:
            return None

        # Calculate entry and targets
        atr_value = float(data['atr'].iloc[-1])

        stop_loss = self.calculate_stop_loss(
            current_price, side, atr_value, multiplier=1.5
        )

        tps = self.calculate_take_profits(
            current_price, stop_loss, side, ratios=[2.0, 3.5, 5.5]
        )

        # Component scores
        component_scores = {
            'channel_quality': best_channel['quality'],
            'fib_confluence': self._calculate_fib_confluence(current_price, fib_levels),
            'liquidity_score': len(liquidity_grabs),
            'rsi': float(data['rsi'].iloc[-1])
        }

        # Patterns detected
        patterns = ['parallel_channel', f'fib_level_{self._nearest_fib_level(current_price, fib_levels)}']
        if liquidity_grabs:
            patterns.append(f'liquidity_grabs_{len(liquidity_grabs)}')

        return Signal(
            timestamp=datetime.utcnow(),
            symbol=symbol,
            side=side,
            strategy=self.name,
            confidence=confidence,
            entry_price=current_price,
            stop_loss=stop_loss,
            take_profit_1=tps[0],
            take_profit_2=tps[1],
            take_profit_3=tps[2],
            component_scores=component_scores,
            patterns=patterns,
            metadata={
                'timeframe': timeframe,
                'channel_slope': best_channel['slope'],
                'channel_width': best_channel['width'],
                'atr': atr_value
            }
        )

    def _add_indicators(self, data: pd.DataFrame) -> pd.DataFrame:
        """Add technical indicators to data"""
        df = data.copy()

        # RSI
        df['rsi'] = talib.RSI(df['close'].values, timeperiod=14)

        # ATR
        df['atr'] = talib.ATR(
            df['high'].values,
            df['low'].values,
            df['close'].values,
            timeperiod=14
        )

        # Moving averages
        df['ema_20'] = talib.EMA(df['close'].values, timeperiod=20)
        df['ema_50'] = talib.EMA(df['close'].values, timeperiod=50)
        df['ema_200'] = talib.EMA(df['close'].values, timeperiod=200)

        # Bollinger Bands
        df['bb_upper'], df['bb_middle'], df['bb_lower'] = talib.BBANDS(df['close'].values)

        # Volume
        df['volume_ma'] = df['volume'].rolling(20).mean()
        df['volume_ratio'] = df['volume'] / df['volume_ma']

        return df

    def detect_channels(self, data: pd.DataFrame, lookback: int = 100) -> List[Dict]:
        """
        Detect parallel channels using regression

        Returns list of channels with quality scores
        """
        channels = []

        if len(data) < lookback:
            return channels

        recent_data = data.iloc[-lookback:]

        # Find swing highs and lows
        highs = self._find_swing_highs(recent_data)
        lows = self._find_swing_lows(recent_data)

        if len(highs) < 3 or len(lows) < 3:
            return channels

        # Fit channels to highs and lows
        high_channel = self._fit_channel(highs, 'upper')
        low_channel = self._fit_channel(lows, 'lower')

        if high_channel and low_channel:
            # Check if channels are parallel
            slope_diff = abs(high_channel['slope'] - low_channel['slope'])

            if slope_diff < 0.001:  # Nearly parallel
                channel = {
                    'upper_slope': high_channel['slope'],
                    'upper_intercept': high_channel['intercept'],
                    'lower_slope': low_channel['slope'],
                    'lower_intercept': low_channel['intercept'],
                    'slope': (high_channel['slope'] + low_channel['slope']) / 2,
                    'width': high_channel['intercept'] - low_channel['intercept'],
                    'quality': min(high_channel['quality'], low_channel['quality']),
                    'slope_deg': np.degrees(np.arctan(high_channel['slope']))
                }

                # Validate channel
                if self._validate_channel(channel, recent_data):
                    channels.append(channel)

        return channels

    def _find_swing_highs(self, data: pd.DataFrame, order: int = 5) -> List[Tuple]:
        """Find swing high points"""
        highs = []

        for i in range(order, len(data) - order):
            if data['high'].iloc[i] == data['high'].iloc[i-order:i+order+1].max():
                highs.append((i, data['high'].iloc[i]))

        return highs

    def _find_swing_lows(self, data: pd.DataFrame, order: int = 5) -> List[Tuple]:
        """Find swing low points"""
        lows = []

        for i in range(order, len(data) - order):
            if data['low'].iloc[i] == data['low'].iloc[i-order:i+order+1].min():
                lows.append((i, data['low'].iloc[i]))

        return lows

    def _fit_channel(self, points: List[Tuple], side: str) -> Optional[Dict]:
        """Fit a trend line to swing points"""
        if len(points) < 3:
            return None

        x = np.array([p[0] for p in points])
        y = np.array([p[1] for p in points])

        # Linear regression
        coeffs = np.polyfit(x, y, 1)
        slope, intercept = coeffs

        # Calculate quality (R-squared)
        y_pred = slope * x + intercept
        ss_res = np.sum((y - y_pred) ** 2)
        ss_tot = np.sum((y - y.mean()) ** 2)
        r_squared = 1 - (ss_res / ss_tot) if ss_tot != 0 else 0

        return {
            'slope': slope,
            'intercept': intercept,
            'quality': r_squared,
            'side': side
        }

    def _validate_channel(self, channel: Dict, data: pd.DataFrame) -> bool:
        """Validate channel meets quality criteria"""
        # Check quality
        if channel['quality'] < self.quality_min:
            return False

        # Check slope (not too steep)
        if abs(channel['slope_deg']) > self.max_slope_deg:
            return False

        # Check width relative to ATR
        avg_atr = data['atr'].mean()
        avg_price = data['close'].mean()

        width_ratio = channel['width'] / avg_price

        if width_ratio > self.max_atr_ratio:
            return False

        return True

    def _get_best_channel(self, channels: List[Dict], data: pd.DataFrame) -> Optional[Dict]:
        """Get channel with highest quality score"""
        if not channels:
            return None

        return max(channels, key=lambda c: c['quality'])

    def _calculate_fibonacci_levels(self, data: pd.DataFrame, lookback: int = 50) -> Dict:
        """Calculate Fibonacci retracement levels from recent swing"""
        recent_high = data['high'].iloc[-lookback:].max()
        recent_low = data['low'].iloc[-lookback:].min()

        fib_range = recent_high - recent_low

        levels = {}
        for level in self.fib_levels:
            levels[level] = recent_high - (fib_range * level)

        levels['high'] = recent_high
        levels['low'] = recent_low

        return levels

    def _detect_liquidity_grabs(self, data: pd.DataFrame, lookback: int = 20) -> List[Dict]:
        """
        Detect liquidity grab patterns (stop hunts)

        Liquidity grab conditions:
        1. Price breaks swing high/low
        2. Large wick (rejection)
        3. High volume
        4. Quick reversal
        5. RSI extreme
        6. Beyond Bollinger Band
        """
        grabs = []

        if len(data) < lookback + 5:
            return grabs

        for i in range(len(data) - lookback, len(data)):
            if i < 5:
                continue

            # Check for liquidity grab conditions
            score = 0
            grab_type = None

            # Bullish liquidity grab (stop hunt below, then reversal up)
            if (data['low'].iloc[i] < data['low'].iloc[i-lookback:i].min() and  # New low
                data['close'].iloc[i] > data['open'].iloc[i] and  # Bullish candle
                (data['open'].iloc[i] - data['low'].iloc[i]) / data['atr'].iloc[i] > 1.5):  # Large lower wick

                grab_type = 'bullish'
                score += 1

                # Check other conditions
                if data['volume'].iloc[i] > data['volume_ma'].iloc[i] * 1.5:
                    score += 1  # High volume

                if data['rsi'].iloc[i] < 30:
                    score += 1  # Oversold

                if data['low'].iloc[i] < data['bb_lower'].iloc[i]:
                    score += 1  # Below BB

                # Check reversal
                if i < len(data) - 3:
                    if data['close'].iloc[i+1] > data['close'].iloc[i]:
                        score += 1  # Reversal confirmed

                if score >= 3:
                    grabs.append({
                        'index': i,
                        'type': 'bullish',
                        'score': score,
                        'price': data['low'].iloc[i]
                    })

            # Bearish liquidity grab (stop hunt above, then reversal down)
            elif (data['high'].iloc[i] > data['high'].iloc[i-lookback:i].max() and  # New high
                  data['close'].iloc[i] < data['open'].iloc[i] and  # Bearish candle
                  (data['high'].iloc[i] - data['close'].iloc[i]) / data['atr'].iloc[i] > 1.5):  # Large upper wick

                grab_type = 'bearish'
                score += 1

                if data['volume'].iloc[i] > data['volume_ma'].iloc[i] * 1.5:
                    score += 1

                if data['rsi'].iloc[i] > 70:
                    score += 1

                if data['high'].iloc[i] > data['bb_upper'].iloc[i]:
                    score += 1

                if i < len(data) - 3:
                    if data['close'].iloc[i+1] < data['close'].iloc[i]:
                        score += 1

                if score >= 3:
                    grabs.append({
                        'index': i,
                        'type': 'bearish',
                        'score': score,
                        'price': data['high'].iloc[i]
                    })

        return grabs

    def _determine_signal_side(
        self,
        channel: Dict,
        fib_levels: Dict,
        liquidity_grabs: List[Dict],
        current_price: float,
        data: pd.DataFrame
    ) -> Optional[str]:
        """Determine if LONG or SHORT signal"""

        # Check position relative to channel
        latest_idx = len(data) - 1
        upper_level = channel['upper_slope'] * latest_idx + channel['upper_intercept']
        lower_level = channel['lower_slope'] * latest_idx + channel['lower_intercept']
        mid_level = (upper_level + lower_level) / 2

        # Check for recent liquidity grabs
        recent_grabs = [g for g in liquidity_grabs if g['index'] >= len(data) - 10]

        # LONG: Price near lower channel + bullish liquidity grab + Fib support
        if current_price < mid_level:
            # Near lower channel
            distance_to_lower = abs(current_price - lower_level) / current_price

            if distance_to_lower < 0.01:  # Within 1% of lower channel
                # Check for bullish liquidity grab
                bullish_grabs = [g for g in recent_grabs if g['type'] == 'bullish']

                # Check if near Fibonacci level
                near_fib = self._is_near_fibonacci(current_price, fib_levels, tolerance=0.005)

                if (bullish_grabs or not self.require_liquidity_grab) and near_fib:
                    return 'long'

        # SHORT: Price near upper channel + bearish liquidity grab + Fib resistance
        elif current_price > mid_level:
            distance_to_upper = abs(current_price - upper_level) / current_price

            if distance_to_upper < 0.01:
                bearish_grabs = [g for g in recent_grabs if g['type'] == 'bearish']
                near_fib = self._is_near_fibonacci(current_price, fib_levels, tolerance=0.005)

                if (bearish_grabs or not self.require_liquidity_grab) and near_fib:
                    return 'short'

        return None

    def _is_near_fibonacci(self, price: float, fib_levels: Dict, tolerance: float = 0.005) -> bool:
        """Check if price is near a Fibonacci level"""
        for level, fib_price in fib_levels.items():
            if level in ['high', 'low']:
                continue

            distance = abs(price - fib_price) / price

            if distance < tolerance:
                return True

        return False

    def _calculate_fib_confluence(self, price: float, fib_levels: Dict) -> float:
        """Calculate how close price is to nearest Fib level (0-1 score)"""
        min_distance = float('inf')

        for level, fib_price in fib_levels.items():
            if level in ['high', 'low']:
                continue

            distance = abs(price - fib_price) / price
            min_distance = min(min_distance, distance)

        # Convert distance to score (closer = higher score)
        score = max(0, 1 - (min_distance / 0.01))  # 1% distance = 0 score

        return score

    def _nearest_fib_level(self, price: float, fib_levels: Dict) -> str:
        """Get nearest Fibonacci level"""
        min_distance = float('inf')
        nearest = 'none'

        for level, fib_price in fib_levels.items():
            if level in ['high', 'low']:
                continue

            distance = abs(price - fib_price)

            if distance < min_distance:
                min_distance = distance
                nearest = f"{level:.3f}"

        return nearest

    def calculate_confidence(
        self,
        data: pd.DataFrame,
        side: str = 'long',
        **kwargs
    ) -> float:
        """
        Calculate confidence score

        Components:
        - Channel quality: 25%
        - Fibonacci confluence: 20%
        - Liquidity grab: 20%
        - RSI: 10%
        - Volume: 10%
        - Trend: 10%
        - ML: 5% (if enabled)
        """
        if self.use_ml:
            weights = [0.25, 0.20, 0.20, 0.10, 0.10, 0.10, 0.05]
        else:
            weights = [0.25, 0.20, 0.20, 0.12, 0.12, 0.11]

        scores = []

        # Channel quality
        channel = kwargs.get('channel', {})
        scores.append(channel.get('quality', 0))

        # Fibonacci confluence
        fib_levels = kwargs.get('fib_levels', {})
        current_price = float(data['close'].iloc[-1])
        fib_score = self._calculate_fib_confluence(current_price, fib_levels)
        scores.append(fib_score)

        # Liquidity grab score
        liquidity_grabs = kwargs.get('liquidity_grabs', [])
        recent_grabs = [g for g in liquidity_grabs if g['index'] >= len(data) - 10]
        matching_grabs = [g for g in recent_grabs if g['type'] == ('bullish' if side == 'long' else 'bearish')]
        liquidity_score = min(len(matching_grabs) / 2.0, 1.0)
        scores.append(liquidity_score)

        # RSI score
        rsi = float(data['rsi'].iloc[-1])
        if side == 'long':
            rsi_score = (40 - rsi) / 40 if rsi < 40 else 0.5
        else:
            rsi_score = (rsi - 60) / 40 if rsi > 60 else 0.5
        rsi_score = max(min(rsi_score, 1.0), 0.0)
        scores.append(rsi_score)

        # Volume score
        volume_ratio = float(data['volume_ratio'].iloc[-1])
        volume_score = min(volume_ratio / 2.0, 1.0)
        scores.append(volume_score)

        # Trend score
        ema_20 = data['ema_20'].iloc[-1]
        ema_50 = data['ema_50'].iloc[-1]

        if side == 'long':
            trend_score = 1.0 if ema_20 > ema_50 else 0.5
        else:
            trend_score = 1.0 if ema_20 < ema_50 else 0.5

        scores.append(trend_score)

        # ML score (if enabled)
        if self.use_ml:
            try:
                symbol = kwargs.get('symbol', 'UNKNOWN')
                ml_result = self.ml_predictor.get_prediction(symbol, data, side)
                ml_score = ml_result['confidence'] / 100.0
                scores.append(ml_score)
                logger.info(f"ML prediction for {symbol}: {ml_result['confidence']:.1f}% confidence")
            except Exception as e:
                logger.warning(f"ML prediction failed: {e}")
                scores.append(0.5)

        # Weighted average
        confidence = sum(s * w for s, w in zip(scores, weights))

        return min(confidence, 1.0)
