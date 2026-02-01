"""
SuperBot FastAPI Main Application
Entry point for the trading bot backend
"""

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional
import asyncio
import logging

from config import settings
from data.database import get_db, init_db
from data.exchange import exchange_client
from core.position_manager import position_manager
from core.risk_manager import risk_manager
from core.market_scanner import market_scanner
from models import schemas
from ws_connection.manager import ws_manager
from ml.integration import MLPredictor
from ai.vision_vetter import VisionVetter
from notifications.manager import NotificationManager
from utils.env_validator import EnvValidator  # FIX: Add environment validation

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="SuperBot API",
    description="Advanced Algorithmic Trading Platform",
    version="1.0.0"
)

# CORS middleware
if settings.cors_enabled:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Global state
app_state = {
    'start_time': datetime.utcnow(),
    'trading_active': False,
    'background_tasks': []  # FIX: Track background tasks for proper cleanup
}

# Initialize ML, AI, and Notifications
ml_predictor = MLPredictor(settings)
vision_vetter = VisionVetter(settings)
notification_manager = NotificationManager(settings)


# ===== Startup/Shutdown Events =====

@app.on_event("startup")
async def startup_event():
    """Initialize app on startup"""
    logger.info("SuperBot starting up...")

    # FIX: Validate environment configuration
    is_valid, warnings = EnvValidator.validate_env(strict=False)
    if warnings:
        for warning in warnings:
            logger.warning(warning)

    # Initialize database (optional - allow demo mode)
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.warning(f"Database initialization failed (running in demo mode): {e}")

    # Connect to exchange (optional)
    try:
        connected = await exchange_client.connect()
        if not connected:
            logger.error("Failed to connect to exchange!")
        else:
            logger.info("Exchange connected successfully")
    except Exception as e:
        logger.warning(f"Exchange connection failed: {e}")

    # Load positions (optional)
    try:
        position_manager.load_positions()
    except Exception as e:
        logger.warning(f"Position loading failed: {e}")

    logger.info("SuperBot ready! 🚀")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("SuperBot shutting down...")

    # FIX: Stop trading and cancel tasks before shutdown
    app_state['trading_active'] = False

    for task in app_state['background_tasks']:
        if not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    await exchange_client.close()
    logger.info("Shutdown complete")


# ===== Health & Status Endpoints =====

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        'status': 'ok',
        'timestamp': datetime.utcnow(),
        'uptime_seconds': (datetime.utcnow() - app_state['start_time']).total_seconds()
    }


@app.get("/api/status", response_model=schemas.SystemHealth)
async def get_system_status():
    """Get complete system status"""

    # Get balance
    balance_info = await exchange_client.fetch_balance()
    balance = balance_info['total']

    # Get positions
    positions = position_manager.get_all_positions()
    position_count = len(positions)

    # Calculate portfolio metrics
    total_unrealized_pnl = sum(p.unrealized_pnl for p in positions)
    risk_exposure = sum(p.quantity * p.entry_price for p in positions)

    # Get risk status
    risk_status = risk_manager.get_risk_status(balance, risk_exposure)

    # Get scanner status
    scanner_status = market_scanner.get_status()

    return {
        'status': 'operational',
        'uptime_seconds': (datetime.utcnow() - app_state['start_time']).total_seconds(),
        'connection': {
            'connected': exchange_client.is_connected,
            'exchange': exchange_client.exchange_name,
            'testnet': exchange_client.testnet,
            'latency_ms': exchange_client.latency_ms,
            'last_check': exchange_client.last_check or datetime.utcnow()
        },
        'portfolio': {
            'balance': balance,
            'open_positions': position_count,
            'total_unrealized_pnl': total_unrealized_pnl,
            'daily_realized_pnl': risk_manager.daily_pnl,
            'daily_pnl_pct': (risk_manager.daily_pnl / balance * 100) if balance > 0 else 0,
            'risk_exposure': risk_exposure,
            'risk_exposure_pct': (risk_exposure / balance * 100) if balance > 0 else 0
        },
        'risk': {
            'status': risk_status['status'],
            'daily_pnl': risk_status['daily_pnl'],
            'daily_loss_limit': risk_status['daily_loss_limit'],
            'daily_loss_pct': risk_status['daily_loss_pct'],
            'open_positions': position_count,
            'max_positions': settings.max_positions,
            'total_risk': risk_status['total_risk'],
            'max_risk': risk_status['max_risk'],
            'margin_used_pct': 0.0,  # TODO: Calculate from exchange
            'max_drawdown': 0.0  # TODO: Calculate historical drawdown
        },
        'strategies': [
            {
                'name': 'CVD Divergence',
                'enabled': settings.cvd_enabled,
                'min_confidence': settings.cvd_min_confidence,
                'signals_today': 0,  # TODO: Track from database
                'trades_today': risk_manager.daily_trades,
                'win_rate': None,
                'avg_profit': None
            }
        ],
        'market_scanner': {
            'scanning': scanner_status['scanning'],
            'symbols_count': settings.scanner_num_symbols,
            'last_scan_time': scanner_status['last_scan_time'],
            'signals_detected': scanner_status['signals_detected'],
            'signals_pending': 0,  # TODO: Track signal queue
            'scan_duration_seconds': scanner_status['scan_duration_seconds']
        }
    }


