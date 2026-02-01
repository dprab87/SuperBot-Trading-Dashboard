import { useEffect, useState } from 'react'
import { TrendingUp, TrendingDown, X, Edit } from 'lucide-react'
import { api } from '../services/api'
import { formatDistanceToNow } from 'date-fns'

export default function PositionMonitor() {
  const [positions, setPositions] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchPositions()
    const interval = setInterval(fetchPositions, 5000) // Update every 5 seconds
    return () => clearInterval(interval)
  }, [])

  const fetchPositions = async () => {
    try {
      const data = await api.getPositions()
      setPositions(data)
      setLoading(false)
    } catch (error) {
      console.error('Error fetching positions:', error)
      setLoading(false)
    }
  }

  const handleClosePosition = async (symbol: string, percentage: number = 100) => {
    if (confirm(`Close ${percentage}% of ${symbol} position?`)) {
      try {
        await api.closePosition(symbol, percentage)
        await fetchPositions()
      } catch (error) {
        console.error('Error closing position:', error)
      }
    }
  }

  if (loading) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <h2 className="text-xl font-bold mb-4">Open Positions</h2>
        <p className="text-gray-400">Loading positions...</p>
      </div>
    )
  }

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <div className="flex items-center justify-between mb-6">
        <h2 className="text-xl font-bold">Open Positions ({positions.length})</h2>
        <button
          onClick={fetchPositions}
          className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm transition"
        >
          Refresh
        </button>
      </div>

      {positions.length === 0 ? (
        <p className="text-gray-400 text-center py-8">No open positions</p>
      ) : (
        <div className="space-y-4">
          {positions.map((position) => (
            <div
              key={position.id}
              className="bg-gray-900 rounded-lg p-4 border border-gray-700 hover:border-gray-600 transition"
            >
              <div className="flex items-center justify-between">
                {/* Position Info */}
                <div className="flex-1">
                  <div className="flex items-center space-x-3 mb-2">
                    <h3 className="text-lg font-bold">{position.symbol}</h3>
                    <span className={`px-2 py-1 rounded text-xs font-semibold ${
                      position.side === 'long' ? 'bg-green-600' : 'bg-red-600'
                    }`}>
                      {position.side.toUpperCase()}
                    </span>
                    <span className="text-sm text-gray-400">{position.strategy}</span>
                  </div>

                  <div className="grid grid-cols-4 gap-4 text-sm">
                    <div>
                      <p className="text-gray-400">Entry</p>
                      <p className="font-semibold">${position.entry_price.toFixed(4)}</p>
                    </div>
                    <div>
                      <p className="text-gray-400">Current</p>
                      <p className="font-semibold">${position.current_price?.toFixed(4) || '-'}</p>
                    </div>
                    <div>
                      <p className="text-gray-400">Quantity</p>
                      <p className="font-semibold">{position.quantity.toFixed(4)}</p>
                    </div>
                    <div>
                      <p className="text-gray-400">P&L</p>
                      <p className={`font-semibold ${
                        (position.unrealized_pnl || 0) >= 0 ? 'text-green-400' : 'text-red-400'
                      }`}>
                        ${(position.unrealized_pnl || 0).toFixed(2)} ({(position.unrealized_pnl_pct || 0).toFixed(2)}%)
                      </p>
                    </div>
                  </div>

                  {/* Stop Loss & Take Profits */}
                  <div className="mt-3 flex items-center space-x-4 text-xs">
                    <div>
                      <span className="text-gray-400">SL:</span>
                      <span className="ml-1 text-red-400">${position.stop_loss.toFixed(4)}</span>
                    </div>
                    {position.trailing_stop && (
                      <div>
                        <span className="text-gray-400">Trailing:</span>
                        <span className="ml-1 text-yellow-400">${position.trailing_stop.toFixed(4)}</span>
                      </div>
                    )}
                    <div>
                      <span className="text-gray-400">TP1:</span>
                      <span className={`ml-1 ${position.tp1_hit ? 'text-green-400 line-through' : 'text-green-300'}`}>
                        ${position.take_profit_1?.toFixed(4) || '-'}
                      </span>
                    </div>
                    {position.take_profit_2 && (
                      <div>
                        <span className="text-gray-400">TP2:</span>
                        <span className={`ml-1 ${position.tp2_hit ? 'text-green-400 line-through' : 'text-green-300'}`}>
                          ${position.take_profit_2.toFixed(4)}
                        </span>
                      </div>
                    )}
                    <div className="text-gray-500">
                      Opened {formatDistanceToNow(new Date(position.opened_at), { addSuffix: true })}
                    </div>
                  </div>
                </div>

                {/* Action Buttons */}
                <div className="flex flex-col space-y-2 ml-4">
                  <button
                    onClick={() => handleClosePosition(position.symbol, 50)}
                    className="px-3 py-1 bg-yellow-600 hover:bg-yellow-700 rounded text-xs transition"
                  >
                    Close 50%
                  </button>
                  <button
                    onClick={() => handleClosePosition(position.symbol, 100)}
                    className="px-3 py-1 bg-red-600 hover:bg-red-700 rounded text-xs transition"
                  >
                    Close All
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
