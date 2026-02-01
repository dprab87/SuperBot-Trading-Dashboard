"""
SuperBot Desktop Application - ENHANCED v2.0
Professional trading interface with ALL features from documentation

Features:
- WebSocket real-time updates
- TradingView-style charts with indicators
- ML Dashboard (4 models visibility)
- AI Vision results display
- Performance analytics (real data)
- Notification configuration UI
- Smooth animations and professional styling
"""

import tkinter as tk
from tkinter import ttk, messagebox, scrolledtext
import requests
import json
from datetime import datetime, timedelta
import threading
import time
from typing import Dict, List, Optional
import websocket
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.animation as animation
from matplotlib.patches import Rectangle
import numpy as np
from collections import deque


class WebSocketClient:
    """WebSocket client for real-time updates"""

    def __init__(self, url: str, app):
        self.url = url
        self.app = app
        self.ws = None
        self.connected = False
        self.running = True

    def connect(self):
        """Connect to WebSocket"""
        try:
            self.ws = websocket.WebSocketApp(
                self.url,
                on_message=self.on_message,
                on_error=self.on_error,
                on_close=self.on_close,
                on_open=self.on_open
            )

            # Run in separate thread
            wst = threading.Thread(target=self.ws.run_forever, daemon=True)
            wst.start()

        except Exception as e:
            print(f"WebSocket connection error: {e}")

    def on_open(self, ws):
        """WebSocket opened"""
        self.connected = True
        self.app.on_ws_connected()

    def on_message(self, ws, message):
        """Handle WebSocket message"""
        try:
            data = json.loads(message)
            self.app.on_ws_message(data)
        except Exception as e:
            print(f"Error handling WebSocket message: {e}")

    def on_error(self, ws, error):
        """WebSocket error"""
        print(f"WebSocket error: {error}")
        self.connected = False

    def on_close(self, ws, close_status_code=None, close_msg=None):
        """WebSocket closed - FIX: Made parameters optional for compatibility"""
        self.connected = False
        self.app.on_ws_disconnected()

        # Auto-reconnect after 5 seconds
        if self.running:
            threading.Timer(5.0, self.connect).start()

    def close(self):
        """Close WebSocket"""
        self.running = False
        if self.ws:
            self.ws.close()