# ===== Position Endpoints =====

@app.get("/api/positions", response_model=List[schemas.PositionSchema])
async def get_positions():
    """Get all open positions"""
    positions = position_manager.get_all_positions()

    return [
        {
            'id': idx,
            'symbol': p.symbol,
            'side': p.side,
            'strategy': p.strategy,
            'entry_price': p.entry_price,
            'quantity': p.quantity,
            'current_price': p.current_price,
            'unrealized_pnl': p.unrealized_pnl,
            'unrealized_pnl_pct': p.unrealized_pnl_pct,
            'stop_loss': p.stop_loss,
            'trailing_stop': p.trailing_stop,
            'take_profit_1': p.take_profit_1,
            'take_profit_2': p.take_profit_2,
            'take_profit_3': p.take_profit_3,
            'tp1_hit': p.tp1_hit,
            'tp2_hit': p.tp2_hit,
            'confidence': p.confidence,
            'opened_at': p.opened_at,
            'last_updated': datetime.utcnow(),
            'time_in_position': str(datetime.utcnow() - p.opened_at)
        }
        for idx, p in enumerate(positions)
    ]


@app.post("/api/positions/open")
async def open_position(request: schemas.OpenPositionRequest):
    """Open a new position"""

    # Check risk limits
    balance_info = await exchange_client.fetch_balance()
    balance = balance_info['total']
    position_count = position_manager.get_position_count()

    can_open, reason = risk_manager.can_open_position(
        request.symbol, position_count, balance
    )

    if not can_open:
        raise HTTPException(status_code=400, detail=reason)

    # Open position
    success = await position_manager.open_position(
        symbol=request.symbol,
        side=request.side,
        strategy=request.strategy,
        entry_price=request.entry_price,
        quantity=request.quantity,
        stop_loss=request.stop_loss,
        take_profit_1=request.take_profit_1,
        take_profit_2=request.take_profit_2,
        take_profit_3=request.take_profit_3,
        confidence=request.confidence
    )

    if not success:
        raise HTTPException(status_code=500, detail="Failed to open position")

    return {'status': 'success', 'message': f'Position opened for {request.symbol}'}


@app.post("/api/positions/close")
async def close_position(request: schemas.ClosePositionRequest):
    """Close a position"""

    success = await position_manager.close_position(
        symbol=request.symbol,
        percentage=request.percentage,
        reason="manual"
    )

    if not success:
        raise HTTPException(status_code=404, detail=f"Position not found: {request.symbol}")

    return {'status': 'success', 'message': f'Position closed: {request.symbol}'}


# ===== Trading Control Endpoints =====

@app.post("/api/trading/start")
async def start_trading():
    """Start automated trading"""
    if app_state['trading_active']:
        return {'status': 'already_running'}

    app_state['trading_active'] = True

    # FIX: Track background tasks for proper cleanup
    # Start market scanner in background
    scanner_task = asyncio.create_task(market_scanner.continuous_scan())
    app_state['background_tasks'].append(scanner_task)

    # Start position update loop
    position_task = asyncio.create_task(position_update_loop())
    app_state['background_tasks'].append(position_task)

    logger.info("Automated trading started")
    return {'status': 'started'}


