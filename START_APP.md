# 🚀 SuperBot - Quick Start Guide

## ✅ **Desktop App is Ready!**

Your professional trading desktop application (Alstom-style) is built and ready to launch.

---

## 🎯 Two Ways to Run

### Option 1: Without Database (Demo Mode - Fastest!)

The app can run in demo mode showing sample data:

```bash
# Just launch the desktop app
cd D:\Prabhakaran\AlgoT\superbot
python desktop_app.py
```

The desktop app will show:
- ✅ Professional interface
- ⚫ "Disconnected" status (no backend)
- Sample/empty data

### Option 2: With Full Backend (Production Mode)

For full functionality with live trading:

#### Step 1: Start PostgreSQL Database
```bash
# If using Docker:
cd D:\Prabhakaran\AlgoT\superbot
docker-compose up -d db redis

# Wait 10 seconds for startup
```

**OR install PostgreSQL manually** if you don't have Docker.

#### Step 2: Start Backend
```bash
cd D:\Prabhakaran\AlgoT\superbot\backend
set PYTHONPATH=%CD%
python run.py
```

You should see:
```
INFO: Uvicorn running on http://0.0.0.0:8000
INFO: Application startup complete
SuperBot ready! 🚀
```

#### Step 3: Launch Desktop App
```bash
# In a NEW terminal:
cd D:\Prabhakaran\AlgoT\superbot
python desktop_app.py
```

You should see:
- ✅ Professional Alstom-style interface
- 🟢 "Connected" status (backend connected)
- Real-time data

---

## 🖼️ What You'll See

### Main Window
- **Header**: Title, connection status, trading controls
- **4 Tabs**:
  1. 📊 **Overview** - Dashboard, Positions, Activity Log
  2. 📈 **Trading** - Charts for BTC/USDT, ETH/USDT
  3. 📉 **Analytics** - Performance metrics, Equity curve
  4. ⚙️ **Settings** - Configuration

### Trading Controls
- ▶ **Start Trading** (green)
- ⏸ **Pause Trading** (yellow)
- 🛑 **Emergency Stop** (red)

---

## 📦 Required Packages

Make sure you have these installed:

```bash
pip install tkinter requests matplotlib
```

(tkinter usually comes with Python)

---

## 🐛 Troubleshooting

### "Connection Error" on Desktop App
**Normal!** This just means backend isn't running. App still works in demo mode.

To fix:
1. Start PostgreSQL
2. Start backend (see Step 2 above)
3. Desktop app will auto-connect

### "Module not found"
```bash
pip install -r backend/requirements.txt
```

### Backend Won't Start
Check:
1. PostgreSQL is running (port 5432)
2. Config in `.env` is correct
3. Run: `cd backend && python setup_db.py`

---

## 🎨 Desktop App Features

✅ **Working Now**:
- Professional dark theme
- 3-level tab navigation
- Real-time updates (when connected)
- Position table
- Activity log
- Charts (placeholder)
- Trading controls

📝 **To Be Enhanced**:
- Live chart updates
- Real chart data rendering
- More symbols
- Export features

---

## 🚀 Easiest Start (Right Now!)

```bash
cd D:\Prabhakaran\AlgoT\superbot
python desktop_app.py
```

That's it! The desktop app will open even without the backend.

---

**Enjoy your professional trading desktop app! 🎉**
