"""
AI Vision Vetting System
Uses GPT-4 Vision to analyze charts and validate trading signals
"""
import base64
import io
import logging
from datetime import datetime, timedelta
from typing import Dict, Optional
from pathlib import Path
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import numpy as np
from openai import OpenAI

logger = logging.getLogger(__name__)


class VisionVetter:
    """
    AI Vision-based signal vetting

    Uses GPT-4 Vision to:
    - Analyze chart patterns
    - Validate signal quality
    - Detect confluences
    - Identify risk factors
    """

    def __init__(self, config):
        """
        Args:
            config: Configuration object with OpenAI settings
        """
        self.config = config
        self.enabled = config.ai_vision_enabled and config.openai_api_key
        self.client = OpenAI(api_key=config.openai_api_key) if self.enabled else None
        self.model = config.openai_model
        self.max_cost_per_day = config.ai_vision_max_cost_per_day
        self.cache_ttl = config.ai_vision_cache_ttl

        # Cost tracking
        self.daily_cost = 0.0
        self.last_reset = datetime.utcnow().date()

        # Cache
        self.cache = {}

    def vet_signal(
        self,
        symbol: str,
        data: pd.DataFrame,
        signal_info: Dict
    ) -> Dict:
        """
        Vet a trading signal using AI vision

        Args:
            symbol: Trading symbol
            data: OHLCV DataFrame
            signal_info: Signal details (side, entry, SL, TPs, patterns)

        Returns:
            Dict with vetting results:
            {
                'approved': bool,
                'confidence': float (0-1),
                'reasoning': str,
                'patterns_detected': list,
                'risk_factors': list,
                'suggestions': list
            }
        """
        if not self.enabled:
            return self._default_approval()

        # Check daily cost limit
        if not self._check_cost_limit():
            logger.warning("AI Vision daily cost limit reached")
            return self._default_approval()

        # Check cache
        cache_key = self._get_cache_key(symbol, signal_info)
        if cache_key in self.cache:
            cached = self.cache[cache_key]
            if datetime.utcnow().timestamp() - cached['timestamp'] < self.cache_ttl:
                logger.info(f"Using cached vision vetting for {symbol}")
                return cached['result']

        try:
            # Generate chart image
            chart_image = self._generate_chart_image(data, signal_info)

            # Analyze with GPT-4 Vision
            analysis = self._analyze_chart(chart_image, signal_info)

            # Parse and structure response
            result = self._parse_analysis(analysis)

            # Update cost
            self._update_cost(0.01)  # Approximate cost per image analysis

            # Cache result
            self.cache[cache_key] = {
                'timestamp': datetime.utcnow().timestamp(),
                'result': result
            }

            logger.info(f"AI Vision vetting for {symbol}: {result['approved']} ({result['confidence']:.0%})")

            return result

        except Exception as e:
            logger.error(f"AI Vision vetting failed: {e}", exc_info=True)
            return self._default_approval()

    def _generate_chart_image(
        self,
        data: pd.DataFrame,
        signal_info: Dict
    ) -> bytes:
        """
        Generate a chart image showing the signal

        Args:
            data: OHLCV DataFrame
            signal_info: Signal details

        Returns:
            PNG image bytes
        """
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10),
                                        gridspec_kw={'height_ratios': [3, 1]})
        fig.patch.set_facecolor('#1a1b1e')
        ax1.set_facecolor('#1a1b1e')
        ax2.set_facecolor('#1a1b1e')

        # Candlestick chart
        self._plot_candlesticks(ax1, data)

        # Add moving averages
        if 'ema_20' in data.columns:
            ax1.plot(data.index, data['ema_20'], label='EMA 20', color='#2196F3', linewidth=1.5)
        if 'ema_50' in data.columns:
            ax1.plot(data.index, data['ema_50'], label='EMA 50', color='#FF9800', linewidth=1.5)
        if 'ema_200' in data.columns:
            ax1.plot(data.index, data['ema_200'], label='EMA 200', color='#9C27B0', linewidth=1.5)

        # Mark signal entry
        entry_price = signal_info.get('entry_price', data['close'].iloc[-1])
        ax1.axhline(entry_price, color='yellow', linestyle='--', linewidth=2, label='Entry')

        # Mark stop loss and take profits
        if 'stop_loss' in signal_info:
            ax1.axhline(signal_info['stop_loss'], color='red', linestyle='--',
                       linewidth=1.5, label='Stop Loss', alpha=0.7)

        for i, tp_key in enumerate(['take_profit_1', 'take_profit_2', 'take_profit_3'], 1):
            if tp_key in signal_info:
                ax1.axhline(signal_info[tp_key], color='green', linestyle='--',
                           linewidth=1.5, label=f'TP{i}', alpha=0.7)

        # Add signal marker
        side = signal_info.get('side', 'long')
        ax1.scatter(data.index[-1], entry_price,
                   color='#26a69a' if side == 'long' else '#ef5350',
                   s=200, marker='^' if side == 'long' else 'v',
                   zorder=5, label=f'{side.upper()} Signal')

        # Add patterns as text annotations
        patterns = signal_info.get('patterns', [])
        if patterns:
            pattern_text = '\n'.join(patterns[:3])  # Show first 3 patterns
            ax1.text(0.02, 0.98, f'Patterns:\n{pattern_text}',
                    transform=ax1.transAxes, fontsize=10,
                    verticalalignment='top', color='white',
                    bbox=dict(boxstyle='round', facecolor='#2b2b43', alpha=0.8))

        # Add confidence score
        confidence = signal_info.get('confidence', 0)
        ax1.text(0.98, 0.98, f'Confidence: {confidence:.0%}',
                transform=ax1.transAxes, fontsize=12,
                verticalalignment='top', horizontalalignment='right',
                color='#26a69a' if confidence >= 0.7 else '#ef5350',
                bbox=dict(boxstyle='round', facecolor='#2b2b43', alpha=0.8))

        ax1.legend(loc='upper left', fontsize=8, facecolor='#1a1b1e', edgecolor='#2b2b43')
        ax1.tick_params(colors='white')
        ax1.set_ylabel('Price', color='white')
        ax1.grid(True, alpha=0.2, color='#2b2b43')

        # Volume chart
        colors = ['#26a69a' if close >= open_ else '#ef5350'
                 for close, open_ in zip(data['close'], data['open'])]
        ax2.bar(data.index, data['volume'], color=colors, alpha=0.6)
        ax2.tick_params(colors='white')
        ax2.set_ylabel('Volume', color='white')
        ax2.grid(True, alpha=0.2, color='#2b2b43')

        # Format x-axis
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m-%d %H:%M'))
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45, ha='right', color='white')

        plt.tight_layout()

        # Save to bytes
        buf = io.BytesIO()
        plt.savefig(buf, format='png', facecolor='#1a1b1e', dpi=100)
        buf.seek(0)
        image_bytes = buf.read()
        plt.close(fig)

        return image_bytes

    def _plot_candlesticks(self, ax, data: pd.DataFrame):
        """Plot candlesticks on the axis"""
        for idx, row in data.iterrows():
            color = '#26a69a' if row['close'] >= row['open'] else '#ef5350'

            # Body
            ax.plot([idx, idx], [row['open'], row['close']],
                   color=color, linewidth=6, solid_capstyle='round')

            # Wicks
            ax.plot([idx, idx], [row['low'], row['high']],
                   color=color, linewidth=1, alpha=0.7)

    def _analyze_chart(self, image_bytes: bytes, signal_info: Dict) -> str:
        """
        Analyze chart using GPT-4 Vision

        Args:
            image_bytes: PNG image bytes
            signal_info: Signal details for context

        Returns:
            Analysis text from GPT-4
        """
        # Encode image to base64
        image_base64 = base64.b64encode(image_bytes).decode('utf-8')

        # Construct prompt
        side = signal_info.get('side', 'long')
        strategy = signal_info.get('strategy', 'Unknown')
        confidence = signal_info.get('confidence', 0)
        patterns = signal_info.get('patterns', [])

        prompt = f"""You are an expert trading analyst. Analyze this chart and evaluate the trading signal.

**Signal Details:**
- Side: {side.upper()}
- Strategy: {strategy}
- Confidence: {confidence:.0%}
- Patterns Detected: {', '.join(patterns)}

**Your Task:**
1. Analyze the chart pattern and price action
2. Evaluate if this is a high-quality {side} setup
3. Identify any confluences that support this trade
4. Identify any risk factors or warnings
5. Provide a recommendation (APPROVE, REJECT, or CAUTIOUS)

**Output Format:**
DECISION: [APPROVE/REJECT/CAUTIOUS]
CONFIDENCE: [0-100]%
REASONING: [Your detailed reasoning]
PATTERNS: [List of patterns you see]
RISKS: [List of risk factors]
SUGGESTIONS: [Any suggestions to improve the trade]

Be critical and thorough. Only approve high-quality setups with clear confluences."""

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/png;base64,{image_base64}"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=1000,
                temperature=0.3
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"GPT-4 Vision API call failed: {e}")
            raise

    def _parse_analysis(self, analysis: str) -> Dict:
        """Parse GPT-4 Vision analysis into structured result"""
        lines = analysis.strip().split('\n')

        result = {
            'approved': False,
            'confidence': 0.5,
            'reasoning': '',
            'patterns_detected': [],
            'risk_factors': [],
            'suggestions': []
        }

        current_section = None

        for line in lines:
            line = line.strip()

            if line.startswith('DECISION:'):
                decision = line.split(':', 1)[1].strip().upper()
                result['approved'] = decision == 'APPROVE'

            elif line.startswith('CONFIDENCE:'):
                conf_str = line.split(':', 1)[1].strip().replace('%', '')
                try:
                    result['confidence'] = float(conf_str) / 100.0
                except ValueError:
                    pass

            elif line.startswith('REASONING:'):
                current_section = 'reasoning'
                result['reasoning'] = line.split(':', 1)[1].strip()

            elif line.startswith('PATTERNS:'):
                current_section = 'patterns'
                patterns_str = line.split(':', 1)[1].strip()
                if patterns_str:
                    result['patterns_detected'] = [p.strip() for p in patterns_str.split(',')]

            elif line.startswith('RISKS:'):
                current_section = 'risks'
                risks_str = line.split(':', 1)[1].strip()
                if risks_str:
                    result['risk_factors'] = [r.strip() for r in risks_str.split(',')]

            elif line.startswith('SUGGESTIONS:'):
                current_section = 'suggestions'
                sugg_str = line.split(':', 1)[1].strip()
                if sugg_str:
                    result['suggestions'] = [s.strip() for s in sugg_str.split(',')]

            elif line and current_section:
                # Continuation of previous section
                if current_section == 'reasoning':
                    result['reasoning'] += ' ' + line
                elif line.startswith('-') or line.startswith('•'):
                    item = line.lstrip('-•').strip()
                    if current_section == 'patterns':
                        result['patterns_detected'].append(item)
                    elif current_section == 'risks':
                        result['risk_factors'].append(item)
                    elif current_section == 'suggestions':
                        result['suggestions'].append(item)

        return result

    def _get_cache_key(self, symbol: str, signal_info: Dict) -> str:
        """Generate cache key for a signal"""
        side = signal_info.get('side', 'long')
        timestamp = signal_info.get('timestamp', datetime.utcnow()).timestamp()
        # Round to nearest 5 minutes for cache efficiency
        rounded_ts = int(timestamp // 300) * 300
        return f"{symbol}_{side}_{rounded_ts}"

    def _check_cost_limit(self) -> bool:
        """Check if daily cost limit is reached"""
        today = datetime.utcnow().date()

        # Reset if new day
        if today != self.last_reset:
            self.daily_cost = 0.0
            self.last_reset = today

        return self.daily_cost < self.max_cost_per_day

    def _update_cost(self, cost: float):
        """Update daily cost tracker"""
        self.daily_cost += cost

    def _default_approval(self) -> Dict:
        """Return default approval when AI Vision is disabled or fails"""
        return {
            'approved': True,
            'confidence': 0.5,
            'reasoning': 'AI Vision vetting not available',
            'patterns_detected': [],
            'risk_factors': [],
            'suggestions': []
        }

    def get_daily_stats(self) -> Dict:
        """Get daily usage statistics"""
        return {
            'daily_cost': self.daily_cost,
            'max_cost': self.max_cost_per_day,
            'remaining_budget': self.max_cost_per_day - self.daily_cost,
            'cache_size': len(self.cache),
            'enabled': self.enabled
        }