@app.post("/api/trading/stop")
async def stop_trading():
    """Stop automated trading"""
    app_state['trading_active'] = False

    # FIX: Cancel all background tasks properly
    for task in app_state['background_tasks']:
        if not task.done():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass

    app_state['background_tasks'].clear()

    logger.info("Automated trading stopped")
    return {'status': 'stopped'}


@app.post("/api/trading/emergency_stop")
async def emergency_stop():
    """Emergency stop - close all positions and halt trading"""

    # Stop trading
    app_state['trading_active'] = False
    risk_manager.halt_trading("Emergency stop activated")

    # Close all positions
    positions = position_manager.get_all_positions()
    for position in positions:
        await position_manager.close_position(position.symbol, reason="emergency_stop")

    logger.warning("EMERGENCY STOP ACTIVATED - All positions closed")
    return {'status': 'emergency_stop', 'positions_closed': len(positions)}


# ===== Scan Endpoints =====

@app.post("/api/scan/now")
async def trigger_scan():
    """Trigger immediate market scan"""
    signals = await market_scanner.scan_top_symbols()

    return {
        'status': 'complete',
        'signals_found': len(signals),
        'signals': [s.to_dict() for s in signals[:10]]  # Return top 10
    }


# ===== Analytics Endpoints =====

@app.get("/api/analytics/performance")
async def get_performance_analytics(
    timeframe: str = 'week',
    db: Session = Depends(get_db)
):
    """Get performance analytics"""
    from sqlalchemy import func
    from models.schemas import Trade
    from datetime import timedelta

    # Calculate date range
    now = datetime.utcnow()
    if timeframe == 'day':
        start_date = now - timedelta(days=1)
    elif timeframe == 'week':
        start_date = now - timedelta(days=7)
    elif timeframe == 'month':
        start_date = now - timedelta(days=30)
    else:  # all
        start_date = datetime(2020, 1, 1)

    # Get trades
    trades = db.query(Trade).filter(
        Trade.entry_time >= start_date
    ).all()

    if not trades:
        return {
            'metrics': {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'avg_win': 0,
                'avg_loss': 0,
                'profit_factor': 0,
                'max_drawdown': 0,
                'sharpe_ratio': 0,
                'roi': 0,
                'best_trade': 0,
                'worst_trade': 0
            },
            'equity_curve': [],
            'strategy_performance': []
        }

    # Calculate metrics
    winning_trades = [t for t in trades if t.pnl and t.pnl > 0]
    losing_trades = [t for t in trades if t.pnl and t.pnl < 0]

    total_pnl = sum(t.pnl for t in trades if t.pnl)
    total_wins = sum(t.pnl for t in winning_trades)
    total_losses = abs(sum(t.pnl for t in losing_trades))

    metrics = {
        'total_trades': len(trades),
        'winning_trades': len(winning_trades),
        'losing_trades': len(losing_trades),
        'win_rate': len(winning_trades) / len(trades) if trades else 0,
        'total_pnl': total_pnl,
        'avg_win': total_wins / len(winning_trades) if winning_trades else 0,
        'avg_loss': total_losses / len(losing_trades) if losing_trades else 0,
        'profit_factor': total_wins / total_losses if total_losses > 0 else 0,
        'max_drawdown': 0.0,  # TODO: Calculate from equity curve
        'sharpe_ratio': 0.0,  # TODO: Calculate from returns
        'roi': total_pnl / 10000 if trades else 0,  # Assuming $10k starting balance
        'best_trade': max(t.pnl for t in trades if t.pnl) if trades else 0,
        'worst_trade': min(t.pnl for t in trades if t.pnl) if trades else 0
    }

    # Equity curve
    equity = 10000  # Starting balance
    equity_curve = []

    for trade in sorted(trades, key=lambda t: t.entry_time):
        if trade.pnl:
            equity += trade.pnl
            equity_curve.append({
                'timestamp': int(trade.entry_time.timestamp() * 1000),
                'equity': equity,
                'drawdown': 0  # TODO: Calculate
            })

    # Strategy performance
    strategy_stats = {}
    for trade in trades:
        if trade.strategy not in strategy_stats:
            strategy_stats[trade.strategy] = {
                'trades': 0,
                'wins': 0,
                'pnl': 0
            }

        strategy_stats[trade.strategy]['trades'] += 1
        if trade.pnl and trade.pnl > 0:
            strategy_stats[trade.strategy]['wins'] += 1
        if trade.pnl:
            strategy_stats[trade.strategy]['pnl'] += trade.pnl

    strategy_performance = [
        {
            'strategy': strategy,
            'trades': stats['trades'],
            'win_rate': (stats['wins'] / stats['trades'] * 100) if stats['trades'] > 0 else 0,
            'pnl': stats['pnl'],
            'avg_duration_hours': 0  # TODO: Calculate
        }
        for strategy, stats in strategy_stats.items()
    ]

    return {
        'metrics': metrics,
        'equity_curve': equity_curve,
        'strategy_performance': strategy_performance
    }


