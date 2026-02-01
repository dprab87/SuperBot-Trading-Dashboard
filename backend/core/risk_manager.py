"""
Risk Manager
Enforces portfolio-level risk controls and safety limits
"""

from datetime import datetime, timedelta
from typing import Dict, Optional, Tuple
import logging

from config import settings
from data.database import get_db_context
from models.schemas import Trade as TradeModel

logger = logging.getLogger(__name__)


class RiskManager:
    """Portfolio-level risk management"""

    def __init__(self):
        # FIX: Initialize with 0, will be updated from exchange balance
        self.initial_balance = 0.0
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.trading_halted = False
        self.halt_reason = None

        self.load_daily_stats()

    def load_daily_stats(self):
        """Load today's trading statistics"""
        try:
            today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)

            with get_db_context() as db:
                trades = db.query(TradeModel).filter(
                    TradeModel.timestamp >= today_start,
                    TradeModel.status == 'closed'
                ).all()

                self.daily_pnl = sum(t.pnl or 0 for t in trades)
                self.daily_trades = len(trades)

            logger.info(f"Loaded daily stats: P&L=${self.daily_pnl:.2f}, Trades={self.daily_trades}")

        except Exception as e:
            logger.error(f"Error loading daily stats: {e}")

    def can_open_position(
        self,
        symbol: str,
        position_count: int,
        balance: float
    ) -> Tuple[bool, Optional[str]]:
        """
        Check if new position can be opened

        Returns:
            (can_open, reason_if_not)
        """

        # Check if trading is halted
        if self.trading_halted:
            return False, f"Trading halted: {self.halt_reason}"

        # Check max positions limit
        if position_count >= settings.max_positions:
            return False, f"Max positions reached ({settings.max_positions})"

        # Check daily loss limit
        daily_loss_limit = balance * (settings.daily_loss_limit_pct / 100)
        if self.daily_pnl < -daily_loss_limit:
            self.halt_trading(f"Daily loss limit reached: ${-self.daily_pnl:.2f}")
            return False, "Daily loss limit exceeded"

        # Check weekly loss limit (optional)
        weekly_pnl = self.calculate_weekly_pnl()
        weekly_loss_limit = balance * (settings.weekly_loss_limit_pct / 100)
        if weekly_pnl < -weekly_loss_limit:
            self.halt_trading(f"Weekly loss limit reached: ${-weekly_pnl:.2f}")
            return False, "Weekly loss limit exceeded"

        return True, None

    def calculate_position_size(
        self,
        balance: float,
        confidence: float,
        entry_price: float,
        strategy: str
    ) -> float:
        """
        Calculate appropriate position size

        Args:
            balance: Account balance
            confidence: Signal confidence (0-1)
            entry_price: Entry price
            strategy: Strategy name

        Returns:
            Position size in base currency
        """

        # Get strategy-specific position size percentage
        if "CVD" in strategy:
            base_pct = settings.cvd_position_size_pct
        elif "Fib" in strategy or "Channel" in strategy:
            base_pct = settings.fib_channel_position_size_pct
        elif "Hybrid" in strategy:
            base_pct = settings.hybrid_position_size_pct
        else:
            base_pct = settings.max_position_size_pct

        # Base size in USD
        base_size_usd = balance * (base_pct / 100)

        # Confidence multiplier
        if confidence >= 0.90:
            multiplier = 1.5
        elif confidence >= 0.80:
            multiplier = 1.2
        elif confidence >= 0.70:
            multiplier = 1.0
        else:
            multiplier = 0.5

        # Calculate final size
        size_usd = base_size_usd * multiplier

        # Cap at max position size
        max_size_usd = balance * (settings.max_position_size_pct / 100)
        size_usd = min(size_usd, max_size_usd)

        # Convert to base currency
        position_size = size_usd / entry_price

        return position_size

    def validate_stop_loss(
        self,
        entry_price: float,
        stop_loss: float,
        side: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate stop loss is within acceptable range

        Returns:
            (is_valid, reason_if_not)
        """

        # Calculate stop loss percentage
        if side == 'long':
            sl_pct = abs((stop_loss - entry_price) / entry_price) * 100
        else:
            sl_pct = abs((entry_price - stop_loss) / entry_price) * 100

        # Check against max stop loss
        if sl_pct > settings.max_stop_loss_pct:
            return False, f"Stop loss too wide: {sl_pct:.2f}% (max {settings.max_stop_loss_pct}%)"

        return True, None

    def validate_risk_reward(
        self,
        entry_price: float,
        stop_loss: float,
        take_profit: float,
        side: str
    ) -> Tuple[bool, Optional[str]]:
        """
        Validate risk/reward ratio meets minimum

        Returns:
            (is_valid, reason_if_not)
        """

        # Calculate risk and reward
        if side == 'long':
            risk = abs(entry_price - stop_loss)
            reward = abs(take_profit - entry_price)
        else:
            risk = abs(stop_loss - entry_price)
            reward = abs(entry_price - take_profit)

        # Calculate R:R
        if risk == 0:
            return False, "Invalid risk (zero)"

        rr_ratio = reward / risk

        if rr_ratio < settings.min_risk_reward:
            return False, f"R:R too low: {rr_ratio:.2f} (min {settings.min_risk_reward})"

        return True, None

    def calculate_weekly_pnl(self) -> float:
        """Calculate P&L for last 7 days"""
        try:
            week_start = datetime.utcnow() - timedelta(days=7)

            with get_db_context() as db:
                trades = db.query(TradeModel).filter(
                    TradeModel.timestamp >= week_start,
                    TradeModel.status == 'closed'
                ).all()

                return sum(t.pnl or 0 for t in trades)

        except Exception as e:
            logger.error(f"Error calculating weekly P&L: {e}")
            return 0.0

    def update_daily_pnl(self, pnl: float):
        """Update daily P&L after trade close"""
        self.daily_pnl += pnl
        self.daily_trades += 1
        logger.info(f"Updated daily P&L: ${self.daily_pnl:.2f} ({self.daily_trades} trades)")

    def halt_trading(self, reason: str):
        """Halt all trading"""
        self.trading_halted = True
        self.halt_reason = reason
        logger.warning(f"TRADING HALTED: {reason}")

    def resume_trading(self):
        """Resume trading"""
        self.trading_halted = False
        self.halt_reason = None
        logger.info("Trading resumed")

    def get_risk_status(self, balance: float, open_positions_value: float) -> Dict:
        """
        Get current risk status

        Returns:
            Dict with risk metrics and status
        """

        daily_loss_limit = balance * (settings.daily_loss_limit_pct / 100)
        daily_loss_pct = (self.daily_pnl / balance) * 100 if balance > 0 else 0

        # Determine status
        if self.trading_halted:
            status = "danger"
        elif abs(daily_loss_pct) >= settings.daily_loss_limit_pct * 0.8:
            status = "warning"
        else:
            status = "safe"

        return {
            'status': status,
            'daily_pnl': self.daily_pnl,
            'daily_loss_limit': daily_loss_limit,
            'daily_loss_pct': daily_loss_pct,
            'total_risk': open_positions_value,
            'max_risk': balance * (settings.max_position_size_pct * settings.max_positions / 100),
            'trading_halted': self.trading_halted,
            'halt_reason': self.halt_reason
        }

    def reset_daily_stats(self):
        """Reset daily statistics (called at midnight)"""
        self.daily_pnl = 0.0
        self.daily_trades = 0
        self.resume_trading()
        logger.info("Daily statistics reset")


# Global risk manager instance
risk_manager = RiskManager()
