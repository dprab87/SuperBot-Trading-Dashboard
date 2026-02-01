# ⚡ START HERE - SuperBot Quick Launch

**You're 5 minutes away from your first trade!**

---

## 🚀 Fastest Path to Trading

### Step 1: Configure API Keys (2 minutes)

```bash
# Copy environment template
copy .env.example .env

# Edit .env with Notepad
notepad .env
```

**Required Changes**:
```env
# Change these lines:
EXCHANGE=bybit
TESTNET_MODE=true  # Keep true for testing!

# Add your Bybit testnet API keys:
BYBIT_API_KEY=paste_your_key_here
BYBIT_API_SECRET=paste_your_secret_here
```

**Get Testnet Keys**: https://testnet.bybit.com/app/user/api-management

---

### Step 2: Start Database (1 minute)

```bash
# If you have Docker:
docker-compose up -d db redis

# Wait 10 seconds for startup
timeout /t 10

# If no Docker, install PostgreSQL first
```

---

### Step 3: Launch Backend (1 minute)

```bash
cd backend

# Create virtual environment (first time only)
python -m venv venv

# Activate
venv\Scripts\activate

# Install dependencies (first time only)
pip install -r requirements.txt

# Initialize database (first time only)
python setup_db.py

# Start backend
python -m uvicorn main:app --reload --port 8000
```

**Backend running!** → http://localhost:8000

---

### Step 4: Launch Frontend (1 minute)

**Open NEW terminal**:

```bash
cd frontend

# Install dependencies (first time only)
npm install

# Start frontend
npm run dev
```

**Frontend running!** → http://localhost:3000

---

## ✅ Verify Everything Works

1. **Open Dashboard**: http://localhost:3000
2. **Check Connection**: Top-right should show "🟢 Connected"
3. **Verify Balance**: Shows your testnet balance
4. **Click "Start Trading"**: Bot starts scanning

---

## 🎯 Your First Trade

1. **Wait 60 seconds** for first scan
2. **Watch Activity Log** - You'll see:
   ```
   14:32:45 [INFO] Scanning 200 symbols
   14:33:12 [SIGNAL] BTCUSDT LONG 85% confidence
   14:33:15 [TRADE] Position opened: LONG 0.5 BTC @ $45,200
   ```
3. **Check Position Monitor** - Shows:
   - Entry price
   - Current P&L
   - Stop loss / Take profits
   - Real-time updates

---

## 🛑 Emergency Controls

- **Pause Trading**: Stops new positions (keeps existing)
- **Emergency Stop**: ❌ Closes ALL positions immediately

---

## 📊 What to Expect

### First Hour
- Bot scans every 60 seconds
- Looks for 80%+ confidence signals
- May detect 0-5 signals per scan
- Opens positions automatically

### Market Conditions
- **Best Performance**: Ranging markets (sideways movement)
- **Lower Signals**: Strong trending markets
- **More Signals**: Volatile, choppy markets

### Typical Signal
```
Symbol: BTCUSDT
Side: LONG
Confidence: 85%
Entry: $45,200
Stop Loss: $44,296 (-2%)
Take Profit 1: $46,356 (+2.5%)
Take Profit 2: $47,058 (+4.1%)
Take Profit 3: $48,216 (+6.7%)
```

---

## 📈 Monitoring Your Bot

### Dashboard Shows
- Total balance
- Daily P&L
- Open positions
- Unrealized P&L

### Activity Log Shows
- Signals detected
- Trades executed
- Position updates
- Errors (if any)

### Position Monitor Shows
- Real-time prices
- Live P&L
- TP levels status
- Time in position

---

## ⚙️ Quick Settings

**Want faster/slower trading?**

Edit `.env`:
```env
# More aggressive
CVD_MIN_CONFIDENCE=0.70  # Lower threshold = more trades

# More conservative
CVD_MIN_CONFIDENCE=0.90  # Higher threshold = fewer trades

# Larger positions
MAX_POSITION_SIZE_PCT=5.0  # Up to 5% per trade

# More positions
MAX_POSITIONS=5  # Allow 5 concurrent positions
```

**Restart backend after changes!**

---

## 🐛 Quick Fixes

### "Backend won't start"
```bash
# Missing TA-Lib? Install it:
# Download from: https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
pip install TA_Lib-0.4.24-cp311-cp311-win_amd64.whl
```

### "Database error"
```bash
# Reinitialize database:
cd backend
python setup_db.py
```

### "No signals detected"
```
This is normal! Bot needs:
- Ranging market (not strong trends)
- 80%+ confidence setups
- May take 5-30 minutes to find signals

Lower threshold temporarily for testing:
CVD_MIN_CONFIDENCE=0.60
```

### "WebSocket disconnected"
```
- Backend may have crashed
- Check backend terminal for errors
- Restart backend
- Refresh frontend
```

---

## 🎓 Learning Path

**Day 1-3**: Watch and learn
- Don't change settings yet
- Observe what signals look like
- Note win rate
- Check P&L

**Day 4-7**: Optimize
- Adjust confidence thresholds
- Test different position sizes
- Review which signals win/lose

**Week 2+**: Scale up
- If win rate >65% and positive P&L
- Gradually increase position sizes
- Consider adding more strategies

---

## 💰 Going Live (Only After Success on Testnet!)

1. **Minimum Requirements**:
   - 2+ weeks testnet trading
   - 65%+ win rate
   - Consistent daily profits
   - Understand all controls

2. **Change to Live**:
   ```env
   TESTNET_MODE=false  # ⚠️ REAL MONEY!

   # Add REAL API keys:
   BYBIT_API_KEY=your_real_key
   BYBIT_API_SECRET=your_real_secret
   ```

3. **Start Small**:
   ```env
   MAX_POSITION_SIZE_PCT=1.0  # Just 1% per trade
   DAILY_LOSS_LIMIT_PCT=2.0   # Stop at -2% daily
   ```

4. **Scale Gradually**:
   - Start with $100-500
   - Increase slowly as confidence grows
   - Never risk more than you can afford to lose

---

## 📚 More Information

- **Full Documentation**: See `README.md`
- **Setup Guide**: See `QUICK_START.md`
- **Build Details**: See `BUILD_SUMMARY.md`
- **Development Plan**: See `DEVELOPMENT_PLAN.md`

---

## 🆘 Need Help?

1. Check backend logs in terminal
2. Check `backend/logs/superbot.log`
3. Try API docs: http://localhost:8000/docs
4. Review configuration in `.env`

---

## 🎉 You're Ready!

**Your bot is now**:
- ✅ Connected to exchange
- ✅ Scanning 200+ symbols
- ✅ Generating signals
- ✅ Opening positions automatically
- ✅ Managing risk

**Let it run and watch it work!** 🚀💰

---

**Remember**: Start on testnet, trade small, scale gradually!

Good luck making millions! 💰
