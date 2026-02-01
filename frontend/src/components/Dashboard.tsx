import { TrendingUp, TrendingDown, DollarSign, Activity, Target, AlertCircle } from 'lucide-react'

interface DashboardProps {
  systemStatus: any
}

export default function Dashboard({ systemStatus }: DashboardProps) {
  if (!systemStatus) {
    return (
      <div className="bg-gray-800 rounded-lg p-6">
        <p className="text-gray-400">Loading system status...</p>
      </div>
    )
  }

  const stats = [
    {
      title: 'Total Balance',
      value: `$${systemStatus.portfolio.balance.toFixed(2)}`,
      icon: DollarSign,
      color: 'text-blue-400',
      bgColor: 'bg-blue-500/10',
    },
    {
      title: 'Daily P&L',
      value: `$${systemStatus.portfolio.daily_realized_pnl.toFixed(2)}`,
      change: `${systemStatus.portfolio.daily_pnl_pct.toFixed(2)}%`,
      icon: systemStatus.portfolio.daily_realized_pnl >= 0 ? TrendingUp : TrendingDown,
      color: systemStatus.portfolio.daily_realized_pnl >= 0 ? 'text-green-400' : 'text-red-400',
      bgColor: systemStatus.portfolio.daily_realized_pnl >= 0 ? 'bg-green-500/10' : 'bg-red-500/10',
    },
    {
      title: 'Open Positions',
      value: systemStatus.portfolio.open_positions,
      subtitle: `Max: ${systemStatus.risk.max_positions}`,
      icon: Target,
      color: 'text-purple-400',
      bgColor: 'bg-purple-500/10',
    },
    {
      title: 'Unrealized P&L',
      value: `$${systemStatus.portfolio.total_unrealized_pnl.toFixed(2)}`,
      icon: Activity,
      color: systemStatus.portfolio.total_unrealized_pnl >= 0 ? 'text-green-400' : 'text-red-400',
      bgColor: systemStatus.portfolio.total_unrealized_pnl >= 0 ? 'bg-green-500/10' : 'bg-red-500/10',
    },
  ]

  return (
    <div className="space-y-6">
      {/* Stats Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map((stat, index) => (
          <div key={index} className="bg-gray-800 rounded-lg p-6 border border-gray-700 hover:border-gray-600 transition">
            <div className="flex items-center justify-between mb-4">
              <div className={`p-3 rounded-lg ${stat.bgColor}`}>
                <stat.icon className={`w-6 h-6 ${stat.color}`} />
              </div>
              {stat.change && (
                <span className={`text-sm font-semibold ${stat.color}`}>
                  {stat.change}
                </span>
              )}
            </div>
            <h3 className="text-gray-400 text-sm mb-1">{stat.title}</h3>
            <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
            {stat.subtitle && (
              <p className="text-sm text-gray-500 mt-1">{stat.subtitle}</p>
            )}
          </div>
        ))}
      </div>

      {/* Risk Status */}
      {systemStatus.risk && (
        <div className={`bg-gray-800 rounded-lg p-6 border ${
          systemStatus.risk.status === 'safe' ? 'border-green-500' :
          systemStatus.risk.status === 'warning' ? 'border-yellow-500' :
          'border-red-500'
        }`}>
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <AlertCircle className={`w-6 h-6 ${
                systemStatus.risk.status === 'safe' ? 'text-green-400' :
                systemStatus.risk.status === 'warning' ? 'text-yellow-400' :
                'text-red-400'
              }`} />
              <div>
                <h3 className="text-lg font-semibold">Risk Management Status</h3>
                <p className="text-gray-400 text-sm">
                  {systemStatus.risk.status === 'safe' ? 'All limits within safe range' :
                   systemStatus.risk.status === 'warning' ? 'Approaching risk limits' :
                   'Risk limits exceeded'}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-6 text-center">
              <div>
                <p className="text-gray-400 text-xs mb-1">Daily Loss</p>
                <p className="text-lg font-semibold">{systemStatus.risk.daily_loss_pct.toFixed(2)}%</p>
                <p className="text-xs text-gray-500">of {systemStatus.risk.daily_loss_limit.toFixed(0)}</p>
              </div>
              <div>
                <p className="text-gray-400 text-xs mb-1">Positions</p>
                <p className="text-lg font-semibold">{systemStatus.risk.open_positions}/{systemStatus.risk.max_positions}</p>
              </div>
              <div>
                <p className="text-gray-400 text-xs mb-1">Total Risk</p>
                <p className="text-lg font-semibold">${systemStatus.risk.total_risk.toFixed(0)}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
