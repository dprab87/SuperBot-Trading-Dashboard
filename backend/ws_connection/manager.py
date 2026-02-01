"""
WebSocket Manager for real-time updates
"""

from fastapi import WebSocket
from typing import List, Dict, Any
import json
import asyncio
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class WebSocketManager:
    """
    Manages WebSocket connections and broadcasts real-time updates

    Handles:
    - Connection management
    - Broadcasting to all clients
    - Message formatting
    - Error handling
    """

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.message_queue = asyncio.Queue()

    async def connect(self, websocket: WebSocket):
        """Accept new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket client connected. Total: {len(self.active_connections)}")

        # Send welcome message
        await self.send_personal_message(
            {
                'type': 'connection',
                'message': 'Connected to SuperBot',
                'timestamp': datetime.utcnow().isoformat()
            },
            websocket
        )

    def disconnect(self, websocket: WebSocket):
        """Remove WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket client disconnected. Total: {len(self.active_connections)}")

    async def send_personal_message(self, message: Dict[str, Any], websocket: WebSocket):
        """Send message to specific client"""
        try:
            await websocket.send_json(message)
        except Exception as e:
            logger.error(f"Error sending personal message: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: Dict[str, Any]):
        """Broadcast message to all connected clients"""
        disconnected = []

        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Error broadcasting to client: {e}")
                disconnected.append(connection)

        # Remove disconnected clients
        for conn in disconnected:
            self.disconnect(conn)

    async def broadcast_price_update(self, symbol: str, price: float, change_pct: float):
        """Broadcast price update"""
        await self.broadcast({
            'type': 'price_update',
            'symbol': symbol,
            'price': price,
            'change_pct': change_pct,
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_signal(self, signal: Dict[str, Any]):
        """Broadcast new trading signal"""
        await self.broadcast({
            'type': 'signal',
            'data': signal,
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_trade(self, trade_info: Dict[str, Any]):
        """Broadcast trade execution"""
        await self.broadcast({
            'type': 'trade',
            'data': trade_info,
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_position_update(self, position: Dict[str, Any]):
        """Broadcast position update"""
        await self.broadcast({
            'type': 'position_update',
            'data': position,
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_log(self, level: str, category: str, message: str, metadata: Dict = None):
        """Broadcast log message"""
        await self.broadcast({
            'type': 'log',
            'level': level,
            'category': category,
            'message': message,
            'metadata': metadata or {},
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_alert(self, level: str, title: str, message: str, metadata: Dict = None):
        """Broadcast alert notification"""
        await self.broadcast({
            'type': 'alert',
            'level': level,
            'title': title,
            'message': message,
            'metadata': metadata or {},
            'timestamp': datetime.utcnow().isoformat()
        })

    async def broadcast_risk_alert(self, risk_status: Dict[str, Any]):
        """Broadcast risk management alert"""
        await self.broadcast({
            'type': 'risk_alert',
            'data': risk_status,
            'timestamp': datetime.utcnow().isoformat()
        })

    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self.active_connections)


# Global WebSocket manager instance
ws_manager = WebSocketManager()