@app.get("/api/market/chart/{symbol}")
async def get_chart_data(
    symbol: str,
    timeframe: str = '5m',
    limit: int = 500,
    db: Session = Depends(get_db)
):
    """Get chart data with indicators and signals"""
    try:
        # Fetch OHLCV data
        ohlcv = await exchange_client.fetch_ohlcv(symbol, timeframe, limit=limit)

        if not ohlcv:
            raise HTTPException(status_code=404, detail="No data available")

        # Convert to DataFrame
        import pandas as pd
        import talib

        df = pd.DataFrame(
            ohlcv,
            columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
        )

        # Calculate indicators
        df['ema_20'] = talib.EMA(df['close'].values, timeperiod=20)
        df['ema_50'] = talib.EMA(df['close'].values, timeperiod=50)
        df['ema_200'] = talib.EMA(df['close'].values, timeperiod=200)

        # Format OHLCV data
        ohlcv_data = df.to_dict('records')

        # Format indicators
        indicators = {
            'ema_20': [
                {'timestamp': int(row['timestamp']), 'value': float(row['ema_20'])}
                for _, row in df.dropna(subset=['ema_20']).iterrows()
            ],
            'ema_50': [
                {'timestamp': int(row['timestamp']), 'value': float(row['ema_50'])}
                for _, row in df.dropna(subset=['ema_50']).iterrows()
            ],
            'ema_200': [
                {'timestamp': int(row['timestamp']), 'value': float(row['ema_200'])}
                for _, row in df.dropna(subset=['ema_200']).iterrows()
            ]
        }

        # Get recent signals from database
        from models.schemas import Signal as SignalModel

        start_time = datetime.fromtimestamp(df['timestamp'].min() / 1000)

        signals = db.query(SignalModel).filter(
            SignalModel.symbol == symbol,
            SignalModel.timestamp >= start_time
        ).all()

        signals_data = [
            {
                'timestamp': int(s.timestamp.timestamp() * 1000),
                'side': s.side,
                'strategy': s.strategy,
                'confidence': s.confidence,
                'entry_price': s.entry_price
            }
            for s in signals
        ]

        return {
            'ohlcv': ohlcv_data,
            'indicators': indicators,
            'signals': signals_data
        }

    except Exception as e:
        logger.error(f"Error fetching chart data: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ===== WebSocket Endpoint =====

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket connection for real-time updates"""
    await ws_manager.connect(websocket)

    try:
        while True:
            # Keep connection alive and receive any client messages
            data = await websocket.receive_text()

            # Echo or handle client messages if needed
            # For now, just keep connection alive

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")


# ===== Background Tasks =====

async def position_update_loop():
    """Background task to update positions"""
    while app_state['trading_active']:
        try:
            await position_manager.update_positions()
            await asyncio.sleep(10)  # Update every 10 seconds
        except Exception as e:
            logger.error(f"Error in position update loop: {e}")
            await asyncio.sleep(10)


# ===== Run Server =====

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
