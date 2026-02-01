"""
Position Manager
Handles opening, closing, and monitoring positions
"""

from datetime import datetime
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict
import logging

from models.schemas import Position as PositionModel, Trade as TradeModel
from data.database import get_db_context
from data.exchange import exchange_client
from config import settings

logger = logging.getLogger(__name__)


@dataclass
class Position:
    """Position tracking"""
    symbol: str
    side: str
    strategy: str
    entry_price: float
    quantity: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: Optional[float] = None
    take_profit_3: Optional[float] = None
    confidence: float = 0.7
    opened_at: datetime = None

    # Runtime tracking
    current_price: float = 0
    unrealized_pnl: float = 0
    unrealized_pnl_pct: float = 0
    highest_price: float = 0
    lowest_price: float = 0
    trailing_stop: Optional[float] = None
    tp1_hit: bool = False
    tp2_hit: bool = False

    def __post_init__(self):
        if self.opened_at is None:
            self.opened_at = datetime.utcnow()
        self.highest_price = self.entry_price
        self.lowest_price = self.entry_price


class PositionManager:
    """Manages all open positions"""

    def __init__(self):
        self.positions: Dict[str, Position] = {}
        # FIX: Wrap load_positions in try-catch to prevent initialization failure
        try:
            self.load_positions()
        except Exception as e:
            logger.warning(f"Could not load positions during initialization: {e}")

    def load_positions(self):
        """Load positions from database"""
        try:
            with get_db_context() as db:
                db_positions = db.query(PositionModel).all()
                for pos in db_positions:
                    self.positions[pos.symbol] = Position(
                        symbol=pos.symbol,
                        side=pos.side,
                        strategy=pos.strategy,
                        entry_price=pos.entry_price,
                        quantity=pos.quantity,
                        stop_loss=pos.stop_loss,
                        take_profit_1=pos.take_profit_1,
                        take_profit_2=pos.take_profit_2,
                        take_profit_3=pos.take_profit_3,
                        confidence=pos.confidence,
                        opened_at=pos.opened_at,
                        current_price=pos.current_price or pos.entry_price,
                        trailing_stop=pos.trailing_stop,
                        tp1_hit=pos.tp1_hit or False,
                        tp2_hit=pos.tp2_hit or False,
                    )
            logger.info(f"Loaded {len(self.positions)} positions")
        except Exception as e:
            logger.error(f"Error loading positions: {e}")

    async def open_position(
        self,
        symbol: str,
        side: str,
        strategy: str,
        entry_price: float,
        quantity: float,
        stop_loss: float,
        take_profit_1: float,
        take_profit_2: Optional[float] = None,
        take_profit_3: Optional[float] = None,
        confidence: float = 0.7
    ) -> bool:
        """
        Open a new position

        Returns:
            True if position opened successfully
        """
        try:
            # Check if position already exists
            if symbol in self.positions:
                logger.warning(f"Position already exists for {symbol}")
                return False

            # Execute order
            order_side = 'buy' if side == 'long' else 'sell'
            order = await exchange_client.create_market_order(
                symbol, order_side, quantity
            )

            if not order:
                logger.error(f"Failed to create order for {symbol}")
                return False

            # Create position object
            position = Position(
                symbol=symbol,
                side=side,
                strategy=strategy,
                entry_price=entry_price,
                quantity=quantity,
                stop_loss=stop_loss,
                take_profit_1=take_profit_1,
                take_profit_2=take_profit_2,
                take_profit_3=take_profit_3,
                confidence=confidence
            )

            # Store in memory
            self.positions[symbol] = position

            # Store in database
            with get_db_context() as db:
                db_position = PositionModel(
                    symbol=symbol,
                    side=side,
                    strategy=strategy,
                    entry_price=entry_price,
                    quantity=quantity,
                    stop_loss=stop_loss,
                    take_profit_1=take_profit_1,
                    take_profit_2=take_profit_2,
                    take_profit_3=take_profit_3,
                    confidence=confidence,
                    opened_at=position.opened_at,
                    current_price=entry_price,
                    highest_price=entry_price,
                    lowest_price=entry_price
                )
                db.add(db_position)
                db.commit()

            logger.info(f"Position opened: {side} {quantity} {symbol} @ {entry_price}")
            return True

        except Exception as e:
            logger.error(f"Error opening position: {e}")
            return False

    async def close_position(
        self,
        symbol: str,
        percentage: float = 100.0,
        reason: str = "manual"
    ) -> bool:
        """
        Close position (full or partial)

        Args:
            symbol: Symbol to close
            percentage: Percentage to close (100 = full close)
            reason: Reason for closing (stop_loss, take_profit, manual)

        Returns:
            True if closed successfully
        """
        try:
            if symbol not in self.positions:
                logger.warning(f"No position found for {symbol}")
                return False

            position = self.positions[symbol]

            # Calculate quantity to close
            close_quantity = position.quantity * (percentage / 100.0)

            # Execute close order
            close_side = 'sell' if position.side == 'long' else 'buy'
            order = await exchange_client.create_market_order(
                symbol, close_side, close_quantity
            )

            if not order:
                logger.error(f"Failed to close position for {symbol}")
                return False

            # Get exit price
            ticker = await exchange_client.fetch_ticker(symbol)
            exit_price = ticker['last'] if ticker else position.current_price

            # Calculate PnL
            if position.side == 'long':
                pnl = (exit_price - position.entry_price) * close_quantity
            else:
                pnl = (position.entry_price - exit_price) * close_quantity

            pnl_pct = (pnl / (position.entry_price * close_quantity)) * 100

            # Record trade in database
            with get_db_context() as db:
                trade = TradeModel(
                    timestamp=datetime.utcnow(),
                    symbol=symbol,
                    side=position.side,
                    strategy=position.strategy,
                    entry_price=position.entry_price,
                    exit_price=exit_price,
                    quantity=close_quantity,
                    pnl=pnl,
                    pnl_percent=pnl_pct,
                    confidence=position.confidence,
                    status='closed',
                    opened_at=position.opened_at,
                    closed_at=datetime.utcnow(),
                    metadata={
                        'close_reason': reason,
                        'percentage_closed': percentage
                    }
                )
                db.add(trade)

                # Update or remove position
                if percentage >= 100:
                    # Full close - remove from database
                    db.query(PositionModel).filter(
                        PositionModel.symbol == symbol
                    ).delete()
                    # Remove from memory
                    del self.positions[symbol]
                else:
                    # Partial close - update quantity
                    position.quantity -= close_quantity
                    db.query(PositionModel).filter(
                        PositionModel.symbol == symbol
                    ).update({'quantity': position.quantity})

                db.commit()

            logger.info(
                f"Position closed: {symbol} {percentage}% "
                f"P&L: ${pnl:.2f} ({pnl_pct:.2f}%) Reason: {reason}"
            )
            return True

        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return False

    async def update_positions(self):
        """Update all positions with current prices and check exit conditions"""
        for symbol, position in list(self.positions.items()):
            try:
                # Get current price
                ticker = await exchange_client.fetch_ticker(symbol)
                if not ticker:
                    continue

                current_price = ticker['last']
                position.current_price = current_price

                # Update highest/lowest
                if current_price > position.highest_price:
                    position.highest_price = current_price
                if current_price < position.lowest_price:
                    position.lowest_price = current_price

                # Calculate unrealized PnL
                if position.side == 'long':
                    position.unrealized_pnl = (current_price - position.entry_price) * position.quantity
                else:
                    position.unrealized_pnl = (position.entry_price - current_price) * position.quantity

                position.unrealized_pnl_pct = (
                    position.unrealized_pnl / (position.entry_price * position.quantity)
                ) * 100

                # Check exit conditions
                await self._check_exit_conditions(position)

                # Update in database
                with get_db_context() as db:
                    db.query(PositionModel).filter(
                        PositionModel.symbol == symbol
                    ).update({
                        'current_price': current_price,
                        'highest_price': position.highest_price,
                        'lowest_price': position.lowest_price,
                        'unrealized_pnl': position.unrealized_pnl,
                        'unrealized_pnl_pct': position.unrealized_pnl_pct,
                        'trailing_stop': position.trailing_stop,
                        'tp1_hit': position.tp1_hit,
                        'tp2_hit': position.tp2_hit,
                        'last_updated': datetime.utcnow()
                    })
                    db.commit()

            except Exception as e:
                logger.error(f"Error updating position {symbol}: {e}")

    async def _check_exit_conditions(self, position: Position):
        """Check if position should be closed"""
        current_price = position.current_price

        # Stop loss check
        if position.side == 'long':
            if current_price <= position.stop_loss:
                logger.info(f"Stop loss hit for {position.symbol}")
                await self.close_position(position.symbol, reason="stop_loss")
                return
        else:
            if current_price >= position.stop_loss:
                logger.info(f"Stop loss hit for {position.symbol}")
                await self.close_position(position.symbol, reason="stop_loss")
                return

        # Trailing stop check
        if position.trailing_stop:
            if position.side == 'long':
                if current_price <= position.trailing_stop:
                    logger.info(f"Trailing stop hit for {position.symbol}")
                    await self.close_position(position.symbol, reason="trailing_stop")
                    return
            else:
                if current_price >= position.trailing_stop:
                    logger.info(f"Trailing stop hit for {position.symbol}")
                    await self.close_position(position.symbol, reason="trailing_stop")
                    return

        # Take profit checks
        if position.side == 'long':
            # TP1
            if not position.tp1_hit and current_price >= position.take_profit_1:
                logger.info(f"TP1 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=settings.tp1_size_pct,
                    reason="take_profit_1"
                )
                position.tp1_hit = True
                # Move stop to breakeven
                position.trailing_stop = position.entry_price

            # TP2
            if position.take_profit_2 and not position.tp2_hit and current_price >= position.take_profit_2:
                logger.info(f"TP2 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=settings.tp2_size_pct,
                    reason="take_profit_2"
                )
                position.tp2_hit = True

            # TP3
            if position.take_profit_3 and current_price >= position.take_profit_3:
                logger.info(f"TP3 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=100.0,
                    reason="take_profit_3"
                )

        else:  # SHORT
            # TP1
            if not position.tp1_hit and current_price <= position.take_profit_1:
                logger.info(f"TP1 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=settings.tp1_size_pct,
                    reason="take_profit_1"
                )
                position.tp1_hit = True
                position.trailing_stop = position.entry_price

            # TP2
            if position.take_profit_2 and not position.tp2_hit and current_price <= position.take_profit_2:
                logger.info(f"TP2 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=settings.tp2_size_pct,
                    reason="take_profit_2"
                )
                position.tp2_hit = True

            # TP3
            if position.take_profit_3 and current_price <= position.take_profit_3:
                logger.info(f"TP3 hit for {position.symbol}")
                await self.close_position(
                    position.symbol,
                    percentage=100.0,
                    reason="take_profit_3"
                )

        # Update trailing stop
        if settings.use_trailing_stops and position.tp1_hit:
            # FIX: Calculate distance from CURRENT price, not entry price
            distance = current_price * (settings.trailing_stop_distance_pct / 100)
            if position.side == 'long':
                new_trailing = current_price - distance
                if not position.trailing_stop or new_trailing > position.trailing_stop:
                    position.trailing_stop = new_trailing
            else:
                new_trailing = current_price + distance
                if not position.trailing_stop or new_trailing < position.trailing_stop:
                    position.trailing_stop = new_trailing

    def get_position(self, symbol: str) -> Optional[Position]:
        """Get position by symbol"""
        return self.positions.get(symbol)

    def get_all_positions(self) -> List[Position]:
        """Get all open positions"""
        return list(self.positions.values())

    def get_position_count(self) -> int:
        """Get number of open positions"""
        return len(self.positions)

    def has_position(self, symbol: str) -> bool:
        """Check if position exists"""
        return symbol in self.positions


# Global position manager instance
position_manager = PositionManager()
