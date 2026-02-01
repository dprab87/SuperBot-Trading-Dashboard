# 🚀 SuperBot - Quick Start Guide

**Welcome to SuperBot!** This guide will get you trading in 10 minutes.

---

## ⚡ Prerequisites

Before starting, install:

1. **Python 3.11+** - [Download](https://www.python.org/downloads/)
2. **Node.js 20+** - [Download](https://nodejs.org/)
3. **PostgreSQL 15+** - [Download](https://www.postgresql.org/download/)
4. **Redis** (Optional but recommended) - [Download](https://redis.io/download/)

---

## 🎯 5-Minute Setup

### Step 1: Configure API Keys

1. Copy the example environment file:
   ```bash
   cd D:\Prabhakaran\AlgoT\superbot
   copy .env.example .env
   ```

2. Edit `.env` and add your exchange API keys:
   ```env
   # Exchange Configuration
   EXCHANGE=bybit
   TESTNET_MODE=true  # Start with testnet!

   # Bybit API Keys (Get from https://www.bybit.com/app/user/api-management)
   BYBIT_API_KEY=your_bybit_api_key_here
   BYBIT_API_SECRET=your_bybit_api_secret_here

   # Database (default - no changes needed)
   DATABASE_URL=postgresql://superbot:superbot123@localhost:5432/superbot

   # Risk Management (safe defaults)
   MAX_POSITIONS=3
   MAX_POSITION_SIZE_PCT=3.0
   DAILY_LOSS_LIMIT_PCT=3.0
   ```

### Step 2: Start Database

**Option A - Docker (Recommended)**:
```bash
docker-compose up -d db redis
```

**Option B - Local PostgreSQL**:
Create database manually:
```sql
CREATE DATABASE superbot;
CREATE USER superbot WITH PASSWORD 'superbot123';
GRANT ALL PRIVILEGES ON DATABASE superbot TO superbot;
```

### Step 3: Initialize Backend

```bash
cd backend

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Initialize database
python setup_db.py

# Start backend
python -m uvicorn main:app --reload --port 8000
```

Backend running at: **http://localhost:8000**
API Docs: **http://localhost:8000/docs**

### Step 4: Start Frontend

Open a **new terminal**:

```bash
cd D:\Prabhakaran\AlgoT\superbot\frontend

# Install dependencies
npm install

# Start development server
npm run dev
```

Frontend running at: **http://localhost:3000**

---

## ✅ Verify Setup

1. **Open Frontend**: http://localhost:3000
2. **Check Connection**: Top right should show "🟢 Connected"
3. **Verify Exchange**: Header should show your exchange (Bybit TESTNET)
4. **Check Balance**: Should display your testnet balance

---

## 📊 Using SuperBot

### Start Trading

1. Click **"Start Trading"** button in the header
2. Bot will scan 200+ symbols every 60 seconds
3. Signals with 80%+ confidence will be displayed
4. Positions will open automatically (if enabled)

### Monitor Positions

- **Dashboard**: Shows balance, P&L, open positions
- **Position Monitor**: Real-time P&L tracking for each position
- **Activity Log**: Live stream of all bot events

### Emergency Controls

- **Pause Trading**: Stops new positions (keeps existing)
- **Emergency Stop**: Closes ALL positions immediately

---

## 🎛️ Configuration

### Strategy Settings

Edit `.env` to adjust strategy parameters:

```env
# CVD Strategy (Bot212)
CVD_ENABLED=true
CVD_MIN_CONFIDENCE=0.80  # 80% confidence threshold
CVD_POSITION_SIZE_PCT=1.5  # 1.5% of balance per trade

# Fibonacci + Channel Strategy (Bot214)
FIB_CHANNEL_ENABLED=true
FIB_CHANNEL_MIN_CONFIDENCE=0.65  # 65% threshold
FIB_CHANNEL_POSITION_SIZE_PCT=2.0

# Hybrid Strategy (Combined)
HYBRID_ENABLED=true
HYBRID_MIN_CONFIDENCE=0.80  # 80% threshold
HYBRID_POSITION_SIZE_PCT=3.0  # Larger size for high-confidence signals
```

### Risk Management

```env
# Portfolio Limits
MAX_POSITIONS=3  # Max concurrent positions
MAX_POSITION_SIZE_PCT=3.0  # Max 3% per trade
DAILY_LOSS_LIMIT_PCT=3.0  # Halt trading at -3% daily
MAX_STOP_LOSS_PCT=15.0  # Max stop loss per position

# Position Management
USE_TRAILING_STOPS=true
TRAILING_STOP_DISTANCE_PCT=2.0
TP1_SIZE_PCT=50  # Close 50% at first target
TP2_SIZE_PCT=30  # Close 30% at second target
TP3_SIZE_PCT=20  # Close remaining 20% at third target
```

### Market Scanner

```env
SCANNER_ENABLED=true
SCANNER_INTERVAL_SECONDS=60  # Scan every 60 seconds
SCANNER_NUM_SYMBOLS=200  # Top 200 by volume
SCANNER_MIN_VOLUME_USDT=1000000  # Min $1M volume
SCANNER_PRIMARY_TIMEFRAME=5m  # Primary timeframe
```

---

## 🔄 Restart After Configuration Changes

After editing `.env`:

1. **Stop backend**: Ctrl+C in backend terminal
2. **Restart backend**: `python -m uvicorn main:app --reload --port 8000`
3. **Refresh frontend**: Browser will auto-reload

---

## 📈 Going Live (Real Trading)

**⚠️ ONLY after successful testnet trading!**

1. Edit `.env`:
   ```env
   TESTNET_MODE=false  # DANGER: Real money mode!
   ```

2. Add real API keys:
   ```env
   BYBIT_API_KEY=your_REAL_bybit_key
   BYBIT_API_SECRET=your_REAL_bybit_secret
   ```

3. **Start with small amounts!**:
   ```env
   MAX_POSITION_SIZE_PCT=1.0  # 1% per trade
   DAILY_LOSS_LIMIT_PCT=2.0  # -2% daily limit
   ```

4. Restart backend

---

## 🐛 Troubleshooting

### "Failed to connect to exchange"
- Check API keys are correct
- Verify API permissions (need "Read" + "Trade")
- Check firewall/antivirus isn't blocking

### "Database connection failed"
- Ensure PostgreSQL is running: `docker-compose ps`
- Check DATABASE_URL in `.env` is correct

### "WebSocket disconnected"
- Backend may have crashed - check backend terminal
- Restart backend: `python -m uvicorn main:app --reload --port 8000`

### "No signals detected"
- Market may be trending (bot works best in ranging markets)
- Lower confidence thresholds temporarily for testing
- Check logs in backend terminal

### Backend crashes on startup
- Install TA-Lib properly (see requirements.txt)
- On Windows: Use pre-built wheel from https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib

---

## 📚 Next Steps

1. **Test on Testnet**: Trade for 1-2 weeks
2. **Monitor Performance**: Check win rate, P&L
3. **Optimize Settings**: Adjust confidence thresholds
4. **Add Strategies**: Implement new trading strategies (modular system!)
5. **Go Live**: Start with small capital

---

## 🆘 Support

**Logs**: Check backend terminal for detailed logs
**Database**: `backend/logs/superbot.log`
**API Docs**: http://localhost:8000/docs (interactive API testing)

---

## 💰 Making Millions

**Performance Targets**:
- Win Rate: ≥65%
- Average Win: ≥5%
- Profit Factor: ≥2.0
- Monthly ROI: 8-12%

**Scale Carefully**:
1. Test strategies thoroughly
2. Start small ($100-500)
3. Scale up gradually
4. Diversify strategies
5. Monitor daily!

---

**You're all set! Happy trading! 🚀💰**

Questions? Check the main README.md or DEVELOPMENT_PLAN.md
