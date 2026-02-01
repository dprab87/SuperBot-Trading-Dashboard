"""
SuperBot Desktop Application
Professional trading interface inspired by Alstom Engineering Suite
"""
import tkinter as tk
from tkinter import ttk, messagebox
import requests
from datetime import datetime
import threading
import time
from typing import Dict, List
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.dates as mdates


class SuperBotApp:
    """Main application class"""

    def __init__(self, root):
        self.root = root
        self.root.title("SuperBot - Algorithmic Trading Platform")
        self.root.geometry("1400x900")

        # API settings
        self.api_base = "http://localhost:8000"

        # State
        self.trading_active = False
        self.system_status = {}
        self.positions = []
        self.activity_log = []

        # Setup theme
        self.setup_theme()

        # Create UI
        self.create_ui()

        # Start background update thread
        self.running = True
        self.update_thread = threading.Thread(target=self.update_loop, daemon=True)
        self.update_thread.start()

        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_theme(self):
        """Setup professional theme like Alstom"""
        style = ttk.Style()
        style.theme_use('clam')

        # Define color scheme (Alstom-inspired)
        bg_color = '#2b2b2b'
        fg_color = '#ffffff'
        accent_color = '#0078d7'
        success_color = '#28a745'
        danger_color = '#dc3545'
        warning_color = '#ffc107'

        # Configure styles
        style.configure('TFrame', background=bg_color)
        style.configure('TLabel', background=bg_color, foreground=fg_color, font=('Segoe UI', 10))
        style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'), foreground=accent_color)
        style.configure('Subtitle.TLabel', font=('Segoe UI', 12, 'bold'))
        style.configure('TButton', font=('Segoe UI', 10), padding=10)
        style.configure('Success.TButton', foreground=success_color)
        style.configure('Danger.TButton', foreground=danger_color)
        style.configure('TNotebook', background=bg_color, borderwidth=0)
        style.configure('TNotebook.Tab', padding=[20, 10], font=('Segoe UI', 10, 'bold'))

        # Configure root window
        self.root.configure(bg=bg_color)

    def create_ui(self):
        """Create main UI structure"""
        # Header
        self.create_header()

        # Main content area with 3-level tabs (Alstom style)
        self.create_main_tabs()

        # Status bar
        self.create_status_bar()

    def create_header(self):
        """Create header with title and controls"""
        header = ttk.Frame(self.root, style='TFrame', padding=10)
        header.pack(fill=tk.X, side=tk.TOP)

        # Left side - Title
        title_frame = ttk.Frame(header)
        title_frame.pack(side=tk.LEFT)

        title_label = ttk.Label(title_frame, text="⚡ SuperBot", style='Title.TLabel')
        title_label.pack(side=tk.LEFT, padx=10)

        subtitle_label = ttk.Label(title_frame, text="Algorithmic Trading Platform v1.0",
                                   font=('Segoe UI', 9), foreground='#888888')
        subtitle_label.pack(side=tk.LEFT, padx=10)

        # Right side - Controls
        controls_frame = ttk.Frame(header)
        controls_frame.pack(side=tk.RIGHT)

        # Connection status
        self.conn_label = ttk.Label(controls_frame, text="⚫ Disconnected", foreground='#888888')
        self.conn_label.pack(side=tk.LEFT, padx=10)

        # Trading controls
        self.start_btn = ttk.Button(controls_frame, text="▶ Start Trading",
                                    command=self.start_trading, style='Success.TButton')
        self.start_btn.pack(side=tk.LEFT, padx=5)

        self.stop_btn = ttk.Button(controls_frame, text="⏸ Pause Trading",
                                   command=self.stop_trading, state='disabled')
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        self.emergency_btn = ttk.Button(controls_frame, text="🛑 Emergency Stop",
                                       command=self.emergency_stop, style='Danger.TButton')
        self.emergency_btn.pack(side=tk.LEFT, padx=5)

    def create_main_tabs(self):
        """Create 3-level tab structure (Alstom style)"""
        # Level 1 Tabs
        self.level1_tabs = ttk.Notebook(self.root)
        self.level1_tabs.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Tab 1: Overview
        overview_tab = ttk.Frame(self.level1_tabs)
        self.level1_tabs.add(overview_tab, text="📊 Overview")
        self.create_overview_tab(overview_tab)

        # Tab 2: Trading
        trading_tab = ttk.Frame(self.level1_tabs)
        self.level1_tabs.add(trading_tab, text="📈 Trading")
        self.create_trading_tab(trading_tab)

        # Tab 3: Analytics
        analytics_tab = ttk.Frame(self.level1_tabs)
        self.level1_tabs.add(analytics_tab, text="📉 Analytics")
        self.create_analytics_tab(analytics_tab)

        # Tab 4: Settings
        settings_tab = ttk.Frame(self.level1_tabs)
        self.level1_tabs.add(settings_tab, text="⚙️ Settings")
        self.create_settings_tab(settings_tab)

    def create_overview_tab(self, parent):
        """Create overview tab with dashboard"""
        # Level 2 Tabs
        level2_tabs = ttk.Notebook(parent)
        level2_tabs.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Dashboard subtab
        dashboard_frame = ttk.Frame(level2_tabs)
        level2_tabs.add(dashboard_frame, text="Dashboard")

        # Create dashboard widgets
        self.create_dashboard(dashboard_frame)

        # Positions subtab
        positions_frame = ttk.Frame(level2_tabs)
        level2_tabs.add(positions_frame, text="Positions")
        self.create_positions_view(positions_frame)

        # Activity Log subtab
        activity_frame = ttk.Frame(level2_tabs)
        level2_tabs.add(activity_frame, text="Activity Log")
        self.create_activity_log(activity_frame)

    def create_dashboard(self, parent):
        """Create dashboard with key metrics"""
        # Metrics frame
        metrics_frame = ttk.Frame(parent, padding=10)
        metrics_frame.pack(fill=tk.BOTH, expand=True)

        # Create metric cards in grid
        self.metric_labels = {}

        metrics = [
            ("Balance", "balance", "$0.00"),
            ("Daily P&L", "daily_pnl", "$0.00"),
            ("Open Positions", "positions", "0/3"),
            ("Win Rate", "win_rate", "0%"),
            ("Total Trades", "trades", "0"),
            ("ROI", "roi", "0%"),
        ]

        row, col = 0, 0
        for title, key, default in metrics:
            card = ttk.Frame(metrics_frame, relief=tk.RAISED, borderwidth=2, padding=15)
            card.grid(row=row, column=col, padx=10, pady=10, sticky='nsew')

            ttk.Label(card, text=title, font=('Segoe UI', 9), foreground='#888888').pack()
            label = ttk.Label(card, text=default, font=('Segoe UI', 18, 'bold'))
            label.pack()

            self.metric_labels[key] = label

            col += 1
            if col >= 3:
                col = 0
                row += 1

        # Configure grid weights
        for i in range(3):
            metrics_frame.columnconfigure(i, weight=1)

    def create_positions_view(self, parent):
        """Create positions table"""
        # Toolbar
        toolbar = ttk.Frame(parent, padding=5)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Open Positions", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="🔄 Refresh", command=self.refresh_positions).pack(side=tk.RIGHT, padx=5)

        # Treeview for positions
        columns = ('Symbol', 'Side', 'Entry', 'Current', 'P&L', 'P&L %', 'Size', 'Strategy')
        self.positions_tree = ttk.Treeview(parent, columns=columns, show='headings', height=15)

        for col in columns:
            self.positions_tree.heading(col, text=col)
            self.positions_tree.column(col, width=120, anchor=tk.CENTER)

        # Scrollbar
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=self.positions_tree.yview)
        self.positions_tree.configure(yscrollcommand=scrollbar.set)

        self.positions_tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10, side=tk.LEFT)
        scrollbar.pack(fill=tk.Y, side=tk.RIGHT)

        # Context menu for positions
        self.positions_tree.bind('<Button-3>', self.show_position_menu)

    def create_activity_log(self, parent):
        """Create activity log"""
        # Toolbar
        toolbar = ttk.Frame(parent, padding=5)
        toolbar.pack(fill=tk.X)

        ttk.Label(toolbar, text="Activity Log", style='Subtitle.TLabel').pack(side=tk.LEFT, padx=10)
        ttk.Button(toolbar, text="🗑️ Clear", command=self.clear_log).pack(side=tk.RIGHT, padx=5)

        # Text widget for log
        self.log_text = tk.Text(parent, height=20, bg='#1e1e1e', fg='#ffffff',
                                font=('Consolas', 9), state='disabled')
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Scrollbar
        log_scrollbar = ttk.Scrollbar(parent, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scrollbar.set)
        log_scrollbar.pack(fill=tk.Y, side=tk.RIGHT)

    def create_trading_tab(self, parent):
        """Create trading tab with charts"""
        # Level 2 Tabs
        level2_tabs = ttk.Notebook(parent)
        level2_tabs.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Charts for different symbols
        for symbol in ['BTC/USDT', 'ETH/USDT']:
            chart_frame = ttk.Frame(level2_tabs)
            level2_tabs.add(chart_frame, text=symbol)
            self.create_chart(chart_frame, symbol)

    def create_chart(self, parent, symbol):
        """Create trading chart"""
        # Chart placeholder
        fig = Figure(figsize=(12, 6), facecolor='#2b2b2b')
        ax = fig.add_subplot(111, facecolor='#1e1e1e')

        ax.set_title(f'{symbol} - 5m Chart', color='white', fontsize=14)
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        # Placeholder text
        ax.text(0.5, 0.5, 'Chart will load here\n(TradingView-style)',
                ha='center', va='center', fontsize=16, color='#888888',
                transform=ax.transAxes)

        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_analytics_tab(self, parent):
        """Create analytics tab"""
        # Level 2 Tabs
        level2_tabs = ttk.Notebook(parent)
        level2_tabs.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Performance subtab
        perf_frame = ttk.Frame(level2_tabs)
        level2_tabs.add(perf_frame, text="Performance")
        self.create_performance_view(perf_frame)

        # Equity Curve subtab
        equity_frame = ttk.Frame(level2_tabs)
        level2_tabs.add(equity_frame, text="Equity Curve")
        self.create_equity_curve(equity_frame)

    def create_performance_view(self, parent):
        """Create performance metrics view"""
        metrics_frame = ttk.Frame(parent, padding=20)
        metrics_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(metrics_frame, text="Performance Metrics", style='Subtitle.TLabel').pack(pady=10)

        # Metrics grid
        self.perf_labels = {}

        metrics = [
            ("Total Trades", "total_trades", "0"),
            ("Winning Trades", "winning_trades", "0"),
            ("Losing Trades", "losing_trades", "0"),
            ("Win Rate", "win_rate_pct", "0%"),
            ("Average Win", "avg_win", "$0.00"),
            ("Average Loss", "avg_loss", "$0.00"),
            ("Profit Factor", "profit_factor", "0.00"),
            ("Max Drawdown", "max_drawdown", "0%"),
        ]

        row = 0
        for title, key, default in metrics:
            frame = ttk.Frame(metrics_frame, padding=10)
            frame.pack(fill=tk.X, pady=5)

            ttk.Label(frame, text=title + ":", width=20, anchor=tk.W).pack(side=tk.LEFT)
            label = ttk.Label(frame, text=default, font=('Segoe UI', 11, 'bold'))
            label.pack(side=tk.LEFT, padx=20)

            self.perf_labels[key] = label

    def create_equity_curve(self, parent):
        """Create equity curve chart"""
        fig = Figure(figsize=(12, 6), facecolor='#2b2b2b')
        ax = fig.add_subplot(111, facecolor='#1e1e1e')

        ax.set_title('Equity Curve', color='white', fontsize=14)
        ax.set_xlabel('Date', color='white')
        ax.set_ylabel('Equity ($)', color='white')
        ax.tick_params(colors='white')
        ax.spines['bottom'].set_color('white')
        ax.spines['left'].set_color('white')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.grid(True, alpha=0.2, color='white')

        # Placeholder
        ax.text(0.5, 0.5, 'Equity curve will display here',
                ha='center', va='center', fontsize=16, color='#888888',
                transform=ax.transAxes)

        canvas = FigureCanvasTkAgg(fig, parent)
        canvas.draw()
        canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

    def create_settings_tab(self, parent):
        """Create settings tab"""
        settings_frame = ttk.Frame(parent, padding=20)
        settings_frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(settings_frame, text="Settings", style='Subtitle.TLabel').pack(pady=10)

        ttk.Label(settings_frame, text="Exchange Configuration", font=('Segoe UI', 11, 'bold')).pack(anchor=tk.W, pady=10)

        # Placeholder for settings
        ttk.Label(settings_frame, text="API Keys, Risk Limits, Strategy Parameters",
                 foreground='#888888').pack(anchor=tk.W, padx=20)

    def create_status_bar(self):
        """Create status bar at bottom"""
        status_bar = ttk.Frame(self.root, relief=tk.SUNKEN, padding=5)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)

        self.status_label = ttk.Label(status_bar, text="Ready", foreground='#888888')
        self.status_label.pack(side=tk.LEFT, padx=10)

        self.time_label = ttk.Label(status_bar, text="", foreground='#888888')
        self.time_label.pack(side=tk.RIGHT, padx=10)

    # Event handlers
    def start_trading(self):
        """Start automated trading"""
        try:
            response = requests.post(f"{self.api_base}/api/trading/start", timeout=5)
            if response.status_code == 200:
                self.trading_active = True
                self.start_btn.config(state='disabled')
                self.stop_btn.config(state='normal')
                self.log_message("✅ Trading started", "SUCCESS")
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

    def emergency_stop(self):
        """Emergency stop - close all positions"""
        if messagebox.askyesno("Emergency Stop",
                              "Are you sure? This will close ALL positions immediately!"):
            try:
                response = requests.post(f"{self.api_base}/api/trading/emergency_stop", timeout=5)
                if response.status_code == 200:
                    self.trading_active = False
                    self.start_btn.config(state='normal')
                    self.stop_btn.config(state='disabled')
                    self.log_message("🚨 EMERGENCY STOP ACTIVATED", "ERROR")
                    messagebox.showwarning("Emergency Stop", "All positions closed!")
            except Exception as e:
                messagebox.showerror("Error", f"Connection error: {str(e)}")

    def refresh_positions(self):
        """Refresh positions table"""
        self.fetch_positions()

    def clear_log(self):
        """Clear activity log"""
        self.log_text.config(state='normal')
        self.log_text.delete('1.0', tk.END)
        self.log_text.config(state='disabled')

    def show_position_menu(self, event):
        """Show context menu for position"""
        # Get selected item
        item = self.positions_tree.selection()
        if not item:
            return

        # Create context menu
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Close 50%", command=lambda: self.close_position(50))
        menu.add_command(label="Close 100%", command=lambda: self.close_position(100))
        menu.add_separator()
        menu.add_command(label="View Details", command=self.view_position_details)

        menu.post(event.x_root, event.y_root)

    def close_position(self, percent):
        """Close position (partial or full)"""
        messagebox.showinfo("Close Position", f"Close {percent}% of position")

    def view_position_details(self):
        """View position details"""
        messagebox.showinfo("Position Details", "Detailed position information")

    # Background update functions
    def update_loop(self):
        """Background thread to update data"""
        while self.running:
            try:
                self.fetch_system_status()
                self.fetch_positions()
                time.sleep(5)  # Update every 5 seconds
            except Exception as e:
                print(f"Update error: {e}")
                time.sleep(10)

    def fetch_system_status(self):
        """Fetch system status from backend"""
        try:
            response = requests.get(f"{self.api_base}/api/status", timeout=3)
            if response.status_code == 200:
                self.system_status = response.json()
                self.root.after(0, self.update_dashboard)

                # Update connection status
                self.root.after(0, lambda: self.conn_label.config(
                    text="🟢 Connected", foreground='#28a745'
                ))
            else:
                self.root.after(0, lambda: self.conn_label.config(
                    text="🔴 API Error", foreground='#dc3545'
                ))
        except Exception:
            self.root.after(0, lambda: self.conn_label.config(
                text="⚫ Disconnected", foreground='#888888'
            ))

    def fetch_positions(self):
        """Fetch open positions"""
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

        # Update metrics
        self.metric_labels['balance'].config(text=f"${portfolio.get('balance', 0):.2f}")

        daily_pnl = portfolio.get('daily_realized_pnl', 0)
        pnl_color = '#28a745' if daily_pnl >= 0 else '#dc3545'
        self.metric_labels['daily_pnl'].config(
            text=f"${daily_pnl:.2f}", foreground=pnl_color
        )

        positions_text = f"{portfolio.get('open_positions', 0)}/{risk.get('max_positions', 3)}"
        self.metric_labels['positions'].config(text=positions_text)

        # Update status bar time
        self.time_label.config(text=datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def update_positions_table(self):
        """Update positions table"""
        # Clear existing
        for item in self.positions_tree.get_children():
            self.positions_tree.delete(item)

        # Add positions
        for pos in self.positions:
            pnl = pos.get('unrealized_pnl', 0)
            pnl_pct = pos.get('unrealized_pnl_pct', 0)

            pnl_text = f"${pnl:.2f}"
            pnl_pct_text = f"{pnl_pct:+.2f}%"

            # Color code P&L
            tag = 'profit' if pnl >= 0 else 'loss'

            self.positions_tree.insert('', 'end', values=(
                pos.get('symbol', ''),
                pos.get('side', '').upper(),
                f"${pos.get('entry_price', 0):.2f}",
                f"${pos.get('current_price', 0):.2f}",
                pnl_text,
                pnl_pct_text,
                f"{pos.get('size', 0):.4f}",
                pos.get('strategy', '')
            ), tags=(tag,))

        # Configure tags
        self.positions_tree.tag_configure('profit', foreground='#28a745')
        self.positions_tree.tag_configure('loss', foreground='#dc3545')

    def log_message(self, message, level="INFO"):
        """Add message to activity log"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        formatted = f"[{timestamp}] [{level}] {message}\n"

        self.log_text.config(state='normal')
        self.log_text.insert('end', formatted)
        self.log_text.see('end')
        self.log_text.config(state='disabled')

        # Update status bar
        self.status_label.config(text=message)

    def on_closing(self):
        """Handle window close"""
        if messagebox.askokcancel("Quit", "Do you want to quit SuperBot?"):
            self.running = False
            self.root.destroy()


def main():
    """Main entry point"""
    root = tk.Tk()
    app = SuperBotApp(root)

    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f'{width}x{height}+{x}+{y}')

    root.mainloop()


if __name__ == "__main__":
    main()
