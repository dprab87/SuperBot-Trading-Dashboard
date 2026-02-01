"""
CVD Divergence Strategy (Bot212 Logic)
Detects cumulative volume delta divergences for bottom/top detection
"""

from datetime import datetime
from typing import Optional, Dict, List, Tuple
import pandas as pd
import numpy as np
import talib
import logging

from .base import BaseStrategy, Signal

logger = logging.getLogger(__name__)


class CVDStrategy(BaseStrategy):
    """
    CVD Divergence Strategy

    Detects bullish/bearish divergences between price and cumulative volume delta
    Based on Bot212 production logic with 80% confidence threshold
    """

    def __init__(self, config: Dict, ml_predictor=None):
        super().__init__("CVD Divergence", config)

        # CVD parameters
        self.divergence_lookback = config.get('divergence_lookback', 20)
        self.min_divergences = config.get('min_divergences', 3)
        self.volume_threshold = config.get('volume_threshold', 3.0)
        self.decorrelation_threshold = config.get('decorrelation_threshold', 0.70)

        # ML integration
        self.ml_predictor = ml_predictor
        self.use_ml = config.get('use_ml', True) and ml_predictor is not None

    async def scan(
        self,
        symbol: str,
        timeframe: str,
        data: pd.DataFrame
    ) -> Optional[Signal]:
        """Scan for CVD divergence signals"""

        if len(data) < 100:
            return None

        # Calculate CVD
        cvd = self.calculate_cvd(data)
        data['cvd'] = cvd

        # Calculate indicators
        data['rsi'] = talib.RSI(data['close'].values, timeperiod=14)
        data['atr'] = talib.ATR(
            data['high'].values,
            data['low'].values,
            data['close'].values,
            timeperiod=14
        )

        # Calculate volume metrics
        data['volume_ma'] = data['volume'].rolling(20).mean()
        data['volume_ratio'] = data['volume'] / data['volume_ma']

        # Check for divergences (LONG)
        bullish_divs = self.detect_bullish_divergences(data)

        if bullish_divs >= self.min_divergences:
            # Calculate confidence
            confidence = self.calculate_confidence(data, side='long', symbol=symbol)

            if confidence >= self.min_confidence:
                # Calculate entry and targets
                current_price = float(data['close'].iloc[-1])
                atr_value = float(data['atr'].iloc[-1])

                stop_loss = self.calculate_stop_loss(
                    current_price, 'long', atr_value, multiplier=2.0
                )

                tps = self.calculate_take_profits(
                    current_price, stop_loss, 'long', ratios=[2.5, 4.0, 6.5]
                )

                # Component scores
                component_scores = {
                    'cvd_divergences': bullish_divs,
                    'volume_explosion': float(data['volume_ratio'].iloc[-1]),
                    'rsi_oversold': float(data['rsi'].iloc[-1]),
                }

                patterns = ['cvd_bullish_divergence']
                if data['volume_ratio'].iloc[-1] > self.volume_threshold:
                    patterns.append('volume_explosion')
                if data['rsi'].iloc[-1] < 35:
                    patterns.append('oversold')

                return Signal(
                    timestamp=datetime.utcnow(),
                    symbol=symbol,
                    side='long',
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
                        'divergence_count': int(bullish_divs),
                        'atr': atr_value
                    }
                )

        # Check for divergences (SHORT)
        bearish_divs = self.detect_bearish_divergences(data)

        if bearish_divs >= self.min_divergences:
            confidence = self.calculate_confidence(data, side='short', symbol=symbol)

            if confidence >= self.min_confidence:
                current_price = float(data['close'].iloc[-1])
                atr_value = float(data['atr'].iloc[-1])

                stop_loss = self.calculate_stop_loss(
                    current_price, 'short', atr_value, multiplier=2.0
                )

                tps = self.calculate_take_profits(
                    current_price, stop_loss, 'short', ratios=[2.5, 4.0, 6.5]
                )

                component_scores = {
                    'cvd_divergences': bearish_divs,
                    'volume_explosion': float(data['volume_ratio'].iloc[-1]),
                    'rsi_overbought': float(data['rsi'].iloc[-1]),
                }

                patterns = ['cvd_bearish_divergence']
                if data['volume_ratio'].iloc[-1] > self.volume_threshold:
                    patterns.append('volume_explosion')
                if data['rsi'].iloc[-1] > 65:
                    patterns.append('overbought')

                return Signal(
                    timestamp=datetime.utcnow(),
                    symbol=symbol,
                    side='short',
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
                        'divergence_count': int(bearish_divs),
                        'atr': atr_value
                    }
                )

        return None

    def calculate_cvd(self, data: pd.DataFrame) -> pd.Series:
        """
        Calculate Cumulative Volume Delta

        Buy Volume = V * (C - L) / (H - L)
        Sell Volume = V * (H - C) / (H - L)
        Volume Delta = Buy Volume - Sell Volume
        CVD = Cumulative Sum of Volume Delta
        """
        high = data['high'].values
        low = data['low'].values
        close = data['close'].values
        volume = data['volume'].values

        # Avoid division by zero
        range_hl = high - low
        range_hl[range_hl == 0] = 1e-10

        # Calculate buy and sell volume
        buy_volume = volume * ((close - low) / range_hl)
        sell_volume = volume * ((high - close) / range_hl)

        # Volume delta
        delta = buy_volume - sell_volume

        # Cumulative sum
        cvd = np.cumsum(delta)

        return pd.Series(cvd, index=data.index)

    def detect_bullish_divergences(self, data: pd.DataFrame) -> int:
        """
        Detect bullish divergences (price lower low, CVD higher low)
        """
        lookback = min(self.divergence_lookback, len(data) - 1)
        if lookback < 10:
            return 0

        recent_data = data.iloc[-lookback:]
        price_lows = []
        cvd_lows = []

        # Find local lows
        for i in range(2, len(recent_data) - 2):
            # Price local low
            if (recent_data['low'].iloc[i] < recent_data['low'].iloc[i-1] and
                recent_data['low'].iloc[i] < recent_data['low'].iloc[i-2] and
                recent_data['low'].iloc[i] < recent_data['low'].iloc[i+1] and
                recent_data['low'].iloc[i] < recent_data['low'].iloc[i+2]):
                price_lows.append((i, recent_data['low'].iloc[i]))

            # CVD local low
            if (recent_data['cvd'].iloc[i] < recent_data['cvd'].iloc[i-1] and
                recent_data['cvd'].iloc[i] < recent_data['cvd'].iloc[i-2] and
                recent_data['cvd'].iloc[i] < recent_data['cvd'].iloc[i+1] and
                recent_data['cvd'].iloc[i] < recent_data['cvd'].iloc[i+2]):
                cvd_lows.append((i, recent_data['cvd'].iloc[i]))

        # Check for divergences
        divergence_count = 0

        for i in range(1, len(price_lows)):
            # Price making lower low
            if price_lows[i][1] < price_lows[i-1][1]:
                # Check if CVD making higher low in similar timeframe
                for j in range(len(cvd_lows)):
                    if (cvd_lows[j][0] >= price_lows[i-1][0] - 3 and
                        cvd_lows[j][0] <= price_lows[i][0] + 3):
                        # Compare CVD values
                        for k in range(j+1, len(cvd_lows)):
                            if (cvd_lows[k][0] >= price_lows[i][0] - 3 and
                                cvd_lows[k][0] <= price_lows[i][0] + 3):
                                if cvd_lows[k][1] > cvd_lows[j][1]:
                                    divergence_count += 1
                                    break
                        break

        return divergence_count

    def detect_bearish_divergences(self, data: pd.DataFrame) -> int:
        """
        Detect bearish divergences (price higher high, CVD lower high)
        """
        lookback = min(self.divergence_lookback, len(data) - 1)
        if lookback < 10:
            return 0

        recent_data = data.iloc[-lookback:]
        price_highs = []
        cvd_highs = []

        # Find local highs
        for i in range(2, len(recent_data) - 2):
            # Price local high
            if (recent_data['high'].iloc[i] > recent_data['high'].iloc[i-1] and
                recent_data['high'].iloc[i] > recent_data['high'].iloc[i-2] and
                recent_data['high'].iloc[i] > recent_data['high'].iloc[i+1] and
                recent_data['high'].iloc[i] > recent_data['high'].iloc[i+2]):
                price_highs.append((i, recent_data['high'].iloc[i]))

            # CVD local high
            if (recent_data['cvd'].iloc[i] > recent_data['cvd'].iloc[i-1] and
                recent_data['cvd'].iloc[i] > recent_data['cvd'].iloc[i-2] and
                recent_data['cvd'].iloc[i] > recent_data['cvd'].iloc[i+1] and
                recent_data['cvd'].iloc[i] > recent_data['cvd'].iloc[i+2]):
                cvd_highs.append((i, recent_data['cvd'].iloc[i]))

        # Check for divergences
        divergence_count = 0

        for i in range(1, len(price_highs)):
            # Price making higher high
            if price_highs[i][1] > price_highs[i-1][1]:
                # Check if CVD making lower high
                for j in range(len(cvd_highs)):
                    if (cvd_highs[j][0] >= price_highs[i-1][0] - 3 and
                        cvd_highs[j][0] <= price_highs[i][0] + 3):
                        for k in range(j+1, len(cvd_highs)):
                            if (cvd_highs[k][0] >= price_highs[i][0] - 3 and
                                cvd_highs[k][0] <= price_highs[i][0] + 3):
                                if cvd_highs[k][1] < cvd_highs[j][1]:
                                    divergence_count += 1
                                    break
                        break

        return divergence_count

    def calculate_confidence(
        self,
        data: pd.DataFrame,
        side: str = 'long',
        **kwargs
    ) -> float:
        """
        Calculate confidence score based on multiple factors

        Components (weighted):
        - CVD divergence strength: 25%
        - Volume confirmation: 15%
        - RSI oversold/overbought: 15%
        - Momentum: 15%
        - Structure: 10%
        - Trend alignment: 10%
        - ML prediction: 10% (if enabled)
        """
        # Base weights (adjust if ML is not used)
        if self.use_ml:
            weights = [0.25, 0.15, 0.15, 0.15, 0.10, 0.10, 0.10]
        else:
            weights = [0.30, 0.20, 0.15, 0.15, 0.10, 0.10]

        scores = []

        # CVD divergence score
        if side == 'long':
            div_count = self.detect_bullish_divergences(data)
        else:
            div_count = self.detect_bearish_divergences(data)

        cvd_score = min(div_count / 5.0, 1.0)  # 5+ divergences = 100%
        scores.append(cvd_score)

        # Volume score
        volume_ratio = float(data['volume_ratio'].iloc[-1])
        volume_score = min(volume_ratio / self.volume_threshold, 1.0)
        scores.append(volume_score)

        # RSI score
        rsi = float(data['rsi'].iloc[-1])
        if side == 'long':
            rsi_score = (35 - rsi) / 35 if rsi < 35 else 0.5
        else:
            rsi_score = (rsi - 65) / 35 if rsi > 65 else 0.5
        rsi_score = max(min(rsi_score, 1.0), 0.0)
        scores.append(rsi_score)

        # Momentum score (CVD momentum)
        cvd_momentum = data['cvd'].diff(5).iloc[-1]
        if side == 'long':
            momentum_score = 1.0 if cvd_momentum > 0 else 0.3
        else:
            momentum_score = 1.0 if cvd_momentum < 0 else 0.3
        scores.append(momentum_score)

        # Structure score (price near support/resistance)
        low_20 = data['low'].rolling(20).min().iloc[-1]
        high_20 = data['high'].rolling(20).max().iloc[-1]
        current_price = data['close'].iloc[-1]

        if side == 'long':
            structure_score = 1.0 - ((current_price - low_20) / (high_20 - low_20))
        else:
            structure_score = (current_price - low_20) / (high_20 - low_20)

        scores.append(structure_score)

        # Trend alignment (4h trend direction)
        ema_20 = talib.EMA(data['close'].values, timeperiod=20)
        ema_50 = talib.EMA(data['close'].values, timeperiod=50)

        if side == 'long':
            trend_score = 1.0 if ema_20[-1] > ema_50[-1] else 0.5
        else:
            trend_score = 1.0 if ema_20[-1] < ema_50[-1] else 0.5

        scores.append(trend_score)

        # ML prediction score (if enabled)
        if self.use_ml:
            try:
                symbol = kwargs.get('symbol', 'UNKNOWN')
                ml_result = self.ml_predictor.get_prediction(symbol, data, side)
                ml_score = ml_result['confidence'] / 100.0  # Convert 0-100 to 0-1
                scores.append(ml_score)
                logger.info(f"ML prediction for {symbol}: {ml_result['confidence']:.1f}% confidence")
            except Exception as e:
                logger.warning(f"ML prediction failed: {e}")
                scores.append(0.5)  # Neutral score if ML fails

        # Weighted average
        confidence = sum(s * w for s, w in zip(scores, weights))

        return min(confidence, 1.0)
