# 🚀 SuperBot - Advanced Algorithmic Trading Platform

**The Millionaire-Making Trading System**

SuperBot is a next-generation algorithmic trading platform that combines proven strategies from Bot212 (CVD Divergence) and Bot214 (Fibonacci + Channels) with machine learning, AI vision validation, and a professional-grade real-time dashboard.

---

## 🌟 Key Features

- **Multi-Strategy Trading**: CVD Divergence + Fibonacci/Channels + Hybrid mode
- **Real-Time Dashboard**: Professional TradingView charts with live indicators
- **Machine Learning**: Calibrated probability predictions
- **AI Vision Vetting**: GPT-4 validates high-confidence setups
- **Advanced Risk Management**: Portfolio-level controls and emergency stops
- **Modular Architecture**: Easy to add new strategies
- **Multi-Exchange Support**: Bybit, Binance, Phemex (via CCXT)
- **Complete Transparency**: Confluence analysis shows WHY each trade was taken

---

## 🏗️ Architecture

```
Backend (FastAPI + Python)  ←→  Frontend (React + TypeScript)
         ↕                              ↕
    PostgreSQL                   TradingView Charts
         ↕                              ↕
      Redis                        WebSocket
         ↕                              ↕
   CCXT Pro → Exchanges (Bybit, Binance, Phemex)
```

---

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20+
- PostgreSQL 15+
- Redis 7+
- Docker (optional but recommended)

### Option 1: Docker Compose (Recommended)

```bash
# 1. Clone and navigate
cd superbot

# 2. Copy environment template
cp .env.example .env

# 3. Edit .env with your API keys
nano .env

# 4. Launch everything
docker-compose up -d

# 5. Open dashboard
http://localhost:3000
```

### Option 2: Manual Setup

**Backend**:
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
python setup_db.py  # Initialize database
uvicorn main:app --reload --port 8000
```

**Frontend**:
```bash
cd frontend
npm install
npm run dev
```

**Access**:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## ⚙️ Configuration

### API Keys Setup

Edit `.env`:
```bash
# Exchange (choose one)
BYBIT_API_KEY=your_bybit_key
BYBIT_API_SECRET=your_bybit_secret

# Or use Binance
BINANCE_API_KEY=your_binance_key
BINANCE_API_SECRET=your_binance_secret

# OpenAI (for AI vision vetting)
OPENAI_API_KEY=your_openai_key
```

### Risk Management

```bash
MAX_POSITIONS=3              # Max concurrent positions
MAX_POSITION_SIZE_PCT=3.0    # Max 3% per trade
DAILY_LOSS_LIMIT_PCT=3.0     # Stop trading at -3% daily
```

### Strategy Configuration

```bash
# CVD Divergence (Bot212)
CVD_ENABLED=true
CVD_MIN_CONFIDENCE=0.80      # 80% threshold

# Fibonacci + Channel (Bot214)
FIB_CHANNEL_ENABLED=true
FIB_CHANNEL_MIN_CONFIDENCE=0.65

# Hybrid (Combined)
HYBRID_ENABLED=true
HYBRID_MIN_CONFIDENCE=0.80
```

---

## 📊 Trading Strategies

### 1. CVD Divergence (Bot212)
- Detects cumulative volume delta divergences
- Identifies institutional accumulation/distribution
- Decorrelation scoring (altcoins vs BTC/ETH)
- 80% confidence threshold

### 2. Fibonacci + Channels (Bot214)
- Parallel channel detection (Theil-Sen regression)
- Fibonacci retracement/extension levels
- Confluence zone identification
- Liquidity grab detection (6 conditions)
- 65% confidence threshold

### 3. SuperBot Hybrid
- Combines all signals with weighted scoring
- ML probability prediction
- AI vision validation
- 80% confidence threshold

---

## 🎯 How to Add a New Strategy

1. Create new file in `backend/core/strategies/`:

```python
# my_strategy.py
from .base import BaseStrategy, Signal

