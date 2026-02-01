"""
Notification Manager
Sends alerts via Telegram and Discord
"""
import logging
import asyncio
from typing import Dict, List, Optional
from datetime import datetime
import requests
from telegram import Bot
from telegram.error import TelegramError

logger = logging.getLogger(__name__)


class NotificationManager:
    """
    Centralized notification management

    Supports:
    - Telegram bot messages
    - Discord webhooks
    - Email (future)
    """

    def __init__(self, config):
        """
        Args:
            config: Configuration object with notification settings
        """
        self.config = config

        # Telegram setup
        self.telegram_enabled = config.telegram_enabled and config.telegram_bot_token
        self.telegram_bot = None
        self.telegram_chat_id = config.telegram_chat_id

        if self.telegram_enabled:
            try:
                self.telegram_bot = Bot(token=config.telegram_bot_token)
                logger.info("Telegram bot initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Telegram bot: {e}")
                self.telegram_enabled = False

        # Discord setup
        self.discord_enabled = config.discord_enabled and config.discord_webhook_url
        self.discord_webhook_url = config.discord_webhook_url

    async def send_signal_alert(self, signal: Dict):
        """
        Send alert when new signal is detected

        Args:
            signal: Signal dictionary
        """
        symbol = signal.get('symbol', 'UNKNOWN')
        side = signal.get('side', 'long')
        strategy = signal.get('strategy', 'Unknown')
        confidence = signal.get('confidence', 0)
        entry = signal.get('entry_price', 0)
        stop_loss = signal.get('stop_loss', 0)
        tp1 = signal.get('take_profit_1', 0)
        patterns = signal.get('patterns', [])

        # Calculate risk/reward
        if side == 'long':
            risk = entry - stop_loss
            reward = tp1 - entry
        else:
            risk = stop_loss - entry
            reward = entry - tp1

        rr_ratio = reward / risk if risk > 0 else 0

        # Format message
        emoji = "🟢" if side == 'long' else "🔴"
        message = f"""
{emoji} **NEW SIGNAL DETECTED** {emoji}

**Symbol:** {symbol}
**Side:** {side.upper()}
**Strategy:** {strategy}
**Confidence:** {confidence:.1%}

**Entry:** ${entry:.2f}
**Stop Loss:** ${stop_loss:.2f}
**Take Profit 1:** ${tp1:.2f}
**Risk/Reward:** {rr_ratio:.2f}

**Patterns:**
{chr(10).join(f'• {p}' for p in patterns[:5])}

**Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        await self._send_notification(message, level='info')

    async def send_trade_alert(self, trade: Dict):
        """
        Send alert when trade is executed

        Args:
            trade: Trade dictionary
        """
        symbol = trade.get('symbol', 'UNKNOWN')
        side = trade.get('side', 'long')
        entry = trade.get('entry_price', 0)
        size = trade.get('size', 0)
        value = entry * size

        emoji = "✅"
        message = f"""
{emoji} **TRADE EXECUTED** {emoji}

**Symbol:** {symbol}
**Side:** {side.upper()}
**Entry Price:** ${entry:.2f}
**Size:** {size:.4f}
**Value:** ${value:.2f}

**Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        await self._send_notification(message, level='success')

    async def send_position_closed_alert(self, position: Dict, pnl: float):
        """
        Send alert when position is closed

        Args:
            position: Position dictionary
            pnl: Profit/Loss amount
        """
        symbol = position.get('symbol', 'UNKNOWN')
        side = position.get('side', 'long')
        entry = position.get('entry_price', 0)
        exit_price = position.get('exit_price', 0)
        pnl_pct = (pnl / (entry * position.get('size', 1))) * 100

        emoji = "💰" if pnl > 0 else "💸"
        status = "WIN" if pnl > 0 else "LOSS"

        message = f"""
{emoji} **POSITION CLOSED - {status}** {emoji}

**Symbol:** {symbol}
**Side:** {side.upper()}
**Entry:** ${entry:.2f}
**Exit:** ${exit_price:.2f}

**P&L:** ${pnl:.2f} ({pnl_pct:+.2f}%)

**Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        level = 'success' if pnl > 0 else 'warning'
        await self._send_notification(message, level=level)

    async def send_risk_alert(self, alert_type: str, details: Dict):
        """
        Send risk management alert

        Args:
            alert_type: Type of alert (daily_loss_limit, max_positions, etc.)
            details: Alert details
        """
        emoji = "⚠️"
        message = f"""
{emoji} **RISK ALERT** {emoji}

