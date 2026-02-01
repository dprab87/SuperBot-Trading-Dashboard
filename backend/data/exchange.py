"""
Exchange connectivity wrapper using CCXT
"""

import ccxt
import ccxt.async_support as ccxt_async
from typing import Dict, List, Optional, Any
import pandas as pd
from datetime import datetime, timedelta
import asyncio
import logging

from config import settings

logger = logging.getLogger(__name__)


class ExchangeClient:
    """
    Exchange client wrapper for CCXT
    Supports multiple exchanges with unified interface
    """

    def __init__(self):
        self.exchange_name = settings.exchange
        self.testnet = settings.testnet_mode
        self.credentials = settings.api_credentials

        # Initialize sync exchange
        self.exchange = self._init_exchange(async_mode=False)

        # Initialize async exchange for concurrent requests
        self.exchange_async = self._init_exchange(async_mode=True)

        self.is_connected = False
        self.last_check = None
        self.latency_ms = None

    def _init_exchange(self, async_mode: bool = False):
        """Initialize CCXT exchange"""
        ccxt_module = ccxt_async if async_mode else ccxt

        exchange_class = getattr(ccxt_module, self.exchange_name)

        exchange_config = {
            'apiKey': self.credentials.get('apiKey'),
            'secret': self.credentials.get('secret'),
            'enableRateLimit': True,
            'timeout': settings.request_timeout_seconds * 1000,
        }

        # Testnet configuration
        if self.testnet:
            if self.exchange_name == 'bybit':
                exchange_config['hostname'] = 'api-testnet.bybit.com'
            elif self.exchange_name == 'binance':
                exchange_config['options'] = {'defaultType': 'future'}
                exchange_config['urls'] = {
                    'api': {
                        'public': 'https://testnet.binancefuture.com/fapi/v1',
                        'private': 'https://testnet.binancefuture.com/fapi/v1',
                    }
                }

        exchange = exchange_class(exchange_config)

        return exchange

    async def connect(self) -> bool:
        """Test exchange connection"""
        try:
            start_time = datetime.now()
            await self.exchange_async.load_markets()
            end_time = datetime.now()

            self.latency_ms = (end_time - start_time).total_seconds() * 1000
            self.is_connected = True
            self.last_check = datetime.now()

            logger.info(f"Connected to {self.exchange_name} (testnet={self.testnet})")
            logger.info(f"Latency: {self.latency_ms:.2f}ms")

            return True

        except Exception as e:
            logger.error(f"Failed to connect to {self.exchange_name}: {e}")
            self.is_connected = False
            return False

    async def fetch_balance(self) -> Dict[str, float]:
        """Fetch account balance"""
        try:
            balance = await self.exchange_async.fetch_balance()
            # FIX: Support multiple quote currencies
            quote_currencies = ['USDT', 'BUSD', 'USD', 'USDC']

            total = 0
            free = 0
            used = 0

            for currency in quote_currencies:
                total += balance.get('total', {}).get(currency, 0)
                free += balance.get('free', {}).get(currency, 0)
                used += balance.get('used', {}).get(currency, 0)

            return {
                'total': total,
                'free': free,
                'used': used,
            }
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            return {'total': 0, 'free': 0, 'used': 0}

    async def fetch_ohlcv(
        self,
        symbol: str,
        timeframe: str = '5m',
        limit: int = 500
    ) -> pd.DataFrame:
        """
        Fetch OHLCV data

        Args:
            symbol: Trading pair (e.g., 'BTC/USDT')
            timeframe: Candle timeframe
            limit: Number of candles

        Returns:
            DataFrame with OHLCV data
        """
        try:
            ohlcv = await self.exchange_async.fetch_ohlcv(
                symbol,
                timeframe,
                limit=limit
            )

            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )

            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df = df.sort_values('timestamp').reset_index(drop=True)

            return df

        except Exception as e:
            logger.error(f"Error fetching OHLCV for {symbol}: {e}")
            return pd.DataFrame()

    async def fetch_ticker(self, symbol: str) -> Optional[Dict]:
        """Fetch current ticker price"""
        try:
            ticker = await self.exchange_async.fetch_ticker(symbol)
            return {
                'symbol': symbol,
                'last': ticker.get('last'),
                'bid': ticker.get('bid'),
                'ask': ticker.get('ask'),
                'volume': ticker.get('quoteVolume'),
                'timestamp': datetime.utcnow()
            }
        except Exception as e:
            logger.error(f"Error fetching ticker for {symbol}: {e}")
            return None

    async def fetch_top_symbols(
        self,
        limit: int = 200,
        quote_currency: str = 'USDT',
        min_volume: float = 1000000
    ) -> List[str]:
        """
        Fetch top symbols by 24h volume

        Args:
            limit: Number of symbols to return
            quote_currency: Quote currency (USDT, BUSD, etc.)
            min_volume: Minimum 24h volume filter

        Returns:
            List of symbol strings
        """
        try:
            tickers = await self.exchange_async.fetch_tickers()

            # Filter by quote currency and volume
            filtered = []
            for symbol, ticker in tickers.items():
                if quote_currency in symbol:
                    volume = ticker.get('quoteVolume', 0)
                    if volume >= min_volume:
                        filtered.append({
                            'symbol': symbol,
                            'volume': volume
                        })

            # Sort by volume and take top N
            filtered.sort(key=lambda x: x['volume'], reverse=True)
            top_symbols = [item['symbol'] for item in filtered[:limit]]

            logger.info(f"Fetched {len(top_symbols)} top symbols")
            return top_symbols

        except Exception as e:
            logger.error(f"Error fetching top symbols: {e}")
            return []

    async def create_market_order(
        self,
        symbol: str,
        side: str,
        amount: float
    ) -> Optional[Dict]:
        """
        Create market order

        Args:
            symbol: Trading pair
            side: 'buy' or 'sell'
            amount: Order quantity

        Returns:
            Order info dict
        """
        try:
            order = await self.exchange_async.create_market_order(
                symbol,
                side,
                amount
            )

            logger.info(f"Market order created: {side} {amount} {symbol}")
            return order

        except Exception as e:
            logger.error(f"Error creating market order: {e}")
            return None

    async def create_limit_order(
        self,
        symbol: str,
        side: str,
        amount: float,
        price: float
    ) -> Optional[Dict]:
        """Create limit order"""
        try:
            order = await self.exchange_async.create_limit_order(
                symbol,
                side,
                amount,
                price
            )

            logger.info(f"Limit order created: {side} {amount} {symbol} @ {price}")
            return order

        except Exception as e:
            logger.error(f"Error creating limit order: {e}")
            return None

    async def fetch_positions(self) -> List[Dict]:
        """Fetch open positions"""
        try:
            positions = await self.exchange_async.fetch_positions()
            return [p for p in positions if float(p.get('contracts', 0)) > 0]
        except Exception as e:
            logger.error(f"Error fetching positions: {e}")
            return []

    async def close_position(self, symbol: str, side: str) -> bool:
        """Close position"""
        try:
            positions = await self.fetch_positions()

            for pos in positions:
                if pos.get('symbol') == symbol:
                    contracts = float(pos.get('contracts', 0))
                    if contracts > 0:
                        # Close by placing opposite order
                        close_side = 'sell' if side == 'long' else 'buy'
                        await self.create_market_order(symbol, close_side, contracts)
                        logger.info(f"Closed position: {symbol} {side}")
                        return True

            return False

        except Exception as e:
            logger.error(f"Error closing position: {e}")
            return False

    async def close(self):
        """Close exchange connections"""
        if self.exchange_async:
            await self.exchange_async.close()
        logger.info("Exchange connections closed")


# Global exchange client instance
exchange_client = ExchangeClient()