class MyStrategy(BaseStrategy):
    async def scan(self, symbol: str, timeframe: str) -> Optional[Signal]:
        # Fetch data
        df = await self.exchange.fetch_ohlcv(symbol, timeframe)

        # Your logic here
        if some_condition:
            return Signal(
                symbol=symbol,
                side="long",
                confidence=0.85,
                entry_price=current_price,
                stop_loss=calculate_stop(),
                take_profit=calculate_target()
            )
        return None
```

2. Register in `backend/config.py`:

```python
STRATEGIES = {
    'my_strategy': {
        'enabled': True,
        'min_confidence': 0.70,
        'class': 'MyStrategy'
    }
}
```

3. That's it! Strategy will auto-load on restart.

---

## 📈 Dashboard Overview

### Main Panels

1. **Dashboard**: Key metrics, equity curve, open positions
2. **Trading Chart**: TradingView with indicators overlay
3. **Position Monitor**: Real-time P&L tracking
4. **Activity Log**: Live event streaming
5. **Strategy Control**: Enable/disable strategies
6. **Risk Dashboard**: Exposure limits and safety
7. **Analytics**: Performance metrics and reports

### Navigation

```
Level 1: [Dashboard] [Trading] [Strategies] [Analytics] [Settings]
Level 2: [Live Positions] [Trade History] [Performance]
Level 3: [Configuration] [Charts] [Logs]
```

---

## 🛡️ Safety Features

### Automatic Protection

- **Daily Loss Limit**: Halts trading at -3% daily loss
- **Max Positions**: Limits concurrent trades (default: 3)
- **Position Sizing**: Max 3% per trade
- **Stop Loss**: Hard cap at 15% per position
- **Emergency Stop**: One-click close all positions

### Manual Controls

- Pause/resume trading
- Close individual positions
- Modify stop loss / take profit
- Force close all positions

---

## 📊 Performance Targets

- **Win Rate**: ≥65%
- **Average Win**: ≥5%
- **Profit Factor**: ≥2.0
- **Sharpe Ratio**: ≥1.5
- **Max Drawdown**: ≤15%
- **Monthly ROI**: 8-12%

---

## 🧪 Testing

### Paper Trading (Testnet)

```bash
# In .env
TESTNET_MODE=true
```

### Run Tests

```bash
# Backend tests
cd backend
pytest tests/ -v

# Frontend tests
cd frontend
npm test
```

---

## 📦 Technology Stack

**Backend**:
- FastAPI, CCXT Pro, SQLAlchemy, PostgreSQL, Redis
- pandas, numpy, scipy, scikit-learn
- Socket.IO, Celery

**Frontend**:
- React 18, TypeScript, Vite, TailwindCSS
- TradingView Lightweight Charts
- Socket.IO Client, React Query, Zustand

---

## 🐛 Troubleshooting

### Connection Issues
```bash
# Check backend status
curl http://localhost:8000/health

# Check WebSocket
# Should see "Connected" in UI status bar
```

### Database Issues
```bash
# Reset database
python backend/setup_db.py --reset
```

### No Signals Detected
- Check exchange API keys are valid
- Verify market conditions (signals only in ranging markets)
- Lower confidence thresholds temporarily for testing

---

## 📝 Logs

Logs are stored in:
- Backend: `backend/logs/superbot.log`
- Database: `positions`, `trades`, `signals` tables
- UI: Real-time activity log panel

---

## 🚀 Deployment

### Production Checklist

- [ ] API keys configured (real account)
- [ ] Risk limits set appropriately
- [ ] Tested on testnet first
- [ ] Emergency stop tested
- [ ] Monitoring alerts configured
- [ ] Backup strategy in place

### Cloud Deployment

Recommended platforms:
- Backend: Railway, Render, DigitalOcean
- Database: Railway PostgreSQL, Supabase
- Frontend: Vercel, Netlify

---

## 🤝 Support

For issues or questions:
1. Check logs: `backend/logs/superbot.log`
2. Review configuration: `.env` file
3. Check API connectivity: `/health` endpoint
4. Verify exchange API keys have correct permissions

---

## ⚠️ Disclaimer

This software is for educational purposes. Trading cryptocurrencies carries significant risk. Only trade with capital you can afford to lose. Past performance does not guarantee future results.

---

## 📄 License

Proprietary - All rights reserved

---

**Built to make millions. Trade responsibly. 🚀💰**
