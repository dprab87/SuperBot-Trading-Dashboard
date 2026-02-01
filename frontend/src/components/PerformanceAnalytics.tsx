import React, { useEffect, useState } from 'react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import api from '../services/api';

interface PerformanceMetrics {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: number;
  total_pnl: number;
  avg_win: number;
  avg_loss: number;
  profit_factor: number;
  max_drawdown: number;
  sharpe_ratio: number;
  roi: number;
  best_trade: number;
  worst_trade: number;
}

interface EquityCurvePoint {
  timestamp: number;
  equity: number;
  drawdown: number;
}

interface StrategyPerformance {
  strategy: string;
  trades: number;
  win_rate: number;
  pnl: number;
  avg_duration_hours: number;
}

const PerformanceAnalytics: React.FC = () => {
  const [metrics, setMetrics] = useState<PerformanceMetrics | null>(null);
  const [equityCurve, setEquityCurve] = useState<EquityCurvePoint[]>([]);
  const [strategyPerformance, setStrategyPerformance] = useState<StrategyPerformance[]>([]);
  const [loading, setLoading] = useState(true);
  const [timeframe, setTimeframe] = useState<'day' | 'week' | 'month' | 'all'>('week');

  useEffect(() => {
    fetchAnalytics();
  }, [timeframe]);

  const fetchAnalytics = async () => {
    try {
      setLoading(true);
      const response = await api.get(`/api/analytics/performance`, {
        params: { timeframe },
      });

      setMetrics(response.data.metrics);
      setEquityCurve(response.data.equity_curve);
      setStrategyPerformance(response.data.strategy_performance);
      setLoading(false);
    } catch (error) {
      console.error('Error fetching analytics:', error);
      setLoading(false);
    }
  };

  if (loading) {
    return (
      <div className="bg-gray-800 rounded-lg shadow-lg p-6">
        <div className="text-white text-center">Loading analytics...</div>
      </div>
    );
  }

  if (!metrics) {
    return (
      <div className="bg-gray-800 rounded-lg shadow-lg p-6">
        <div className="text-white text-center">No data available</div>
      </div>
    );
  }

  const COLORS = ['#26a69a', '#ef5350', '#2196F3', '#FF9800', '#9C27B0'];

  const winLossData = [
    { name: 'Wins', value: metrics.winning_trades, color: '#26a69a' },
    { name: 'Losses', value: metrics.losing_trades, color: '#ef5350' },
  ];

  return (
    <div className="space-y-6">
      {/* Timeframe Selector */}
      <div className="bg-gray-800 rounded-lg shadow-lg p-4">
        <div className="flex space-x-2">
          {(['day', 'week', 'month', 'all'] as const).map((tf) => (
            <button
              key={tf}
              onClick={() => setTimeframe(tf)}
              className={`px-4 py-2 rounded ${
                timeframe === tf
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
              }`}
            >
              {tf.charAt(0).toUpperCase() + tf.slice(1)}
            </button>
          ))}
        </div>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard
          title="Win Rate"
          value={`${(metrics.win_rate * 100).toFixed(1)}%`}
          color={metrics.win_rate >= 0.65 ? 'green' : 'yellow'}
        />
        <MetricCard
          title="Total P&L"
          value={`$${metrics.total_pnl.toFixed(2)}`}
          color={metrics.total_pnl >= 0 ? 'green' : 'red'}
        />
        <MetricCard
          title="Profit Factor"
          value={metrics.profit_factor.toFixed(2)}
          color={metrics.profit_factor >= 2.0 ? 'green' : 'yellow'}
        />
        <MetricCard
          title="ROI"
          value={`${(metrics.roi * 100).toFixed(1)}%`}
          color={metrics.roi >= 0 ? 'green' : 'red'}
        />
        <MetricCard
          title="Total Trades"
          value={metrics.total_trades.toString()}
          color="blue"
        />
        <MetricCard
          title="Max Drawdown"
          value={`${(metrics.max_drawdown * 100).toFixed(1)}%`}
          color={metrics.max_drawdown <= 0.15 ? 'green' : 'red'}
        />
        <MetricCard
          title="Sharpe Ratio"
          value={metrics.sharpe_ratio.toFixed(2)}
          color={metrics.sharpe_ratio >= 1.5 ? 'green' : 'yellow'}
        />
        <MetricCard
          title="Avg Win/Loss"
          value={`$${metrics.avg_win.toFixed(2)} / $${Math.abs(metrics.avg_loss).toFixed(2)}`}
          color="blue"
        />
      </div>

      {/* Equity Curve */}
      <div className="bg-gray-800 rounded-lg shadow-lg p-6">
        <h3 className="text-xl font-bold text-white mb-4">Equity Curve</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={equityCurve}>
            <CartesianGrid strokeDasharray="3 3" stroke="#2b2b43" />
            <XAxis
              dataKey="timestamp"
              stroke="#d1d4dc"
              tickFormatter={(ts) => new Date(ts).toLocaleDateString()}
            />
            <YAxis stroke="#d1d4dc" />
            <Tooltip
              contentStyle={{ backgroundColor: '#1a1b1e', border: '1px solid #2b2b43' }}
              labelStyle={{ color: '#d1d4dc' }}
              formatter={(value: number) => `$${value.toFixed(2)}`}
            />
            <Legend />
            <Line type="monotone" dataKey="equity" stroke="#26a69a" strokeWidth={2} name="Equity" />
            <Line
              type="monotone"
              dataKey="drawdown"
              stroke="#ef5350"
              strokeWidth={2}
              name="Drawdown %"
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Win/Loss Distribution */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold text-white mb-4">Win/Loss Distribution</h3>
          <ResponsiveContainer width="100%" height={250}>
            <PieChart>
              <Pie
                data={winLossData}
                cx="50%"
                cy="50%"
                labelLine={false}
                label={({ name, value }) => `${name}: ${value}`}
                outerRadius={80}
                fill="#8884d8"
                dataKey="value"
              >
                {winLossData.map((entry, index) => (
                  <Cell key={`cell-${index}`} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Strategy Performance */}
        <div className="bg-gray-800 rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold text-white mb-4">Strategy Performance</h3>
          <ResponsiveContainer width="100%" height={250}>
            <BarChart data={strategyPerformance}>
              <CartesianGrid strokeDasharray="3 3" stroke="#2b2b43" />
              <XAxis dataKey="strategy" stroke="#d1d4dc" />
              <YAxis stroke="#d1d4dc" />
              <Tooltip
                contentStyle={{ backgroundColor: '#1a1b1e', border: '1px solid #2b2b43' }}
                labelStyle={{ color: '#d1d4dc' }}
              />
              <Legend />
              <Bar dataKey="pnl" fill="#26a69a" name="P&L" />
              <Bar dataKey="win_rate" fill="#2196F3" name="Win Rate %" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Best & Worst Trades */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-gray-800 rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold text-green-500 mb-4">Best Trade</h3>
          <div className="text-3xl font-bold text-white">${metrics.best_trade.toFixed(2)}</div>
        </div>
        <div className="bg-gray-800 rounded-lg shadow-lg p-6">
          <h3 className="text-xl font-bold text-red-500 mb-4">Worst Trade</h3>
          <div className="text-3xl font-bold text-white">${metrics.worst_trade.toFixed(2)}</div>
        </div>
      </div>
    </div>
  );
};

interface MetricCardProps {
  title: string;
  value: string;
  color: 'green' | 'red' | 'yellow' | 'blue';
}

const MetricCard: React.FC<MetricCardProps> = ({ title, value, color }) => {
  const colorClasses = {
    green: 'text-green-500',
    red: 'text-red-500',
    yellow: 'text-yellow-500',
    blue: 'text-blue-500',
  };

  return (
    <div className="bg-gray-800 rounded-lg shadow-lg p-4">
      <div className="text-gray-400 text-sm mb-1">{title}</div>
      <div className={`text-2xl font-bold ${colorClasses[color]}`}>{value}</div>
    </div>
  );
};

export default PerformanceAnalytics;
