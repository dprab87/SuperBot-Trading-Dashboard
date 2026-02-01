import { useEffect, useState } from 'react'
import { Activity, TrendingUp, AlertCircle, Settings, PlayCircle, PauseCircle, BarChart3, LineChart } from 'lucide-react'
import Dashboard from './components/Dashboard'
import PositionMonitor from './components/PositionMonitor'
import ActivityLog from './components/ActivityLog'
import ConnectionStatus from './components/ConnectionStatus'
import TradingChart from './components/TradingChart'
import PerformanceAnalytics from './components/PerformanceAnalytics'
import { useWebSocket } from './hooks/useWebSocket'
import { api } from './services/api'

function App() {
  const [systemStatus, setSystemStatus] = useState<any>(null)
  const [tradingActive, setTradingActive] = useState(false)
  const [activeTab, setActiveTab] = useState<'overview' | 'charts' | 'analytics'>('overview')
  const { connected, messages } = useWebSocket()

  useEffect(() => {
    // Fetch system status every 10 seconds
    const fetchStatus = async () => {
      try {
        const status = await api.getSystemStatus()
        setSystemStatus(status)
      } catch (error) {
        console.error('Error fetching status:', error)
      }
    }

    fetchStatus()
    const interval = setInterval(fetchStatus, 10000)

    return () => clearInterval(interval)
  }, [])

  const handleStartTrading = async () => {
    try {
      await api.startTrading()
      setTradingActive(true)
    } catch (error) {
      console.error('Error starting trading:', error)
    }
  }

  const handleStopTrading = async () => {
    try {
      await api.stopTrading()
      setTradingActive(false)
    } catch (error) {
      console.error('Error stopping trading:', error)
    }
  }

  const handleEmergencyStop = async () => {
    if (confirm('Are you sure you want to activate EMERGENCY STOP? This will close all positions!')) {
      try {
        await api.emergencyStop()
        setTradingActive(false)
      } catch (error) {
        console.error('Error activating emergency stop:', error)
      }
    }
  }

  return (
    <div className="min-h-screen bg-gray-900 text-white">
      {/* Header */}
      <header className="bg-gray-800 border-b border-gray-700 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center space-x-3">
            <TrendingUp className="w-8 h-8 text-blue-500" />
            <div>
              <h1 className="text-2xl font-bold">SuperBot</h1>
              <p className="text-sm text-gray-400">Algorithmic Trading Platform v1.0</p>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            {/* Connection Status */}
            <ConnectionStatus connected={connected} />

            {/* Trading Controls */}
            <div className="flex space-x-2">
              {!tradingActive ? (
                <button
                  onClick={handleStartTrading}
                  className="flex items-center space-x-2 bg-green-600 hover:bg-green-700 px-4 py-2 rounded-lg transition"
                >
                  <PlayCircle className="w-5 h-5" />
                  <span>Start Trading</span>
                </button>
              ) : (
                <button
                  onClick={handleStopTrading}
                  className="flex items-center space-x-2 bg-yellow-600 hover:bg-yellow-700 px-4 py-2 rounded-lg transition"
                >
                  <PauseCircle className="w-5 h-5" />
                  <span>Pause Trading</span>
                </button>
              )}

              <button
                onClick={handleEmergencyStop}
                className="flex items-center space-x-2 bg-red-600 hover:bg-red-700 px-4 py-2 rounded-lg transition"
              >
                <AlertCircle className="w-5 h-5" />
                <span>Emergency Stop</span>
              </button>
            </div>

            {/* Settings Button */}
            <button className="p-2 hover:bg-gray-700 rounded-lg transition">
              <Settings className="w-6 h-6" />
            </button>
          </div>
        </div>

        {/* Status Bar */}
        {systemStatus && (
          <div className="mt-4 flex items-center space-x-6 text-sm">
            <div className="flex items-center space-x-2">
              <span className="text-gray-400">Exchange:</span>
              <span className="font-semibold">{systemStatus.connection.exchange}</span>
              <span className={`px-2 py-1 rounded text-xs ${
                systemStatus.connection.testnet ? 'bg-yellow-600' : 'bg-green-600'
              }`}>
                {systemStatus.connection.testnet ? 'TESTNET' : 'LIVE'}
              </span>
            </div>

            <div className="flex items-center space-x-2">
              <span className="text-gray-400">Balance:</span>
              <span className="font-semibold">${systemStatus.portfolio.balance.toFixed(2)}</span>
            </div>

            <div className="flex items-center space-x-2">
              <span className="text-gray-400">Positions:</span>
              <span className="font-semibold">{systemStatus.portfolio.open_positions}/{systemStatus.risk.max_positions}</span>
            </div>

            <div className="flex items-center space-x-2">
              <span className="text-gray-400">Daily P&L:</span>
              <span className={`font-semibold ${
                systemStatus.portfolio.daily_realized_pnl >= 0 ? 'text-green-400' : 'text-red-400'
              }`}>
                ${systemStatus.portfolio.daily_realized_pnl.toFixed(2)} ({systemStatus.portfolio.daily_pnl_pct.toFixed(2)}%)
              </span>
            </div>

            {tradingActive && (
              <div className="flex items-center space-x-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
                <span className="text-green-400 font-semibold">LIVE TRADING</span>
              </div>
            )}
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="container mx-auto px-6 py-6 space-y-6">
        {/* Tabs */}
        <div className="flex space-x-1 bg-gray-800 p-1 rounded-lg">
          <button
            onClick={() => setActiveTab('overview')}
            className={`flex items-center space-x-2 px-6 py-3 rounded-lg transition ${
              activeTab === 'overview' ? 'bg-blue-600 text-white' : 'text-gray-400 hover:bg-gray-700'
            }`}
          >
            <Activity className="w-5 h-5" />
            <span>Overview</span>
          </button>
          <button
            onClick={() => setActiveTab('charts')}
            className={`flex items-center space-x-2 px-6 py-3 rounded-lg transition ${
              activeTab === 'charts' ? 'bg-blue-600 text-white' : 'text-gray-400 hover:bg-gray-700'
            }`}
          >
            <LineChart className="w-5 h-5" />
            <span>Charts</span>
          </button>
          <button
            onClick={() => setActiveTab('analytics')}
            className={`flex items-center space-x-2 px-6 py-3 rounded-lg transition ${
              activeTab === 'analytics' ? 'bg-blue-600 text-white' : 'text-gray-400 hover:bg-gray-700'
            }`}
          >
            <BarChart3 className="w-5 h-5" />
            <span>Analytics</span>
          </button>
        </div>

        {/* Tab Content */}
        {activeTab === 'overview' && (
          <>
            {/* Dashboard Stats */}
            <Dashboard systemStatus={systemStatus} />

            {/* Positions */}
            <PositionMonitor />

            {/* Activity Log */}
            <ActivityLog messages={messages} />
          </>
        )}

        {activeTab === 'charts' && (
          <div className="space-y-6">
            <TradingChart symbol="BTC/USDT" timeframe="5m" />
            <TradingChart symbol="ETH/USDT" timeframe="5m" />
          </div>
        )}

        {activeTab === 'analytics' && (
          <PerformanceAnalytics />
        )}
      </main>
    </div>
  )
}

export default App