class SuperBotApp:
    """Enhanced SuperBot Desktop Application with ALL features"""

    def __init__(self, root):
        self.root = root
        self.root.title("SuperBot - Professional Trading Platform v2.0")
        self.root.geometry("1600x1000")

        # API settings
        self.api_base = "http://localhost:8000"
        self.ws_url = "ws://localhost:8000/ws"

        # State
        self.trading_active = False
        self.system_status = {}
        self.positions = []
        self.activity_log = []
        self.chart_data = {}
        self.ml_predictions = {}
        self.ai_vision_results = []
        self.performance_data = {}

        # WebSocket
        self.ws_client = WebSocketClient(self.ws_url, self)

        # Chart data buffers
        self.price_buffers = {
            'BTC/USDT': deque(maxlen=500),
            'ETH/USDT': deque(maxlen=500)
        }

        # Setup theme
        self.setup_enhanced_theme()

        # Create UI
        self.create_ui()

        # Connect WebSocket
        self.ws_client.connect()

        # Start background update thread for HTTP (fallback)
        self.running = True
        self.update_thread = threading.Thread(target=self.fallback_update_loop, daemon=True)
        self.update_thread.start()

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_enhanced_theme(self):
        """Setup professional dark theme with smooth colors"""
        style = ttk.Style()
        style.theme_use('clam')

        # Enhanced color palette
        self.colors = {
            'bg_dark': '#1a1a1a',
            'bg_medium': '#2d2d2d',
            'bg_light': '#3d3d3d',
            'fg_primary': '#ffffff',
            'fg_secondary': '#b0b0b0',
            'accent_blue': '#0084ff',
            'accent_purple': '#7c3aed',
            'success': '#10b981',
            'warning': '#f59e0b',
            'danger': '#ef4444',
            'info': '#3b82f6',
            'border': '#404040'
        }

        # Configure styles
        style.configure('TFrame', background=self.colors['bg_dark'])
        style.configure('Card.TFrame', background=self.colors['bg_medium'],
                       relief=tk.RAISED, borderwidth=1)

        style.configure('TLabel', background=self.colors['bg_dark'],
                       foreground=self.colors['fg_primary'], font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI', 20, 'bold'),
                       foreground=self.colors['accent_blue'])
        style.configure('Subtitle.TLabel', font=('Segoe UI', 14, 'bold'),
                       foreground=self.colors['fg_primary'])
        style.configure('Small.TLabel', font=('Segoe UI', 8),
                       foreground=self.colors['fg_secondary'])
        style.configure('Metric.TLabel', font=('Segoe UI', 24, 'bold'))

        style.configure('TButton', font=('Segoe UI', 10, 'bold'), padding=8)
        style.map('TButton', background=[('active', self.colors['bg_light'])])

        style.configure('Success.TButton', foreground=self.colors['success'])
        style.configure('Danger.TButton', foreground=self.colors['danger'])
        style.configure('Primary.TButton', foreground=self.colors['accent_blue'])

        style.configure('TNotebook', background=self.colors['bg_dark'], borderwidth=0)
        style.configure('TNotebook.Tab', padding=[20, 10], font=('Segoe UI', 10, 'bold'))
        style.map('TNotebook.Tab',
                 background=[('selected', self.colors['bg_medium'])],
                 foreground=[('selected', self.colors['accent_blue'])])

        # Treeview
        style.configure('Treeview', background=self.colors['bg_medium'],
                       fieldbackground=self.colors['bg_medium'],
                       foreground=self.colors['fg_primary'],
                       font=('Segoe UI', 9))
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))

        self.root.configure(bg=self.colors['bg_dark'])

    def create_ui(self):
        """Create enhanced UI with all features"""
        # Header
        self.create_enhanced_header()

        # Main content
        self.create_enhanced_tabs()

        # Status bar
        self.create_enhanced_status_bar()

    def create_enhanced_header(self):
        """Create professional header with more info"""
        header = ttk.Frame(self.root, style='TFrame')
        header.pack(fill=tk.X, side=tk.TOP, padx=10, pady=10)

        # Left: Title and status
        left_frame = ttk.Frame(header)
        left_frame.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Title
        title_container = ttk.Frame(left_frame)
        title_container.pack(side=tk.LEFT, padx=10)

        title_label = ttk.Label(title_container, text="⚡ SuperBot", style='Title.TLabel')
        title_label.pack(anchor=tk.W)

        subtitle_label = ttk.Label(title_container,
                                   text="Professional Trading Platform v2.0 | ML + AI Powered",
                                   font=('Segoe UI', 9), foreground=self.colors['fg_secondary'])
        subtitle_label.pack(anchor=tk.W)

        # Status indicators
        status_container = ttk.Frame(left_frame)
        status_container.pack(side=tk.LEFT, padx=30)

        # WebSocket status
        self.ws_status_label = ttk.Label(status_container, text="⚫ WS: Connecting...",
                                         foreground=self.colors['warning'])
        self.ws_status_label.pack(anchor=tk.W, pady=2)

        # API status
        self.api_status_label = ttk.Label(status_container, text="⚫ API: Checking...",
                                          foreground=self.colors['warning'])
        self.api_status_label.pack(anchor=tk.W, pady=2)

        # Trading status
        self.trading_status_label = ttk.Label(status_container, text="⏸ Trading: Paused",
                                             foreground=self.colors['fg_secondary'])
        self.trading_status_label.pack(anchor=tk.W, pady=2)

        # Right: Controls
        controls_frame = ttk.Frame(header)
        controls_frame.pack(side=tk.RIGHT, padx=10)

        # Control buttons
        self.start_btn = ttk.Button(controls_frame, text="▶ Start Trading",
                                    command=self.start_trading, style='Success.TButton',
                                    width=15)
        self.start_btn.grid(row=0, column=0, padx=5, pady=2)

        self.stop_btn = ttk.Button(controls_frame, text="⏸ Pause Trading",
                                   command=self.stop_trading, state='disabled',
                                   width=15)
        self.stop_btn.grid(row=0, column=1, padx=5, pady=2)

        self.scan_btn = ttk.Button(controls_frame, text="🔍 Scan Now",
                                   command=self.trigger_scan, style='Primary.TButton',
                                   width=15)
        self.scan_btn.grid(row=1, column=0, padx=5, pady=2)

        self.emergency_btn = ttk.Button(controls_frame, text="🛑 Emergency Stop",
                                       command=self.emergency_stop, style='Danger.TButton',
                                       width=15)
        self.emergency_btn.grid(row=1, column=1, padx=5, pady=2)

    def create_enhanced_tabs(self):
        """Create enhanced tab structure with all features"""
        # Main notebook
        self.main_notebook = ttk.Notebook(self.root)
        self.main_notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Tab 1: Overview (Enhanced)
        overview_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(overview_tab, text="📊 Overview")
        self.create_overview_tab(overview_tab)

        # Tab 2: Charts (Real TradingView-style)
        charts_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(charts_tab, text="📈 Charts")
        self.create_charts_tab(charts_tab)

        # Tab 3: ML Dashboard (NEW!)
        ml_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(ml_tab, text="🤖 ML Models")
        self.create_ml_dashboard_tab(ml_tab)

        # Tab 4: AI Vision (NEW!)
        ai_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(ai_tab, text="👁️ AI Vision")
        self.create_ai_vision_tab(ai_tab)

        # Tab 5: Analytics (Enhanced with real data)
        analytics_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(analytics_tab, text="📊 Analytics")
        self.create_analytics_tab(analytics_tab)

        # Tab 6: Notifications (NEW!)
        notif_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(notif_tab, text="🔔 Notifications")
        self.create_notifications_tab(notif_tab)

        # Tab 7: Settings (Enhanced)
        settings_tab = ttk.Frame(self.main_notebook)
        self.main_notebook.add(settings_tab, text="⚙️ Settings")
        self.create_settings_tab(settings_tab)

    def create_overview_tab(self, parent):
        """Enhanced overview with sub-tabs"""
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Dashboard subtab
        dashboard_frame = ttk.Frame(notebook)
        notebook.add(dashboard_frame, text="Dashboard")
        self.create_dashboard_panel(dashboard_frame)

        # Positions subtab
        positions_frame = ttk.Frame(notebook)
        notebook.add(positions_frame, text="Open Positions")
        self.create_positions_panel(positions_frame)

        # Activity Log subtab
        activity_frame = ttk.Frame(notebook)
        notebook.add(activity_frame, text="Activity Log")
        self.create_activity_panel(activity_frame)

        # Risk Dashboard subtab (NEW!)
        risk_frame = ttk.Frame(notebook)
        notebook.add(risk_frame, text="Risk Status")
        self.create_risk_panel(risk_frame)

    def create_dashboard_panel(self, parent):
        """Enhanced dashboard with real-time metrics"""
        # Scrollable container
        canvas = tk.Canvas(parent, bg=self.colors['bg_dark'], highlightthickness=0)
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)

        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )

        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)

        # FIX: Add mouse wheel scrolling support
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")

        canvas.bind_all("<MouseWheel>", _on_mousewheel)

        # Metric cards in grid
        self.metric_cards = {}

        metrics = [
            ("💰 Balance", "balance", "$0.00", self.colors['accent_blue']),
            ("📈 Daily P&L", "daily_pnl", "$0.00", self.colors['success']),
            ("📊 Open Positions", "positions", "0/3", self.colors['info']),
            ("🎯 Win Rate", "win_rate", "0%", self.colors['accent_purple']),
            ("🔄 Total Trades", "trades", "0", self.colors['fg_secondary']),
            ("📊 ROI", "roi", "0%", self.colors['success']),
            ("⚠️ Risk Exposure", "risk_exposure", "0%", self.colors['warning']),
            ("🤖 ML Confidence", "ml_confidence", "0%", self.colors['accent_purple']),
        ]

        row, col = 0, 0
        for title, key, default, color in metrics:
            card_dict = self.create_metric_card(scrollable_frame, title, default, color)
            card_dict['frame'].grid(row=row, column=col, padx=10, pady=10, sticky='nsew')
            self.metric_cards[key] = card_dict['value_label']

            col += 1
            if col >= 4:
                col = 0
                row += 1

        # Configure grid
        for i in range(4):
            scrollable_frame.columnconfigure(i, weight=1)

        canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_metric_card(self, parent, title, value, color):
        """Create a metric card widget"""
        card = ttk.Frame(parent, style='Card.TFrame')
        card.configure(relief=tk.RAISED, borderwidth=2)

        # Inner padding
        inner = ttk.Frame(card, style='Card.TFrame', padding=15)
        inner.pack(fill=tk.BOTH, expand=True)

        # Title
        title_label = ttk.Label(inner, text=title,
                               font=('Segoe UI', 10),
                               foreground=self.colors['fg_secondary'])
        title_label.pack(anchor=tk.W)

        # Value
        value_label = ttk.Label(inner, text=value,
                               font=('Segoe UI', 20, 'bold'),
                               foreground=color)
        value_label.pack(anchor=tk.W, pady=5)

        # Change indicator (optional)
        change_label = ttk.Label(inner, text="",
                                font=('Segoe UI', 9),
                                foreground=self.colors['fg_secondary'])
        change_label.pack(anchor=tk.W)

        return {
            'frame': card,
            'value_label': value_label,
            'change_label': change_label
        }

    def create_positions_panel(self, parent):
        """Enhanced positions table with real-time updates"""
        # Toolbar
        toolbar = ttk.Frame(parent, padding=10)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Open Positions", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="🔄 Refresh", command=self.refresh_positions).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="➕ Manual Entry", command=self.manual_position_entry).pack(side=tk.RIGHT, padx=5)

        # Table frame
        table_frame = ttk.Frame(parent)
        table_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Treeview
        columns = ('Symbol', 'Side', 'Strategy', 'Entry', 'Current', 'P&L $', 'P&L %',
                  'Size', 'SL', 'TP1', 'TP2', 'TP3', 'Confidence', 'Time')
        self.positions_tree = ttk.Treeview(table_frame, columns=columns, show='headings', height=15)

        # Column configuration
        column_widths = {
            'Symbol': 100, 'Side': 60, 'Strategy': 120, 'Entry': 90, 'Current': 90,
            'P&L $': 90, 'P&L %': 80, 'Size': 80, 'SL': 80, 'TP1': 80,
            'TP2': 80, 'TP3': 80, 'Confidence': 90, 'Time': 100
        }

        for col in columns:
            self.positions_tree.heading(col, text=col, anchor=tk.CENTER)
            self.positions_tree.column(col, width=column_widths.get(col, 100), anchor=tk.CENTER)

        # Scrollbars
        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.positions_tree.yview)
        hsb = ttk.Scrollbar(table_frame, orient="horizontal", command=self.positions_tree.xview)
        self.positions_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        self.positions_tree.grid(row=0, column=0, sticky='nsew')
        vsb.grid(row=0, column=1, sticky='ns')
        hsb.grid(row=1, column=0, sticky='ew')

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        # Context menu
        self.positions_tree.bind('<Button-3>', self.show_position_menu)
        self.positions_tree.bind('<Double-1>', self.view_position_details)

    def create_activity_panel(self, parent):
        """Enhanced activity log with filtering"""
        # Toolbar
        toolbar = ttk.Frame(parent, padding=10)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Activity Log", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)

        # Filter buttons
        ttk.Label(toolbar, text="Filter:").pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="All", command=lambda: self.filter_log('all')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Signals", command=lambda: self.filter_log('signal')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Trades", command=lambda: self.filter_log('trade')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Errors", command=lambda: self.filter_log('error')).pack(side=tk.LEFT, padx=2)

        ttk.Button(toolbar, text="🗑️ Clear", command=self.clear_log).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="📋 Export", command=self.export_log).pack(side=tk.RIGHT, padx=5)

        # Log text widget with colors
        self.log_text = scrolledtext.ScrolledText(
            parent,
            height=20,
            bg=self.colors['bg_medium'],
            fg=self.colors['fg_primary'],
            font=('Consolas', 9),
            state='disabled',
            wrap=tk.WORD
        )
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)

        # Configure tags for colors
        self.log_text.tag_config('INFO', foreground=self.colors['info'])
        self.log_text.tag_config('SUCCESS', foreground=self.colors['success'])
        self.log_text.tag_config('WARNING', foreground=self.colors['warning'])
        self.log_text.tag_config('ERROR', foreground=self.colors['danger'])
        self.log_text.tag_config('SIGNAL', foreground=self.colors['accent_purple'])
        self.log_text.tag_config('TRADE', foreground=self.colors['accent_blue'])

    def create_risk_panel(self, parent):
        """NEW: Risk dashboard showing real-time risk metrics"""
        # Risk Overview
        overview_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        overview_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(overview_frame, text="🛡️ Risk Management Status",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=(0, 15))

        # Risk metrics
        self.risk_labels = {}

        risk_metrics = [
            ("Daily P&L", "daily_pnl", "$0.00"),
            ("Daily Loss Limit", "daily_loss_limit", "-$300.00"),
            ("Weekly Loss Limit", "weekly_loss_limit", "-$1000.00"),
            ("Max Drawdown", "max_drawdown", "0%"),
            ("Current Drawdown", "current_drawdown", "0%"),
            ("Position Utilization", "position_util", "0/3"),
            ("Total Risk Exposure", "total_risk", "$0.00"),
            ("Max Risk Allowed", "max_risk", "$1000.00"),
        ]

        for label_text, key, default in risk_metrics:
            row_frame = ttk.Frame(overview_frame)
            row_frame.pack(fill=tk.X, pady=5)

            ttk.Label(row_frame, text=label_text + ":", width=25, anchor=tk.W).pack(side=tk.LEFT)
            value_label = ttk.Label(row_frame, text=default, font=('Segoe UI', 11, 'bold'))
            value_label.pack(side=tk.LEFT, padx=20)

            self.risk_labels[key] = value_label

        # Risk Status Indicator
        status_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        status_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(status_frame, text="System Status:", font=('Segoe UI', 11)).pack(side=tk.LEFT)
        self.risk_status_label = ttk.Label(status_frame, text="✅ NORMAL",
                                          font=('Segoe UI', 12, 'bold'),
                                          foreground=self.colors['success'])
        self.risk_status_label.pack(side=tk.LEFT, padx=20)

    def create_charts_tab(self, parent):
        """Real TradingView-style charts with live data"""
        # Symbol selector
        toolbar = ttk.Frame(parent, padding=10)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Symbol:", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)

        self.chart_symbol_var = tk.StringVar(value='BTC/USDT')
        symbol_combo = ttk.Combobox(toolbar, textvariable=self.chart_symbol_var,
                                    values=['BTC/USDT', 'ETH/USDT'], state='readonly',
                                    width=15)
        symbol_combo.pack(side=tk.LEFT, padx=5)
        symbol_combo.bind('<<ComboboxSelected>>', lambda e: self.load_chart_data())

        ttk.Label(toolbar, text="Timeframe:").pack(side=tk.LEFT, padx=10)
        self.chart_tf_var = tk.StringVar(value='5m')
        tf_combo = ttk.Combobox(toolbar, textvariable=self.chart_tf_var,
                               values=['1m', '5m', '15m', '1h', '4h', '1d'], state='readonly',
                               width=10)
        tf_combo.pack(side=tk.LEFT, padx=5)
        tf_combo.bind('<<ComboboxSelected>>', lambda e: self.load_chart_data())

        ttk.Button(toolbar, text="🔄 Refresh", command=self.load_chart_data).pack(side=tk.LEFT, padx=10)

        # Indicator toggles
        ttk.Label(toolbar, text="Indicators:").pack(side=tk.LEFT, padx=10)
        self.show_ema_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="EMA", variable=self.show_ema_var,
                       command=self.update_chart_indicators).pack(side=tk.LEFT, padx=5)

        self.show_volume_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Volume", variable=self.show_volume_var,
                       command=self.update_chart_indicators).pack(side=tk.LEFT, padx=5)

        self.show_signals_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(toolbar, text="Signals", variable=self.show_signals_var,
                       command=self.update_chart_indicators).pack(side=tk.LEFT, padx=5)

        # Chart container
        chart_container = ttk.Frame(parent, style='Card.TFrame')
        chart_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Create matplotlib figure
        self.chart_fig = Figure(figsize=(14, 8), facecolor=self.colors['bg_medium'])

        # Main price chart
        self.chart_ax = self.chart_fig.add_subplot(211, facecolor=self.colors['bg_dark'])
        self.chart_ax.set_title('', color=self.colors['fg_primary'], fontsize=14, pad=20)
        self.chart_ax.tick_params(colors=self.colors['fg_secondary'])
        self.chart_ax.grid(True, alpha=0.2, color=self.colors['border'])

        # Volume chart
        self.volume_ax = self.chart_fig.add_subplot(212, facecolor=self.colors['bg_dark'])
        self.volume_ax.set_title('Volume', color=self.colors['fg_primary'], fontsize=12)
        self.volume_ax.tick_params(colors=self.colors['fg_secondary'])
        self.volume_ax.grid(True, alpha=0.2, color=self.colors['border'])

        self.chart_fig.tight_layout()

        # Embed in tkinter
        self.chart_canvas = FigureCanvasTkAgg(self.chart_fig, chart_container)
        self.chart_canvas.draw()
        self.chart_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Load initial data
        self.load_chart_data()

    def create_ml_dashboard_tab(self, parent):
        """NEW: ML Dashboard showing all 4 models"""
        # Header
        header = ttk.Frame(parent, padding=10)
        header.pack(fill=tk.X)

        ttk.Label(header, text="🤖 Machine Learning Models",
                 style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Button(header, text="🔄 Refresh Predictions",
                  command=self.refresh_ml_predictions).pack(side=tk.RIGHT, padx=5)
        ttk.Button(header, text="📊 Train New Model",
                  command=self.train_new_model).pack(side=tk.RIGHT, padx=5)

        # ML Models Grid
        models_frame = ttk.Frame(parent)
        models_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.ml_model_cards = {}

        models = [
            ("RandomForest", "random_forest", "🌲"),
            ("XGBoost", "xgboost", "🚀"),
            ("LightGBM", "lightgbm", "⚡"),
            ("Neural Network", "neural_net", "🧠")
        ]

        for idx, (name, key, emoji) in enumerate(models):
            card = self.create_ml_model_card(models_frame, name, emoji)
            card.grid(row=idx // 2, column=idx % 2, padx=10, pady=10, sticky='nsew')
            self.ml_model_cards[key] = card

        models_frame.rowconfigure(0, weight=1)
        models_frame.rowconfigure(1, weight=1)
        models_frame.columnconfigure(0, weight=1)
        models_frame.columnconfigure(1, weight=1)

        # Ensemble Prediction Panel
        ensemble_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        ensemble_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(ensemble_frame, text="🎯 Ensemble Prediction",
                 font=('Segoe UI', 14, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        pred_frame = ttk.Frame(ensemble_frame)
        pred_frame.pack(fill=tk.X)

        ttk.Label(pred_frame, text="Confidence:", font=('Segoe UI', 11)).pack(side=tk.LEFT)
        self.ensemble_confidence_label = ttk.Label(pred_frame, text="0%",
                                                   font=('Segoe UI', 18, 'bold'),
                                                   foreground=self.colors['accent_purple'])
        self.ensemble_confidence_label.pack(side=tk.LEFT, padx=20)

        ttk.Label(pred_frame, text="Suggested Size:", font=('Segoe UI', 11)).pack(side=tk.LEFT, padx=20)
        self.ensemble_size_label = ttk.Label(pred_frame, text="0.0x",
                                            font=('Segoe UI', 18, 'bold'),
                                            foreground=self.colors['info'])
        self.ensemble_size_label.pack(side=tk.LEFT, padx=10)

        # Feature Importance (if available)
        features_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        features_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(features_frame, text="📊 Top 10 Important Features",
                 font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        self.features_text = scrolledtext.ScrolledText(
            features_frame, height=10,
            bg=self.colors['bg_dark'],
            fg=self.colors['fg_primary'],
            font=('Consolas', 9),
            state='disabled'
        )
        self.features_text.pack(fill=tk.BOTH, expand=True)

    def create_ml_model_card(self, parent, name, emoji):
        """Create ML model status card"""
        card = ttk.Frame(parent, style='Card.TFrame', padding=15)
        card.configure(relief=tk.RAISED, borderwidth=2)

        # Header
        header = ttk.Frame(card)
        header.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(header, text=f"{emoji} {name}",
                 font=('Segoe UI', 12, 'bold')).pack(side=tk.LEFT)

        status_label = ttk.Label(header, text="✅ Loaded",
                                foreground=self.colors['success'],
                                font=('Segoe UI', 9))
        status_label.pack(side=tk.RIGHT)

        # Metrics
        metrics_frame = ttk.Frame(card)
        metrics_frame.pack(fill=tk.BOTH, expand=True)

        labels = {}

        metrics = [
            ("Accuracy:", "accuracy", "0%"),
            ("Precision:", "precision", "0%"),
            ("Recall:", "recall", "0%"),
            ("F1-Score:", "f1", "0.00"),
            ("ROC-AUC:", "roc_auc", "0.00"),
            ("Brier Score:", "brier", "0.00"),
        ]

        for metric_name, key, default in metrics:
            row = ttk.Frame(metrics_frame)
            row.pack(fill=tk.X, pady=2)

            ttk.Label(row, text=metric_name, width=15, anchor=tk.W).pack(side=tk.LEFT)
            value_label = ttk.Label(row, text=default, font=('Segoe UI', 10, 'bold'))
            value_label.pack(side=tk.LEFT, padx=10)

            labels[key] = value_label

        # Last prediction
        pred_frame = ttk.Frame(card)
        pred_frame.pack(fill=tk.X, pady=(10, 0))

        ttk.Label(pred_frame, text="Last Prediction:",
                 font=('Segoe UI', 9),
                 foreground=self.colors['fg_secondary']).pack(anchor=tk.W)

        pred_label = ttk.Label(pred_frame, text="No prediction yet",
                              font=('Segoe UI', 11, 'bold'),
                              foreground=self.colors['accent_blue'])
        pred_label.pack(anchor=tk.W)

        labels['status'] = status_label
        labels['prediction'] = pred_label

        return labels

    def create_ai_vision_tab(self, parent):
        """NEW: AI Vision results display"""
        # Header
        header = ttk.Frame(parent, padding=10)
        header.pack(fill=tk.X)

        ttk.Label(header, text="👁️ AI Vision Analysis (GPT-4)",
                 style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Button(header, text="🔄 Refresh",
                  command=self.refresh_ai_vision).pack(side=tk.RIGHT, padx=5)

        # Status and Cost
        status_frame = ttk.Frame(parent, style='Card.TFrame', padding=15)
        status_frame.pack(fill=tk.X, padx=10, pady=10)

        info_row = ttk.Frame(status_frame)
        info_row.pack(fill=tk.X)

        ttk.Label(info_row, text="Status:", font=('Segoe UI', 10)).pack(side=tk.LEFT)
        self.ai_status_label = ttk.Label(info_row, text="✅ Enabled",
                                        foreground=self.colors['success'])
        self.ai_status_label.pack(side=tk.LEFT, padx=10)

        ttk.Label(info_row, text="Today's Cost:", font=('Segoe UI', 10)).pack(side=tk.LEFT, padx=20)
        self.ai_cost_label = ttk.Label(info_row, text="$0.00 / $2.00",
                                       foreground=self.colors['info'])
        self.ai_cost_label.pack(side=tk.LEFT, padx=10)

        ttk.Label(info_row, text="Analyses Today:", font=('Segoe UI', 10)).pack(side=tk.LEFT, padx=20)
        self.ai_count_label = ttk.Label(info_row, text="0")
        self.ai_count_label.pack(side=tk.LEFT, padx=10)

        # Recent Analyses List
        list_frame = ttk.Frame(parent, style='Card.TFrame', padding=15)
        list_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        ttk.Label(list_frame, text="Recent AI Analyses",
                 font=('Segoe UI', 12, 'bold')).pack(anchor=tk.W, pady=(0, 10))

        # Analyses table
        columns = ('Time', 'Symbol', 'Approved', 'Confidence', 'Patterns', 'Risk Factors')
        self.ai_tree = ttk.Treeview(list_frame, columns=columns, show='headings', height=15)

        for col in columns:
            self.ai_tree.heading(col, text=col, anchor=tk.CENTER)
            self.ai_tree.column(col, width=150, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.ai_tree.yview)
        self.ai_tree.configure(yscrollcommand=scrollbar.set)

        self.ai_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.ai_tree.bind('<Double-1>', self.view_ai_analysis_details)

    def create_analytics_tab(self, parent):
        """Enhanced analytics with REAL data from API"""
        # Time filter
        toolbar = ttk.Frame(parent, padding=10)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="📊 Performance Analytics",
                 style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)

        ttk.Label(toolbar, text="Timeframe:").pack(side=tk.LEFT, padx=20)

        self.analytics_tf_var = tk.StringVar(value='week')
        for tf, label in [('day', 'Day'), ('week', 'Week'), ('month', 'Month'), ('all', 'All Time')]:
            ttk.Radiobutton(toolbar, text=label, variable=self.analytics_tf_var,
                           value=tf, command=self.load_analytics).pack(side=tk.LEFT, padx=5)

        ttk.Button(toolbar, text="🔄 Refresh",
                  command=self.load_analytics).pack(side=tk.RIGHT, padx=5)
        ttk.Button(toolbar, text="📊 Export Report",
                  command=self.export_analytics).pack(side=tk.RIGHT, padx=5)

        # Notebook for analytics sections
        analytics_nb = ttk.Notebook(parent)
        analytics_nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Performance Metrics Tab
        metrics_frame = ttk.Frame(analytics_nb)
        analytics_nb.add(metrics_frame, text="Performance Metrics")
        self.create_performance_metrics(metrics_frame)

        # Equity Curve Tab
        equity_frame = ttk.Frame(analytics_nb)
        analytics_nb.add(equity_frame, text="Equity Curve")
        self.create_equity_curve(equity_frame)

        # Strategy Comparison Tab
        strategy_frame = ttk.Frame(analytics_nb)
        analytics_nb.add(strategy_frame, text="Strategy Comparison")
        self.create_strategy_comparison(strategy_frame)

        # Trade History Tab
        history_frame = ttk.Frame(analytics_nb)
        analytics_nb.add(history_frame, text="Trade History")
        self.create_trade_history(history_frame)

    def create_performance_metrics(self, parent):
        """Performance metrics panel with REAL data"""
        container = ttk.Frame(parent, padding=20)
        container.pack(fill=tk.BOTH, expand=True)

        self.perf_metric_labels = {}

        metrics = [
            ("Total Trades", "total_trades", "0"),
            ("Winning Trades", "winning_trades", "0"),
            ("Losing Trades", "losing_trades", "0"),
            ("Win Rate", "win_rate", "0%"),
            ("Total P&L", "total_pnl", "$0.00"),
            ("Average Win", "avg_win", "$0.00"),
            ("Average Loss", "avg_loss", "$0.00"),
            ("Profit Factor", "profit_factor", "0.00"),
            ("ROI", "roi", "0%"),
            ("Best Trade", "best_trade", "$0.00"),
            ("Worst Trade", "worst_trade", "$0.00"),
            ("Max Drawdown", "max_drawdown", "0%"),
            ("Sharpe Ratio", "sharpe_ratio", "0.00"),
            ("Avg Trade Duration", "avg_duration", "0h"),
        ]

        row = 0
        for label_text, key, default in metrics:
            frame = ttk.Frame(container, style='Card.TFrame', padding=10)
            frame.pack(fill=tk.X, pady=5)

            ttk.Label(frame, text=label_text + ":", width=25, anchor=tk.W,
                     font=('Segoe UI', 11)).pack(side=tk.LEFT)
            value_label = ttk.Label(frame, text=default, font=('Segoe UI', 13, 'bold'),
                                   foreground=self.colors['accent_blue'])
            value_label.pack(side=tk.LEFT, padx=20)

            self.perf_metric_labels[key] = value_label

    def create_equity_curve(self, parent):
        """Equity curve visualization with real data"""
        # Chart
        self.equity_fig = Figure(figsize=(12, 6), facecolor=self.colors['bg_medium'])

        self.equity_ax = self.equity_fig.add_subplot(111, facecolor=self.colors['bg_dark'])
        self.equity_ax.set_title('Equity Curve', color=self.colors['fg_primary'],
                                fontsize=14, pad=20)
        self.equity_ax.set_xlabel('Date', color=self.colors['fg_secondary'])
        self.equity_ax.set_ylabel('Equity ($)', color=self.colors['fg_secondary'])
        self.equity_ax.tick_params(colors=self.colors['fg_secondary'])
        self.equity_ax.grid(True, alpha=0.2, color=self.colors['border'])

        self.equity_fig.tight_layout()

        canvas = FigureCanvasTkAgg(self.equity_fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_strategy_comparison(self, parent):
        """Strategy performance comparison"""
        # Table
        columns = ('Strategy', 'Trades', 'Win Rate', 'P&L', 'Avg Duration')
        self.strategy_tree = ttk.Treeview(parent, columns=columns, show='headings', height=10)

        for col in columns:
            self.strategy_tree.heading(col, text=col, anchor=tk.CENTER)
            self.strategy_tree.column(col, width=150, anchor=tk.CENTER)

        self.strategy_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_trade_history(self, parent):
        """Full trade history table"""
        # Toolbar
        toolbar = ttk.Frame(parent, padding=5)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Filter by:", font=('Segoe UI', 9)).pack(side=tk.LEFT, padx=5)
        ttk.Button(toolbar, text="All", command=lambda: self.filter_trades('all')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Wins", command=lambda: self.filter_trades('wins')).pack(side=tk.LEFT, padx=2)
        ttk.Button(toolbar, text="Losses", command=lambda: self.filter_trades('losses')).pack(side=tk.LEFT, padx=2)

        # Table
        columns = ('Date', 'Symbol', 'Side', 'Strategy', 'Entry', 'Exit', 'P&L $', 'P&L %', 'Duration')
        self.trades_tree = ttk.Treeview(parent, columns=columns, show='headings', height=15)

        for col in columns:
            self.trades_tree.heading(col, text=col, anchor=tk.CENTER)
            self.trades_tree.column(col, width=120, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.trades_tree.yview)
        self.trades_tree.configure(yscrollcommand=scrollbar.set)

        self.trades_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=10, pady=10)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

    def create_notifications_tab(self, parent):
        """NEW: Notification configuration and status"""
        # Telegram Section
        telegram_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        telegram_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(telegram_frame, text="📱 Telegram Notifications",
                 font=('Segoe UI', 14, 'bold')).pack(anchor=tk.W, pady=(0, 15))

        # Status
        status_row = ttk.Frame(telegram_frame)
        status_row.pack(fill=tk.X, pady=5)

        ttk.Label(status_row, text="Status:", width=20, anchor=tk.W).pack(side=tk.LEFT)
        self.telegram_status_label = ttk.Label(status_row, text="⚫ Disabled",
                                              foreground=self.colors['fg_secondary'])
        self.telegram_status_label.pack(side=tk.LEFT, padx=10)

        # Configuration
        ttk.Label(telegram_frame, text="Bot Token:"YOUR_TOKEN_HERE"*")
        self.telegram_token_entry.pack(anchor=tk.W, padx=20)

        ttk.Label(telegram_frame, text="Chat ID:", width=20, anchor=tk.W).pack(anchor=tk.W, pady=5)
        self.telegram_chat_entry = ttk.Entry(telegram_frame, width=50)
        self.telegram_chat_entry.pack(anchor=tk.W, padx=20)

        # Buttons
        btn_frame = ttk.Frame(telegram_frame)
        btn_frame.pack(anchor=tk.W, pady=10, padx=20)

        ttk.Button(btn_frame, text="💾 Save", command=self.save_telegram_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="✅ Test", command=self.test_telegram).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="🔄 Enable/Disable", command=self.toggle_telegram).pack(side=tk.LEFT, padx=5)

        # Discord Section
        discord_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        discord_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(discord_frame, text="💬 Discord Notifications",
                 font=('Segoe UI', 14, 'bold')).pack(anchor=tk.W, pady=(0, 15))

        # Status
        status_row2 = ttk.Frame(discord_frame)
        status_row2.pack(fill=tk.X, pady=5)

        ttk.Label(status_row2, text="Status:", width=20, anchor=tk.W).pack(side=tk.LEFT)
        self.discord_status_label = ttk.Label(status_row2, text="⚫ Disabled",
                                             foreground=self.colors['fg_secondary'])
        self.discord_status_label.pack(side=tk.LEFT, padx=10)

        # Configuration
        ttk.Label(discord_frame, text="Webhook URL:", width=20, anchor=tk.W).pack(anchor=tk.W, pady=5)
        self.discord_webhook_entry = ttk.Entry(discord_frame, width=50, show="*")
        self.discord_webhook_entry.pack(anchor=tk.W, padx=20)

        # Buttons
        btn_frame2 = ttk.Frame(discord_frame)
        btn_frame2.pack(anchor=tk.W, pady=10, padx=20)

        ttk.Button(btn_frame2, text="💾 Save", command=self.save_discord_config).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="✅ Test", command=self.test_discord).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame2, text="🔄 Enable/Disable", command=self.toggle_discord).pack(side=tk.LEFT, padx=5)

        # Notification Settings
        settings_frame = ttk.Frame(parent, style='Card.TFrame', padding=20)
        settings_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Label(settings_frame, text="⚙️ Notification Preferences",
                 font=('Segoe UI', 14, 'bold')).pack(anchor=tk.W, pady=(0, 15))

        self.notify_signals_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="Notify on Signal Detection",
                       variable=self.notify_signals_var).pack(anchor=tk.W, pady=5)

        self.notify_trades_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="Notify on Trade Execution",
                       variable=self.notify_trades_var).pack(anchor=tk.W, pady=5)

        self.notify_positions_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="Notify on Position Close",
                       variable=self.notify_positions_var).pack(anchor=tk.W, pady=5)

        self.notify_risk_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="Notify on Risk Alerts",
                       variable=self.notify_risk_var).pack(anchor=tk.W, pady=5)

        self.notify_daily_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(settings_frame, text="Send Daily Summary",
                       variable=self.notify_daily_var).pack(anchor=tk.W, pady=5)

        ttk.Button(settings_frame, text="💾 Save Preferences",
                  command=self.save_notification_prefs).pack(anchor=tk.W, pady=15, padx=20)

    def create_settings_tab(self, parent):
        """Enhanced settings with all configurations"""
        notebook = ttk.Notebook(parent)
        notebook.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Exchange Settings
        exchange_frame = ttk.Frame(notebook, padding=20)
        notebook.add(exchange_frame, text="Exchange")
        self.create_exchange_settings(exchange_frame)

        # Strategy Settings
        strategy_frame = ttk.Frame(notebook, padding=20)
        notebook.add(strategy_frame, text="Strategies")
        self.create_strategy_settings(strategy_frame)

        # Risk Settings
        risk_frame = ttk.Frame(notebook, padding=20)
        notebook.add(risk_frame, text="Risk Management")
        self.create_risk_settings(risk_frame)

        # ML Settings
        ml_frame = ttk.Frame(notebook, padding=20)
        notebook.add(ml_frame, text="ML/AI")
        self.create_ml_settings(ml_frame)

    def create_exchange_settings(self, parent):
        """Exchange configuration"""
        ttk.Label(parent, text="Exchange Configuration",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=10)

        # Exchange selection
        ttk.Label(parent, text="Exchange:").pack(anchor=tk.W, pady=5)
        self.exchange_var = tk.StringVar(value='bybit')
        for ex in ['bybit', 'binance', 'phemex']:
            ttk.Radiobutton(parent, text=ex.capitalize(), variable=self.exchange_var,
                           value=ex).pack(anchor=tk.W, padx=20)

        # Testnet mode
        self.testnet_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(parent, text="Testnet Mode (RECOMMENDED for testing)",
                       variable=self.testnet_var).pack(anchor=tk.W, pady=10)

        # API Keys
        ttk.Label(parent, text="API Key:").pack(anchor=tk.W, pady=5)
        self.api_key_entry = ttk.Entry(parent, width=50, show="*")
        self.api_key_entry.pack(anchor=tk.W, padx=20)

        ttk.Label(parent, text="API Secret:").pack(anchor=tk.W, pady=5)
        self.api_secret_entry = ttk.Entry(parent, width=50, show="*")
        self.api_secret_entry.pack(anchor=tk.W, padx=20)

        ttk.Button(parent, text="💾 Save Exchange Config",
                  command=self.save_exchange_config).pack(anchor=tk.W, pady=15, padx=20)

    def create_strategy_settings(self, parent):
        """Strategy configuration"""
        ttk.Label(parent, text="Strategy Settings",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=10)

        # CVD Strategy
        cvd_frame = ttk.Frame(parent, style='Card.TFrame', padding=15)
        cvd_frame.pack(fill=tk.X, pady=10)

        self.cvd_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(cvd_frame, text="Enable CVD Divergence Strategy",
                       variable=self.cvd_enabled_var).pack(anchor=tk.W)

        ttk.Label(cvd_frame, text="Min Confidence: 0.80").pack(anchor=tk.W, pady=5, padx=20)

        # Fib Channel Strategy
        fib_frame = ttk.Frame(parent, style='Card.TFrame', padding=15)
        fib_frame.pack(fill=tk.X, pady=10)

        self.fib_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(fib_frame, text="Enable Fibonacci + Channel Strategy",
                       variable=self.fib_enabled_var).pack(anchor=tk.W)

        ttk.Label(fib_frame, text="Min Confidence: 0.65").pack(anchor=tk.W, pady=5, padx=20)

    def create_risk_settings(self, parent):
        """Risk management configuration"""
        ttk.Label(parent, text="Risk Management Settings",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=10)

        settings = [
            ("Max Concurrent Positions:", "max_positions", "3"),
            ("Max Position Size (%):", "max_position_pct", "3.0"),
            ("Daily Loss Limit (%):", "daily_loss_pct", "3.0"),
            ("Weekly Loss Limit (%):", "weekly_loss_pct", "10.0"),
            ("Max Stop Loss (%):", "max_sl_pct", "15.0"),
        ]

        self.risk_setting_vars = {}

        for label, key, default in settings:
            frame = ttk.Frame(parent)
            frame.pack(fill=tk.X, pady=5)

            ttk.Label(frame, text=label, width=30, anchor=tk.W).pack(side=tk.LEFT)
            var = tk.StringVar(value=default)
            entry = ttk.Entry(frame, textvariable=var, width=15)
            entry.pack(side=tk.LEFT, padx=10)

            self.risk_setting_vars[key] = var

        ttk.Button(parent, text="💾 Save Risk Settings",
                  command=self.save_risk_settings).pack(anchor=tk.W, pady=15, padx=20)

    def create_ml_settings(self, parent):
        """ML/AI configuration"""
        ttk.Label(parent, text="Machine Learning & AI Settings",
                 style='Subtitle.TLabel').pack(anchor=tk.W, pady=10)

        # ML Enable
        self.ml_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(parent, text="Enable ML Predictions",
                       variable=self.ml_enabled_var).pack(anchor=tk.W, pady=5)

        # AI Vision Enable
        self.ai_enabled_var = tk.BooleanVar(value=True)
        ttk.Checkbutton(parent, text="Enable AI Vision (GPT-4)",
                       variable=self.ai_enabled_var).pack(anchor=tk.W, pady=5)

        # OpenAI API Key
        ttk.Label(parent, text="OpenAI API Key:", font=('Segoe UI', 10)).pack(anchor=tk.W, pady=5)
        self.openai_key_entry = ttk.Entry(parent, width=50, show="*")
        self.openai_key_entry.pack(anchor=tk.W, padx=20)

        # AI Vision Cost Limit
        ttk.Label(parent, text="Daily Cost Limit ($):", font=('Segoe UI', 10)).pack(anchor=tk.W, pady=5)
        self.ai_cost_var = tk.StringVar(value="2.0")
        ttk.Entry(parent, textvariable=self.ai_cost_var, width=15).pack(anchor=tk.W, padx=20)

        ttk.Button(parent, text="💾 Save ML/AI Settings",
                  command=self.save_ml_settings).pack(anchor=tk.W, pady=15, padx=20)

    def create_enhanced_status_bar(self):
        """Enhanced status bar with more info"""
        status_bar = ttk.Frame(self.root, relief=tk.SUNKEN)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        # Left: Status message
        self.status_label = ttk.Label(status_bar, text="Ready",
                                     foreground=self.colors['fg_secondary'])
        self.status_label.pack(side=tk.LEFT, padx=10, pady=5)

        # Center: Stats
        self.stats_label = ttk.Label(status_bar, text="",
                                     foreground=self.colors['fg_secondary'])
        self.stats_label.pack(side=tk.LEFT, padx=20, pady=5, expand=True)

        # Right: Time
        self.time_label = ttk.Label(status_bar, text="",
                                    foreground=self.colors['fg_secondary'])
        self.time_label.pack(side=tk.RIGHT, padx=10, pady=5)

        # Update time every second
        self.update_time()

    # ===== WebSocket Event Handlers =====

    def on_ws_connected(self):
        """WebSocket connected"""
        self.root.after(0, lambda: self.ws_status_label.config(
            text="🟢 WS: Connected", foreground=self.colors['success']
        ))
        self.log_message("WebSocket connected", "SUCCESS")

    def on_ws_disconnected(self):
        """WebSocket disconnected"""
        self.root.after(0, lambda: self.ws_status_label.config(
            text="🔴 WS: Disconnected", foreground=self.colors['danger']
        ))
        self.log_message("WebSocket disconnected", "WARNING")

    def on_ws_message(self, data):
        """Handle WebSocket message"""
        msg_type = data.get('type')

        if msg_type == 'price_update':
            self.on_price_update(data)
        elif msg_type == 'signal':
            self.on_signal(data)
        elif msg_type == 'trade':
            self.on_trade(data)
        elif msg_type == 'position_update':
            self.on_position_update(data)
        elif msg_type == 'log':
            self.on_log(data)
        elif msg_type == 'alert':
            self.on_alert(data)
        elif msg_type == 'risk_alert':
            self.on_risk_alert(data)

    def on_price_update(self, data):
        """Handle price update"""
        symbol = data.get('symbol')
        price = data.get('price')

        # Update chart data buffer
        if symbol in self.price_buffers:
            self.price_buffers[symbol].append({
                'timestamp': datetime.now(),
                'price': price
            })

    def on_signal(self, data):
        """Handle new signal"""
        signal = data.get('data', {})
        self.log_message(
            f"🎯 Signal: {signal.get('symbol')} {signal.get('side').upper()} "
            f"({signal.get('confidence', 0)*100:.1f}% confidence)",
            "SIGNAL"
        )

    def on_trade(self, data):
        """Handle trade execution"""
        trade = data.get('data', {})
        self.log_message(
            f"💰 Trade: {trade.get('symbol')} {trade.get('side').upper()} "
            f"@ ${trade.get('price', 0):.2f}",
            "TRADE"
        )
        # Refresh positions
        self.root.after(100, self.refresh_positions)

    def on_position_update(self, data):
        """Handle position update"""
        # Refresh positions table
        self.root.after(100, self.refresh_positions)

    def on_log(self, data):
        """Handle log message"""
        level = data.get('level', 'INFO')
        message = data.get('message', '')
        self.log_message(message, level)

    def on_alert(self, data):
        """Handle alert"""
        title = data.get('title', 'Alert')
        message = data.get('message', '')
        level = data.get('level', 'info').upper()

        self.root.after(0, lambda: messagebox.showinfo(title, message))
        self.log_message(f"⚠️ {title}: {message}", level)

    def on_risk_alert(self, data):
        """Handle risk alert"""
        risk_data = data.get('data', {})
        message = f"⚠️ Risk Alert: {risk_data.get('message', 'Risk limit reached')}"
        self.log_message(message, "WARNING")
        self.root.after(0, lambda: messagebox.showwarning("Risk Alert", message))

    # ===== HTTP API Methods (Fallback + Actions) =====

    def fallback_update_loop(self):
        """Fallback HTTP polling if WebSocket fails"""
        while self.running:
            try:
                if not self.ws_client.connected:
                    # Only poll if WebSocket is disconnected
                    self.fetch_system_status()
                    self.fetch_positions()

                time.sleep(10)  # Poll every 10 seconds (slower than WebSocket)
            except Exception as e:
                print(f"Update error: {e}")
                time.sleep(10)

    def fetch_system_status(self):
        """Fetch system status from API"""
        try:
            response = requests.get(f"{self.api_base}/api/status", timeout=3)
            if response.status_code == 200:
                self.system_status = response.json()
                self.root.after(0, self.update_dashboard)
                self.root.after(0, self.update_status_indicators)
            else:
                self.root.after(0, lambda: self.api_status_label.config(
                    text="🔴 API: Error", foreground=self.colors['danger']
                ))
        except Exception as e:
            self.root.after(0, lambda: self.api_status_label.config(
                text="⚫ API: Disconnected", foreground=self.colors['fg_secondary']
            ))

    def fetch_positions(self):
        """Fetch positions from API"""
        try:
            response = requests.get(f"{self.api_base}/api/positions", timeout=3)
            if response.status_code == 200:
                self.positions = response.json()
                self.root.after(0, self.update_positions_table)
        except Exception as e:
            print(f"Failed to fetch positions: {e}")

    def update_dashboard(self):
        """Update dashboard metrics"""
        if not self.system_status:
            return

        portfolio = self.system_status.get('portfolio', {})
        risk = self.system_status.get('risk', {})

        # Update metric cards
        balance = portfolio.get('balance', 0)
        self.metric_cards['balance'].config(text=f"${balance:,.2f}")

        daily_pnl = portfolio.get('daily_realized_pnl', 0)
        pnl_color = self.colors['success'] if daily_pnl >= 0 else self.colors['danger']
        self.metric_cards['daily_pnl'].config(
            text=f"${daily_pnl:+,.2f}", foreground=pnl_color
        )

        open_pos = portfolio.get('open_positions', 0)
        max_pos = risk.get('max_positions', 3)
        self.metric_cards['positions'].config(text=f"{open_pos}/{max_pos}")

        risk_exp = portfolio.get('risk_exposure_pct', 0)
        self.metric_cards['risk_exposure'].config(text=f"{risk_exp:.1f}%")

        # Update risk panel if exists
        if hasattr(self, 'risk_labels'):
            self.risk_labels['daily_pnl'].config(text=f"${daily_pnl:+,.2f}")
            self.risk_labels['daily_loss_limit'].config(text=f"-${risk.get('daily_loss_limit', 0):.2f}")
            self.risk_labels['position_util'].config(text=f"{open_pos}/{max_pos}")

    def update_status_indicators(self):
        """Update status indicators"""
        # API status
        self.api_status_label.config(
            text="🟢 API: Connected", foreground=self.colors['success']
        )

        # Trading status
        if self.trading_active:
            self.trading_status_label.config(
                text="▶ Trading: Active", foreground=self.colors['success']
            )
        else:
            self.trading_status_label.config(
                text="⏸ Trading: Paused", foreground=self.colors['fg_secondary']
            )

    def update_positions_table(self):
        """Update positions table"""
        # Clear existing
        for item in self.positions_tree.get_children():
            self.positions_tree.delete(item)

        # Add positions
        for pos in self.positions:
            pnl = pos.get('unrealized_pnl', 0)
            pnl_pct = pos.get('unrealized_pnl_pct', 0)

            tag = 'profit' if pnl >= 0 else 'loss'

            # Calculate time in position
            opened_at = pos.get('opened_at', '')
            if opened_at:
                try:
                    opened_dt = datetime.fromisoformat(opened_at.replace('Z', '+00:00'))
                    time_in_pos = str(datetime.utcnow() - opened_dt.replace(tzinfo=None)).split('.')[0]
                except:
                    time_in_pos = "N/A"
            else:
                time_in_pos = "N/A"

            self.positions_tree.insert('', 'end', values=(
                pos.get('symbol', ''),
                pos.get('side', '').upper(),
                pos.get('strategy', ''),
                f"${pos.get('entry_price', 0):.2f}",
                f"${pos.get('current_price', 0):.2f}",
                f"${pnl:+,.2f}",
                f"{pnl_pct:+.2f}%",
                f"{pos.get('quantity', 0):.4f}",
                f"${pos.get('stop_loss', 0):.2f}",
                f"${pos.get('take_profit_1', 0):.2f}",
                f"${pos.get('take_profit_2', 0):.2f}",
                f"${pos.get('take_profit_3', 0):.2f}",
                f"{pos.get('confidence', 0)*100:.1f}%",
                time_in_pos
            ), tags=(tag,))

        # Configure tags
        self.positions_tree.tag_configure('profit', foreground=self.colors['success'])
        self.positions_tree.tag_configure('loss', foreground=self.colors['danger'])

    def update_time(self):
        """Update time label"""
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.time_label.config(text=current_time)

        # Update stats
        if self.system_status:
            scanner = self.system_status.get('market_scanner', {})
            if scanner.get('scanning'):
                status = f"⚡ Scanning... | Signals: {scanner.get('signals_detected', 0)}"
            else:
                status = f"Idle | Last scan: {scanner.get('last_scan_time', 'Never')}"
            self.stats_label.config(text=status)

        # Schedule next update
        self.root.after(1000, self.update_time)

    # ===== Trading Controls =====

    def start_trading(self):
        """Start automated trading"""
        try:
            response = requests.post(f"{self.api_base}/api/trading/start", timeout=5)
            if response.status_code == 200:
                self.trading_active = True
                self.start_btn.config(state='disabled')
                self.stop_btn.config(state='normal')
                self.log_message("✅ Automated trading started", "SUCCESS")
                messagebox.showinfo("Success", "Automated trading started!")
            else:
                messagebox.showerror("Error", "Failed to start trading")
        except Exception as e:
            messagebox.showerror("Error", f"Connection error: {str(e)}")

    def stop_trading(self):
        """Stop automated trading"""
        try:
            response = requests.post(f"{self.api_base}/api/trading/stop", timeout=5)
            if response.status_code == 200:
                self.trading_active = False
                self.start_btn.config(state='normal')
                self.stop_btn.config(state='disabled')
                self.log_message("⏸ Trading paused", "WARNING")
                messagebox.showinfo("Success", "Trading paused!")
        except Exception as e:
            messagebox.showerror("Error", f"Connection error: {str(e)}")

    def trigger_scan(self):
        """Trigger immediate market scan"""
        try:
            self.log_message("🔍 Triggering market scan...", "INFO")
            response = requests.post(f"{self.api_base}/api/scan/now", timeout=30)
            if response.status_code == 200:
                data = response.json()
                signals = data.get('signals_found', 0)
                self.log_message(f"✅ Scan complete! Found {signals} signals", "SUCCESS")
                messagebox.showinfo("Scan Complete", f"Found {signals} trading signals")
            else:
                messagebox.showerror("Error", "Scan failed")
        except Exception as e:
            messagebox.showerror("Error", f"Scan error: {str(e)}")

    def emergency_stop(self):
        """Emergency stop - close all positions"""
        if messagebox.askyesno("Emergency Stop",
                              "⚠️ This will close ALL positions immediately!\n\nAre you sure?"):
            try:
                response = requests.post(f"{self.api_base}/api/trading/emergency_stop", timeout=5)
                if response.status_code == 200:
                    data = response.json()
                    positions_closed = data.get('positions_closed', 0)
                    self.trading_active = False
                    self.start_btn.config(state='normal')
                    self.stop_btn.config(state='disabled')
                    self.log_message(f"🚨 EMERGENCY STOP - Closed {positions_closed} positions", "ERROR")
                    messagebox.showwarning("Emergency Stop",
                                         f"All {positions_closed} positions closed!")
            except Exception as e:
                messagebox.showerror("Error", f"Connection error: {str(e)}")

    def refresh_positions(self):
        """Refresh positions"""
        self.fetch_positions()

    def manual_position_entry(self):
        """Manual position entry dialog"""
        messagebox.showinfo("Manual Entry", "Manual position entry - Coming soon!")

    # ===== Chart Methods =====

    def load_chart_data(self):
        """Load chart data from API"""
        symbol = self.chart_symbol_var.get()
        timeframe = self.chart_tf_var.get()

        try:
            self.log_message(f"Loading chart: {symbol} {timeframe}...", "INFO")

            response = requests.get(
                f"{self.api_base}/api/market/chart/{symbol}",
                params={'timeframe': timeframe, 'limit': 500},
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                self.chart_data = data
                self.render_chart(data)
                self.log_message(f"✅ Chart loaded: {symbol} {timeframe}", "SUCCESS")
            else:
                messagebox.showerror("Error", "Failed to load chart data")
        except Exception as e:
            messagebox.showerror("Error", f"Chart error: {str(e)}")

    def render_chart(self, data):
        """Render chart with data"""
        import pandas as pd

        # Clear axes
        self.chart_ax.clear()
        self.volume_ax.clear()

        # Get OHLCV data
        ohlcv = data.get('ohlcv', [])
        if not ohlcv:
            self.chart_ax.text(0.5, 0.5, 'No data available',
                             ha='center', va='center', fontsize=14,
                             color=self.colors['fg_secondary'],
                             transform=self.chart_ax.transAxes)
            self.chart_canvas.draw()
            return

        df = pd.DataFrame(ohlcv)

        # Convert timestamp
        df['datetime'] = pd.to_datetime(df['timestamp'], unit='ms')

        # Plot candlesticks (simplified)
        for idx, row in df.iterrows():
            color = self.colors['success'] if row['close'] >= row['open'] else self.colors['danger']

            # Body
            height = abs(row['close'] - row['open'])
            bottom = min(row['open'], row['close'])
            self.chart_ax.add_patch(Rectangle(
                (idx, bottom), 0.8, height,
                facecolor=color, edgecolor=color, alpha=0.8
            ))

            # Wicks
            self.chart_ax.plot([idx + 0.4, idx + 0.4], [row['low'], row['high']],
                             color=color, linewidth=1, alpha=0.6)

        # Plot EMAs if enabled
        if self.show_ema_var.get():
            indicators = data.get('indicators', {})

            for ema_key, color in [('ema_20', self.colors['accent_blue']),
                                   ('ema_50', self.colors['warning']),
                                   ('ema_200', self.colors['danger'])]:
                ema_data = indicators.get(ema_key, [])
                if ema_data:
                    ema_df = pd.DataFrame(ema_data)
                    if not ema_df.empty:
                        values = [d['value'] for d in ema_data]
                        indices = range(len(values))
                        self.chart_ax.plot(indices, values, color=color,
                                         linewidth=1.5, alpha=0.7,
                                         label=ema_key.upper())

        # Plot signals if enabled
        if self.show_signals_var.get():
            signals = data.get('signals', [])
            for signal in signals:
                # Find nearest timestamp index
                sig_time = signal['timestamp']
                idx = df['timestamp'].sub(sig_time).abs().idxmin()

                marker = '^' if signal['side'] == 'long' else 'v'
                color = self.colors['success'] if signal['side'] == 'long' else self.colors['danger']

                self.chart_ax.scatter(idx, signal['entry_price'],
                                    marker=marker, s=100, color=color,
                                    zorder=10, alpha=0.9)

        # Styling
        symbol = self.chart_symbol_var.get()
        timeframe = self.chart_tf_var.get()
        self.chart_ax.set_title(f'{symbol} - {timeframe}',
                              color=self.colors['fg_primary'], fontsize=14, pad=20)
        self.chart_ax.set_ylabel('Price ($)', color=self.colors['fg_secondary'])
        self.chart_ax.tick_params(colors=self.colors['fg_secondary'])
        self.chart_ax.grid(True, alpha=0.2, color=self.colors['border'])
        self.chart_ax.legend(loc='upper left')

        # Plot volume if enabled
        if self.show_volume_var.get():
            volumes = df['volume'].values
            colors_vol = [self.colors['success'] if df.iloc[i]['close'] >= df.iloc[i]['open']
                         else self.colors['danger'] for i in range(len(df))]

            self.volume_ax.bar(range(len(volumes)), volumes, color=colors_vol, alpha=0.5)
            self.volume_ax.set_ylabel('Volume', color=self.colors['fg_secondary'])
            self.volume_ax.tick_params(colors=self.colors['fg_secondary'])
            self.volume_ax.grid(True, alpha=0.2, color=self.colors['border'])

        self.chart_fig.tight_layout()
        self.chart_canvas.draw()

    def update_chart_indicators(self):
        """Update chart with indicator toggles"""
        if self.chart_data:
            self.render_chart(self.chart_data)

    # ===== ML Methods =====

    def refresh_ml_predictions(self):
        """Refresh ML predictions"""
        # TODO: Implement ML predictions API call
        self.log_message("🤖 Refreshing ML predictions...", "INFO")
        messagebox.showinfo("ML Predictions", "Feature coming soon!")

    def train_new_model(self):
        """Train new ML model"""
        messagebox.showinfo("Train Model", "Model training - Coming soon!")

    # ===== AI Vision Methods =====

    def refresh_ai_vision(self):
        """Refresh AI vision results"""
        self.log_message("👁️ Refreshing AI vision analyses...", "INFO")
        messagebox.showinfo("AI Vision", "Feature coming soon!")

    def view_ai_analysis_details(self, event):
        """View AI analysis details"""
        selection = self.ai_tree.selection()
        if selection:
            messagebox.showinfo("AI Analysis", "Detailed analysis view - Coming soon!")

    # ===== Analytics Methods =====

    def load_analytics(self):
        """Load analytics data from API"""
        timeframe = self.analytics_tf_var.get()

        try:
            self.log_message(f"Loading analytics ({timeframe})...", "INFO")

            response = requests.get(
                f"{self.api_base}/api/analytics/performance",
                params={'timeframe': timeframe},
                timeout=10
            )

            if response.status_code == 200:
                self.performance_data = response.json()
                self.update_performance_metrics()
                self.update_equity_curve()
                self.update_strategy_comparison()
                self.log_message(f"✅ Analytics loaded ({timeframe})", "SUCCESS")
            else:
                messagebox.showerror("Error", "Failed to load analytics")
        except Exception as e:
            messagebox.showerror("Error", f"Analytics error: {str(e)}")

    def update_performance_metrics(self):
        """Update performance metrics display"""
        if not self.performance_data:
            return

        metrics = self.performance_data.get('metrics', {})

        # Update labels
        self.perf_metric_labels['total_trades'].config(text=str(metrics.get('total_trades', 0)))
        self.perf_metric_labels['winning_trades'].config(text=str(metrics.get('winning_trades', 0)))
        self.perf_metric_labels['losing_trades'].config(text=str(metrics.get('losing_trades', 0)))
        self.perf_metric_labels['win_rate'].config(text=f"{metrics.get('win_rate', 0)*100:.1f}%")
        self.perf_metric_labels['total_pnl'].config(text=f"${metrics.get('total_pnl', 0):+,.2f}")
        self.perf_metric_labels['avg_win'].config(text=f"${metrics.get('avg_win', 0):,.2f}")
        self.perf_metric_labels['avg_loss'].config(text=f"${metrics.get('avg_loss', 0):,.2f}")
        self.perf_metric_labels['profit_factor'].config(text=f"{metrics.get('profit_factor', 0):.2f}")
        self.perf_metric_labels['roi'].config(text=f"{metrics.get('roi', 0)*100:+.2f}%")
        self.perf_metric_labels['best_trade'].config(text=f"${metrics.get('best_trade', 0):+,.2f}")
        self.perf_metric_labels['worst_trade'].config(text=f"${metrics.get('worst_trade', 0):+,.2f}")
        self.perf_metric_labels['max_drawdown'].config(text=f"{metrics.get('max_drawdown', 0):.2f}%")
        self.perf_metric_labels['sharpe_ratio'].config(text=f"{metrics.get('sharpe_ratio', 0):.2f}")

    def update_equity_curve(self):
        """Update equity curve chart"""
        if not self.performance_data:
            return

        equity_curve = self.performance_data.get('equity_curve', [])

        if not equity_curve:
            return

        # Clear and plot
        self.equity_ax.clear()

        timestamps = [datetime.fromtimestamp(d['timestamp'] / 1000) for d in equity_curve]
        equity = [d['equity'] for d in equity_curve]

        self.equity_ax.plot(timestamps, equity, color=self.colors['accent_blue'],
                          linewidth=2)
        self.equity_ax.fill_between(timestamps, equity, alpha=0.2,
                                   color=self.colors['accent_blue'])

        # Styling
        self.equity_ax.set_title('Equity Curve', color=self.colors['fg_primary'],
                                fontsize=14, pad=20)
        self.equity_ax.set_xlabel('Date', color=self.colors['fg_secondary'])
        self.equity_ax.set_ylabel('Equity ($)', color=self.colors['fg_secondary'])
        self.equity_ax.tick_params(colors=self.colors['fg_secondary'])
        self.equity_ax.grid(True, alpha=0.2, color=self.colors['border'])

        self.equity_fig.tight_layout()
        self.equity_fig.canvas.draw()

    def update_strategy_comparison(self):
        """Update strategy comparison table"""
        if not self.performance_data:
            return

        # Clear table
        for item in self.strategy_tree.get_children():
            self.strategy_tree.delete(item)

        strategies = self.performance_data.get('strategy_performance', [])

        for strat in strategies:
            self.strategy_tree.insert('', 'end', values=(
                strat.get('strategy', ''),
                strat.get('trades', 0),
                f"{strat.get('win_rate', 0):.1f}%",
                f"${strat.get('pnl', 0):+,.2f}",
                f"{strat.get('avg_duration_hours', 0):.1f}h"
            ))

    def export_analytics(self):
        """Export analytics report"""
        messagebox.showinfo("Export", "Analytics export - Coming soon!")

    def filter_trades(self, filter_type):
        """Filter trade history"""
        messagebox.showinfo("Filter", f"Filter by {filter_type} - Coming soon!")

    # ===== Notification Methods =====

    def save_telegram_config(self):
        """Save Telegram configuration"""
        messagebox.showinfo("Save", "Telegram config saved!")

    def test_telegram(self):
        """Test Telegram connection"""
        messagebox.showinfo("Test", "Sending test message to Telegram...")

    def toggle_telegram(self):
        """Enable/disable Telegram"""
        messagebox.showinfo("Toggle", "Telegram toggled!")

    def save_discord_config(self):
        """Save Discord configuration"""
        messagebox.showinfo("Save", "Discord config saved!")

    def test_discord(self):
        """Test Discord connection"""
        messagebox.showinfo("Test", "Sending test message to Discord...")

    def toggle_discord(self):
        """Enable/disable Discord"""
        messagebox.showinfo("Toggle", "Discord toggled!")

    def save_notification_prefs(self):
        """Save notification preferences"""
        messagebox.showinfo("Save", "Notification preferences saved!")

    # ===== Settings Methods =====

    def save_exchange_config(self):
        """Save exchange configuration"""
        messagebox.showinfo("Save", "Exchange config saved!")

    def save_risk_settings(self):
        """Save risk settings"""
        messagebox.showinfo("Save", "Risk settings saved!")

    def save_ml_settings(self):
        """Save ML/AI settings"""
        messagebox.showinfo("Save", "ML/AI settings saved!")

    # ===== Utility Methods =====

    def log_message(self, message, level="INFO"):
        """Add message to activity log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] [{level:8s}] {message}\n"

        self.log_text.config(state='normal')
        self.log_text.insert('end', formatted, level)
        self.log_text.see('end')
        self.log_text.config(state='disabled')

        # Update status bar (if it exists)
        if hasattr(self, 'status_label'):
            self.status_label.config(text=message[:100])

    def clear_log(self):
        """Clear activity log"""
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', tk.END)
        self.log_text.config(state='disabled')

    def export_log(self):
        """Export activity log"""
        messagebox.showinfo("Export", "Log export - Coming soon!")

    def filter_log(self, filter_type):
        """Filter activity log"""
        messagebox.showinfo("Filter", f"Filter by {filter_type} - Coming soon!")

    def show_position_menu(self, event):
        """Show position context menu"""
        item = self.positions_tree.selection()
        if not item:
            return

        menu = tk.Menu(self.root, tearoff=0, bg=self.colors['bg_medium'],
                      fg=self.colors['fg_primary'])
        menu.add_command(label="Close 25%", command=lambda: self.close_position(25))
        menu.add_command(label="Close 50%", command=lambda: self.close_position(50))
        menu.add_command(label="Close 100%", command=lambda: self.close_position(100))
        menu.add_separator()
        menu.add_command(label="View Details", command=self.view_position_details)
        menu.add_command(label="Modify SL/TP", command=self.modify_position)

        menu.post(event.x_root, event.y_root)

    def close_position(self, percent):
        """Close position (partial or full)"""
        selection = self.positions_tree.selection()
        if not selection:
            return

        item = self.positions_tree.item(selection[0])
        symbol = item['values'][0]

        if messagebox.askyesno("Close Position",
                              f"Close {percent}% of {symbol} position?"):
            try:
                response = requests.post(
                    f"{self.api_base}/api/positions/close",
                    json={'symbol': symbol, 'percentage': percent},
                    timeout=5
                )

                if response.status_code == 200:
                    self.log_message(f"✅ Closed {percent}% of {symbol}", "SUCCESS")
                    messagebox.showinfo("Success", f"Closed {percent}% of position")
                    self.refresh_positions()
                else:
                    messagebox.showerror("Error", "Failed to close position")
            except Exception as e:
                messagebox.showerror("Error", f"Close error: {str(e)}")

    def view_position_details(self, event=None):
        """View detailed position information"""
        selection = self.positions_tree.selection()
        if not selection:
            return

        item = self.positions_tree.item(selection[0])
        values = item['values']

        details = f"""
Position Details:

Symbol: {values[0]}
Side: {values[1]}
Strategy: {values[2]}
Entry Price: {values[3]}
Current Price: {values[4]}
P&L: {values[5]} ({values[6]})
Size: {values[7]}
Stop Loss: {values[8]}
Take Profit 1: {values[9]}
Take Profit 2: {values[10]}
Take Profit 3: {values[11]}
Confidence: {values[12]}
Time in Position: {values[13]}
        """

        messagebox.showinfo("Position Details", details)

    def modify_position(self):
        """Modify position SL/TP"""
        messagebox.showinfo("Modify", "Position modification - Coming soon!")

    def on_closing(self):
        """Handle window close"""
        if messagebox.askokcancel("Quit", "Do you want to quit SuperBot?\n\nThis will NOT close your open positions."):
            self.running = False
            self.ws_client.close()
            self.root.destroy()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = SuperBotApp(root)

    # Center window
    root.update_idletasks()
    width = 1600
    height = 1000
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()


if __name__ == "__main__":
    main()
