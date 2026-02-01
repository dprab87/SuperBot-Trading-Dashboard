import { useEffect, useRef } from 'react'
import { Activity, AlertTriangle, Info, CheckCircle, XCircle } from 'lucide-react'
import { formatDistanceToNow } from 'date-fns'
import { WebSocketMessage } from '../hooks/useWebSocket'

interface ActivityLogProps {
  messages: WebSocketMessage[]
}

export default function ActivityLog({ messages }: ActivityLogProps) {
  const logRef = useRef<HTMLDivElement>(null)
  const [autoScroll, setAutoScroll] = useState(true)

  useEffect(() => {
    if (autoScroll && logRef.current) {
      logRef.current.scrollTop = logRef.current.scrollHeight
    }
  }, [messages, autoScroll])

  const getIcon = (type: string, level?: string) => {
    if (type === 'log') {
      switch (level) {
        case 'ERROR':
          return <XCircle className="w-4 h-4 text-red-400" />
        case 'WARNING':
          return <AlertTriangle className="w-4 h-4 text-yellow-400" />
        case 'INFO':
          return <Info className="w-4 h-4 text-blue-400" />
        default:
          return <Activity className="w-4 h-4 text-gray-400" />
      }
    }
    switch (type) {
      case 'signal':
        return <Activity className="w-4 h-4 text-purple-400" />
      case 'trade':
        return <CheckCircle className="w-4 h-4 text-green-400" />
      case 'alert':
        return <AlertTriangle className="w-4 h-4 text-yellow-400" />
      default:
        return <Activity className="w-4 h-4 text-gray-400" />
    }
  }

  const getMessageColor = (type: string, level?: string) => {
    if (type === 'log') {
      switch (level) {
        case 'ERROR':
          return 'text-red-400'
        case 'WARNING':
          return 'text-yellow-400'
        case 'INFO':
          return 'text-blue-400'
        default:
          return 'text-gray-300'
      }
    }
    return 'text-gray-300'
  }

  return (
    <div className="bg-gray-800 rounded-lg p-6">
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold">Live Activity Log</h2>
        <div className="flex items-center space-x-3">
          <label className="flex items-center space-x-2 text-sm">
            <input
              type="checkbox"
              checked={autoScroll}
              onChange={(e) => setAutoScroll(e.target.checked)}
              className="rounded"
            />
            <span>Auto-scroll</span>
          </label>
          <span className="text-sm text-gray-400">
            {messages.length} messages
          </span>
        </div>
      </div>

      <div
        ref={logRef}
        className="bg-gray-900 rounded-lg p-4 h-96 overflow-y-auto space-y-2 font-mono text-sm"
      >
        {messages.length === 0 ? (
          <p className="text-gray-500 text-center py-8">No activity yet...</p>
        ) : (
          messages.slice(-100).map((msg, index) => (
            <div
              key={index}
              className="flex items-start space-x-2 py-1 border-b border-gray-800 last:border-0"
            >
              <span className="text-gray-500 text-xs whitespace-nowrap">
                {new Date(msg.timestamp).toLocaleTimeString()}
              </span>
              {getIcon(msg.type, msg.level)}
              <span className={`flex-1 ${getMessageColor(msg.type, msg.level)}`}>
                {msg.message || JSON.stringify(msg.data || {})}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}

// Fix: Add useState import
import { useState } from 'react'
