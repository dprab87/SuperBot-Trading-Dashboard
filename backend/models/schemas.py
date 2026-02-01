"""
Database Models and Pydantic Schemas for SuperBot
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Literal
from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Boolean, Index, Text
from sqlalchemy.ext.declarative import declarative_base
from pydantic import BaseModel, Field, field_validator

Base = declarative_base()

# ===== Database Models (SQLAlchemy) =====

class Trade(Base):
    """Trade history table"""
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(String(10), nullable=False)  # 'long' or 'short'
    strategy = Column(String(50), nullable=False, index=True)

    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float)
    quantity = Column(Float, nullable=False)

    pnl = Column(Float)
    pnl_percent = Column(Float)

    confidence = Column(Float)
    status = Column(String(20), nullable=False)  # 'open', 'closed', 'cancelled'

    stop_loss = Column(Float)
    take_profit_1 = Column(Float)
    take_profit_2 = Column(Float)
    take_profit_3 = Column(Float)

    opened_at = Column(DateTime, nullable=False)
    closed_at = Column(DateTime)

    # FIX: Changed from trade_metadata to metadata for consistency
    metadata = Column(JSON)  # Store confluence data, signal info, etc.

    __table_args__ = (
        Index('idx_trades_timestamp_symbol', 'timestamp', 'symbol'),
        Index('idx_trades_strategy_status', 'strategy', 'status'),
    )


class Position(Base):
    """Open positions table"""
    __tablename__ = "positions"

    id = Column(Integer, primary_key=True, index=True)
    symbol = Column(String(20), nullable=False, unique=True, index=True)
    side = Column(String(10), nullable=False)
    strategy = Column(String(50), nullable=False)

    entry_price = Column(Float, nullable=False)
    quantity = Column(Float, nullable=False)

    stop_loss = Column(Float, nullable=False)
    trailing_stop = Column(Float)
    take_profit_1 = Column(Float)
    take_profit_2 = Column(Float)
    take_profit_3 = Column(Float)

    tp1_hit = Column(Boolean, default=False)
    tp2_hit = Column(Boolean, default=False)

    highest_price = Column(Float)
    lowest_price = Column(Float)
    current_price = Column(Float)
    unrealized_pnl = Column(Float)
    unrealized_pnl_pct = Column(Float)

    confidence = Column(Float)
    opened_at = Column(DateTime, nullable=False)
    last_updated = Column(DateTime)

    meta_data = Column(JSON)


class Signal(Base):
    """Signal history table"""
    __tablename__ = "signals"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(String(10), nullable=False)
    strategy = Column(String(50), nullable=False, index=True)

    confidence = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    target_price = Column(Float)
    stop_loss = Column(Float)

    executed = Column(Boolean, default=False)
    execution_time = Column(DateTime)

    meta_data = Column(JSON)  # Store CVD scores, confluence data, etc.

    __table_args__ = (
        Index('idx_signals_timestamp_confidence', 'timestamp', 'confidence'),
    )


class Config(Base):
    """Configuration storage table"""
    __tablename__ = "config"

    key = Column(String(100), primary_key=True)
    value = Column(JSON, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ActivityLog(Base):
    """Activity log table"""
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, nullable=False, index=True, default=datetime.utcnow)
    level = Column(String(10), nullable=False, index=True)  # DEBUG, INFO, WARNING, ERROR
    category = Column(String(50), index=True)  # signal, trade, position, system, error
    message = Column(Text, nullable=False)
    meta_data = Column(JSON)

    __table_args__ = (
        Index('idx_logs_timestamp_level', 'timestamp', 'level'),
    )


# ===== Pydantic Models (API Schemas) =====

class SignalSchema(BaseModel):
    """Signal data schema"""
    timestamp: datetime
    symbol: str
    side: Literal["long", "short"]
    strategy: str
    confidence: float = Field(ge=0, le=1)
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float

    # Component scores
    cvd_score: Optional[float] = 0
    confluence_score: Optional[float] = 0
    liquidity_score: Optional[float] = 0
    ml_score: Optional[float] = 0
    ai_score: Optional[float] = 0

    # Confluence data
    confluences: Optional[Dict[str, Any]] = None

    class Config:
        from_attributes = True


class PositionSchema(BaseModel):
    """Position data schema"""
    id: int
    symbol: str
    side: Literal["long", "short"]
    strategy: str
    entry_price: float
    quantity: float
    current_price: Optional[float] = None
    unrealized_pnl: Optional[float] = None
    unrealized_pnl_pct: Optional[float] = None
    stop_loss: float
    trailing_stop: Optional[float] = None
    take_profit_1: Optional[float] = None
    take_profit_2: Optional[float] = None
    take_profit_3: Optional[float] = None
    tp1_hit: bool = False
    tp2_hit: bool = False
    confidence: float
    opened_at: datetime
    last_updated: Optional[datetime] = None
    time_in_position: Optional[str] = None

    class Config:
        from_attributes = True


class TradeSchema(BaseModel):
    """Trade data schema"""
    id: int
    timestamp: datetime
    symbol: str
    side: Literal["long", "short"]
    strategy: str
    entry_price: float
    exit_price: Optional[float] = None
    quantity: float
    pnl: Optional[float] = None
    pnl_percent: Optional[float] = None
    confidence: float
    status: str
    opened_at: datetime
    closed_at: Optional[datetime] = None
    duration: Optional[str] = None

    class Config:
        from_attributes = True


class ConfluenceData(BaseModel):
    """Confluence analysis data"""
    symbol: str
    current_price: float
    signal_type: str
    side: Literal["long", "short"]
    confidence: float

    # Component contributions
    cvd_contribution: float = 0
    confluence_contribution: float = 0
    liquidity_contribution: float = 0
    volume_contribution: float = 0
    ml_contribution: float = 0
    ai_contribution: float = 0
    decorrelation_contribution: float = 0

    # Patterns detected
    patterns: List[str] = []

    # Risk/Reward
    entry_price: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: float
    take_profit_3: float
    risk_reward_ratio: float


class MarketScannerStatus(BaseModel):
    """Market scanner status"""
    scanning: bool
    symbols_count: int
    last_scan_time: Optional[datetime] = None
    signals_detected: int
    signals_pending: int
    scan_duration_seconds: Optional[float] = None


class PortfolioStatus(BaseModel):
    """Portfolio status"""
    balance: float
    open_positions: int
    total_unrealized_pnl: float
    daily_realized_pnl: float
    daily_pnl_pct: float
    risk_exposure: float
    risk_exposure_pct: float


class RiskStatus(BaseModel):
    """Risk management status"""
    status: Literal["safe", "warning", "danger"]
    daily_pnl: float
    daily_loss_limit: float
    daily_loss_pct: float
    open_positions: int
    max_positions: int
    total_risk: float
    max_risk: float
    margin_used_pct: float
    max_drawdown: float


class ConnectionStatus(BaseModel):
    """Exchange connection status"""
    connected: bool
    exchange: str
    testnet: bool
    latency_ms: Optional[float] = None
    rate_limit_used: Optional[int] = None
    rate_limit_max: Optional[int] = None
    last_check: datetime


class StrategyStatus(BaseModel):
    """Strategy status"""
    name: str
    enabled: bool
    min_confidence: float
    signals_today: int
    trades_today: int
    win_rate: Optional[float] = None
    avg_profit: Optional[float] = None


class SystemHealth(BaseModel):
    """System health check"""
    status: str
    uptime_seconds: float
    connection: ConnectionStatus
    portfolio: PortfolioStatus
    risk: RiskStatus
    strategies: List[StrategyStatus]
    market_scanner: MarketScannerStatus


# ===== Request/Response Models =====

class OpenPositionRequest(BaseModel):
    """Request to open a position"""
    symbol: str
    side: Literal["long", "short"]
    strategy: str
    entry_price: float
    quantity: float
    stop_loss: float
    take_profit_1: float
    take_profit_2: Optional[float] = None
    take_profit_3: Optional[float] = None
    confidence: float


class ClosePositionRequest(BaseModel):
    """Request to close a position"""
    symbol: str
    percentage: float = 100.0  # Close 100% by default


class ModifyPositionRequest(BaseModel):
    """Request to modify a position"""
    symbol: str
    new_stop_loss: Optional[float] = None
    new_take_profit_1: Optional[float] = None
    new_take_profit_2: Optional[float] = None
    new_take_profit_3: Optional[float] = None


class ConfigUpdateRequest(BaseModel):
    """Request to update configuration"""
    strategy: Optional[str] = None
    enabled: Optional[bool] = None
    min_confidence: Optional[float] = None
    position_size_pct: Optional[float] = None
    max_positions: Optional[int] = None
    daily_loss_limit_pct: Optional[float] = None


class AlertMessage(BaseModel):
    """Real-time alert message"""
    timestamp: datetime
    level: Literal["info", "warning", "error", "success"]
    title: str
    message: str
    metadata: Optional[Dict[str, Any]] = None


class ActivityLogMessage(BaseModel):
    """Activity log message"""
    timestamp: datetime
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"]
    category: str
    message: str
    metadata: Optional[Dict[str, Any]] = None
