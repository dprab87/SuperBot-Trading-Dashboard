"""
Market Scanner
Scans multiple symbols in parallel for trading opportunities
"""

import asyncio
from datetime import datetime
from typing import List, Optional, Dict
import logging

from core.strategies.base import Signal
from core.strategies.cvd_strategy import CVDStrategy
from data.exchange import exchange_client
from config import settings

logger = logging.getLogger(__name__)


class MarketScanner:
    """
    Parallel market scanner for multiple strategies

    Scans configured symbols across multiple timeframes
    and generates trading signals
    """

    def __init__(self):
        self.scanning = False
        self.last_scan_time = None
        self.signals_detected = 0
        self.scan_duration = None

        # Initialize strategies
        self.strategies = []

        # CVD Strategy
        if settings.cvd_enabled:
            cvd_config = {
                'enabled': settings.cvd_enabled,
                'min_confidence': settings.cvd_min_confidence,
                'position_size_pct': settings.cvd_position_size_pct,
                'divergence_lookback': settings.cvd_divergence_lookback,
                'min_divergences': settings.cvd_min_divergences,
                'volume_threshold': settings.cvd_volume_threshold,
                'decorrelation_threshold': settings.cvd_decorrelation_threshold
            }
            self.strategies.append(CVDStrategy(cvd_config))

        # TODO: Add Fibonacci + Channel strategy
        # TODO: Add Hybrid strategy

        logger.info(f"Market scanner initialized with {len(self.strategies)} strategies")

    async def scan_symbol(
        self,
        symbol: str,
        timeframe: str
    ) -> List[Signal]:
        """
        Scan a single symbol for signals

        Args:
            symbol: Trading pair
            timeframe: Candle timeframe

        Returns:
            List of signals found
        """
        signals = []

        try:
            # Fetch OHLCV data
            data = await exchange_client.fetch_ohlcv(symbol, timeframe, limit=500)

            # FIX: Check if data is empty (could be DataFrame or None)
            if data is None or (hasattr(data, 'empty') and data.empty) or len(data) == 0:
                return signals

            # Run each strategy
            for strategy in self.strategies:
                if not strategy.enabled:
                    continue

                signal = await strategy.scan(symbol, timeframe, data)

                if signal and strategy.is_valid_signal(signal):
                    signals.append(signal)
                    logger.info(
                        f"Signal detected: {strategy.name} | {symbol} | "
                        f"{signal.side.upper()} | Confidence: {signal.confidence:.2%}"
                    )

        except Exception as e:
            logger.error(f"Error scanning {symbol}: {e}")

        return signals

    async def scan_multiple_symbols(
        self,
        symbols: List[str],
        timeframe: str = None
    ) -> List[Signal]:
        """
        Scan multiple symbols in parallel

        Args:
            symbols: List of symbols to scan
            timeframe: Timeframe (uses primary if not specified)

        Returns:
            List of all signals found
        """

        if timeframe is None:
            timeframe = settings.scanner_primary_timeframe

        logger.info(f"Scanning {len(symbols)} symbols on {timeframe}")

        start_time = datetime.utcnow()
        self.scanning = True

        # Create tasks for parallel scanning
        tasks = [self.scan_symbol(symbol, timeframe) for symbol in symbols]

        # Run with concurrency limit
        semaphore = asyncio.Semaphore(settings.max_concurrent_requests)

        async def limited_scan(task):
            async with semaphore:
                return await task

        # Execute all scans
        results = await asyncio.gather(
            *[limited_scan(task) for task in tasks],
            return_exceptions=True
        )

        # Flatten results
        all_signals = []
        for result in results:
            if isinstance(result, list):
                all_signals.extend(result)
            elif isinstance(result, Exception):
                logger.error(f"Scan task failed: {result}")

        # Update stats
        self.scanning = False
        self.last_scan_time = datetime.utcnow()
        self.scan_duration = (self.last_scan_time - start_time).total_seconds()
        self.signals_detected = len(all_signals)

        logger.info(
            f"Scan complete: {len(all_signals)} signals found in "
            f"{self.scan_duration:.2f}s"
        )

        # Sort by confidence
        all_signals.sort(key=lambda s: s.confidence, reverse=True)

        return all_signals

    async def scan_top_symbols(
        self,
        limit: int = None,
        timeframe: str = None
    ) -> List[Signal]:
        """
        Scan top symbols by volume

        Args:
            limit: Number of symbols (uses config if not specified)
            timeframe: Timeframe

        Returns:
            List of signals found
        """

        if limit is None:
            limit = settings.scanner_num_symbols

        # Get top symbols from exchange
        symbols = await exchange_client.fetch_top_symbols(
            limit=limit,
            min_volume=settings.scanner_min_volume_usdt
        )

        if not symbols:
            logger.warning("No symbols returned from exchange")
            return []

        # Scan all symbols
        signals = await self.scan_multiple_symbols(symbols, timeframe)

        return signals

    async def continuous_scan(self, interval_seconds: int = None):
        """
        Run continuous scanning loop

        Args:
            interval_seconds: Scan interval (uses config if not specified)
        """

        if interval_seconds is None:
            interval_seconds = settings.scanner_interval_seconds

        logger.info(f"Starting continuous scan (interval: {interval_seconds}s)")

        while settings.scanner_enabled:
            try:
                # Run scan
                signals = await self.scan_top_symbols()

                # TODO: Process signals (send to signal queue)

                # Wait for next interval
                await asyncio.sleep(interval_seconds)

            except Exception as e:
                logger.error(f"Error in continuous scan: {e}")
                await asyncio.sleep(interval_seconds)

    def get_status(self) -> Dict:
        """Get scanner status"""
        return {
            'scanning': self.scanning,
            'last_scan_time': self.last_scan_time,
            'signals_detected': self.signals_detected,
            'scan_duration_seconds': self.scan_duration,
            'strategies_enabled': len([s for s in self.strategies if s.enabled])
        }


# Global market scanner instance
market_scanner = MarketScanner()
