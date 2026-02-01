import { Wifi, WifiOff } from 'lucide-react'

interface ConnectionStatusProps {
  connected: boolean
}

export default function ConnectionStatus({ connected }: ConnectionStatusProps) {
  return (
    <div className="flex items-center space-x-2">
      {connected ? (
        <>
          <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse"></div>
          <Wifi className="w-5 h-5 text-green-400" />
          <span className="text-sm text-green-400">Connected</span>
        </>
      ) : (
        <>
          <div className="w-2 h-2 bg-red-500 rounded-full"></div>
          <WifiOff className="w-5 h-5 text-red-400" />
          <span className="text-sm text-red-400">Disconnected</span>
        </>
      )}
    </div>
  )
}