**Type:** {alert_type.replace('_', ' ').title()}

**Details:**
{chr(10).join(f'• {k}: {v}' for k, v in details.items())}

**Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        await self._send_notification(message, level='error')

    async def send_emergency_stop_alert(self):
        """Send alert when emergency stop is triggered"""
        message = f"""
🚨 **EMERGENCY STOP ACTIVATED** 🚨

All positions are being closed immediately!

**Reason:** Emergency stop button pressed or critical risk threshold reached

**Time:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')} UTC
"""

        await self._send_notification(message, level='critical')

    async def send_daily_summary(self, summary: Dict):
        """
        Send daily performance summary

        Args:
            summary: Dictionary with daily stats
        """
        total_pnl = summary.get('total_pnl', 0)
        trades = summary.get('total_trades', 0)
        wins = summary.get('winning_trades', 0)
        losses = summary.get('losing_trades', 0)
        win_rate = summary.get('win_rate', 0)

        emoji = "📊"
        message = f"""
{emoji} **DAILY SUMMARY** {emoji}

**Total P&L:** ${total_pnl:.2f}
**Total Trades:** {trades}
**Wins:** {wins} | **Losses:** {losses}
**Win Rate:** {win_rate:.1%}

**Best Trade:** ${summary.get('best_trade', 0):.2f}
**Worst Trade:** ${summary.get('worst_trade', 0):.2f}

**Date:** {datetime.utcnow().strftime('%Y-%m-%d')}
"""

        await self._send_notification(message, level='info')

    async def _send_notification(self, message: str, level: str = 'info'):
        """
        Send notification via all enabled channels

        Args:
            message: Message text (markdown format)
            level: Severity level (info, success, warning, error, critical)
        """
        tasks = []

        if self.telegram_enabled:
            tasks.append(self._send_telegram(message))

        if self.discord_enabled:
            tasks.append(self._send_discord(message, level))

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _send_telegram(self, message: str):
        """Send message via Telegram"""
        if not self.telegram_bot:
            return

        try:
            await self.telegram_bot.send_message(
                chat_id=self.telegram_chat_id,
                text=message,
                parse_mode='Markdown'
            )
            logger.info("Telegram notification sent")
        except TelegramError as e:
            logger.error(f"Failed to send Telegram notification: {e}")
        except Exception as e:
            logger.error(f"Telegram notification error: {e}")

    async def _send_discord(self, message: str, level: str):
        """Send message via Discord webhook"""
        if not self.discord_webhook_url:
            return

        try:
            # Convert markdown to Discord format
            discord_message = message.replace('**', '**')  # Discord uses same format

            # Color based on level
            color_map = {
                'info': 3447003,      # Blue
                'success': 3066993,   # Green
                'warning': 15105570,  # Orange
                'error': 15158332,    # Red
                'critical': 10038562  # Dark red
            }

            color = color_map.get(level, 3447003)

            payload = {
                'embeds': [{
                    'title': 'SuperBot Notification',
                    'description': discord_message,
                    'color': color,
                    'timestamp': datetime.utcnow().isoformat()
                }]
            }

            response = requests.post(
                self.discord_webhook_url,
                json=payload,
                timeout=10
            )

            response.raise_for_status()
            logger.info("Discord notification sent")

        except requests.RequestException as e:
            logger.error(f"Failed to send Discord notification: {e}")
        except Exception as e:
            logger.error(f"Discord notification error: {e}")

    def get_status(self) -> Dict:
        """Get notification system status"""
        return {
            'telegram_enabled': self.telegram_enabled,
            'discord_enabled': self.discord_enabled,
            'telegram_chat_id': self.telegram_chat_id if self.telegram_enabled else None
        }
