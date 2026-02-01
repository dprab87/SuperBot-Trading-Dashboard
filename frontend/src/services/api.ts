import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export const api = {
  // Health & Status
  async healthCheck() {
    const response = await apiClient.get('/health')
    return response.data
  },

  async getSystemStatus() {
    const response = await apiClient.get('/api/status')
    return response.data
  },

  // Positions
  async getPositions() {
    const response = await apiClient.get('/api/positions')
    return response.data
  },

  async openPosition(data: any) {
    const response = await apiClient.post('/api/positions/open', data)
    return response.data
  },

  async closePosition(symbol: string, percentage: number = 100) {
    const response = await apiClient.post('/api/positions/close', { symbol, percentage })
    return response.data
  },

  // Trading Control
  async startTrading() {
    const response = await apiClient.post('/api/trading/start')
    return response.data
  },

  async stopTrading() {
    const response = await apiClient.post('/api/trading/stop')
    return response.data
  },

  async emergencyStop() {
    const response = await apiClient.post('/api/trading/emergency_stop')
    return response.data
  },

  // Market Scanner
  async triggerScan() {
    const response = await apiClient.post('/api/scan/now')
    return response.data
  },
}
