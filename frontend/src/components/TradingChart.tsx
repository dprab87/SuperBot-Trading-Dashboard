import React, { useEffect, useRef, useState } from 'react';
import { createChart, IChartApi, ISeriesApi, CandlestickData, LineData } from 'lightweight-charts';
import api from '../services/api';

interface TradingChartProps {
  symbol: string;
  timeframe: string;
}

interface Indicator {
  type: 'line' | 'area';
  name: string;
  color: string;
  series?: ISeriesApi<'Line' | 'Area'>;
}

const TradingChart: React.FC<TradingChartProps> = ({ symbol, timeframe }) => {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candlestickSeriesRef = useRef<ISeriesApi<'Candlestick'> | null>(null);
  const [indicators, setIndicators] = useState<Indicator[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    // Create chart
    const chart = createChart(chartContainerRef.current, {
      width: chartContainerRef.current.clientWidth,
      height: 600,
      layout: {
        background: { color: '#1a1b1e' },
        textColor: '#d1d4dc',
      },
      grid: {
        vertLines: { color: '#2b2b43' },
        horzLines: { color: '#2b2b43' },
      },
      crosshair: {
        mode: 1,
      },
      rightPriceScale: {
        borderColor: '#2b2b43',
      },
      timeScale: {
        borderColor: '#2b2b43',
        timeVisible: true,
        secondsVisible: false,
      },
    });

    chartRef.current = chart;

    // Create candlestick series
    const candlestickSeries = chart.addCandlestickSeries({
      upColor: '#26a69a',
      downColor: '#ef5350',
      borderVisible: false,
      wickUpColor: '#26a69a',
      wickDownColor: '#ef5350',
    });

    candlestickSeriesRef.current = candlestickSeries;

    // Fetch and display data
    fetchChartData();

    // Handle resize
    const handleResize = () => {
      if (chartContainerRef.current && chartRef.current) {
        chartRef.current.applyOptions({
          width: chartContainerRef.current.clientWidth,
        });
      }
    };

    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, [symbol, timeframe]);

  const fetchChartData = async () => {
    try {
      setLoading(true);
      const response = await api.get(`/api/market/chart/${symbol}`, {
        params: { timeframe, limit: 500 },
      });

      const data = response.data;

      // Format candlestick data
      const candlestickData: CandlestickData[] = data.ohlcv.map((candle: any) => ({
        time: candle.timestamp / 1000,
        open: candle.open,
        high: candle.high,
        low: candle.low,
        close: candle.close,
      }));

      candlestickSeriesRef.current?.setData(candlestickData);

      // Add EMA indicators
      if (data.indicators?.ema_20) {
        addIndicator('EMA 20', data.indicators.ema_20, '#2196F3', 'line');
      }
      if (data.indicators?.ema_50) {
        addIndicator('EMA 50', data.indicators.ema_50, '#FF9800', 'line');
      }
      if (data.indicators?.ema_200) {
        addIndicator('EMA 200', data.indicators.ema_200, '#9C27B0', 'line');
      }

      // Add signals as markers
      if (data.signals) {
        const markers = data.signals.map((signal: any) => ({
          time: signal.timestamp / 1000,
          position: signal.side === 'long' ? 'belowBar' : 'aboveBar',
          color: signal.side === 'long' ? '#26a69a' : '#ef5350',
          shape: signal.side === 'long' ? 'arrowUp' : 'arrowDown',
          text: `${signal.strategy} ${(signal.confidence * 100).toFixed(0)}%`,
        }));
        candlestickSeriesRef.current?.setMarkers(markers);
      }

      setLoading(false);
    } catch (error) {
      console.error('Error fetching chart data:', error);
      setLoading(false);
    }
  };

  const addIndicator = (
    name: string,
    data: Array<{ timestamp: number; value: number }>,
    color: string,
    type: 'line' | 'area'
  ) => {
    if (!chartRef.current) return;

    const lineData: LineData[] = data.map((point) => ({
      time: point.timestamp / 1000,
      value: point.value,
    }));

    const series =
      type === 'line'
        ? chartRef.current.addLineSeries({
            color,
            lineWidth: 2,
            title: name,
          })
        : chartRef.current.addAreaSeries({
            topColor: color + '80',
            bottomColor: color + '00',
            lineColor: color,
            lineWidth: 2,
            title: name,
          });

    series.setData(lineData);

    setIndicators((prev) => [...prev, { type, name, color, series }]);
  };

  const toggleIndicator = (name: string, enabled: boolean) => {
    const indicator = indicators.find((ind) => ind.name === name);
    if (indicator?.series && chartRef.current) {
      if (enabled) {
        indicator.series.applyOptions({ visible: true });
      } else {
        indicator.series.applyOptions({ visible: false });
      }
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg shadow-lg p-4">
      <div className="flex justify-between items-center mb-4">
        <div>
          <h3 className="text-xl font-bold text-white">
            {symbol} - {timeframe}
          </h3>
        </div>
        <div className="flex space-x-2">
          <button
            onClick={fetchChartData}
            className="px-3 py-1 bg-blue-600 text-white rounded hover:bg-blue-700 text-sm"
          >
            Refresh
          </button>
        </div>
      </div>

      {loading && (
        <div className="flex justify-center items-center h-[600px]">
          <div className="text-white">Loading chart...</div>
        </div>
      )}

      <div ref={chartContainerRef} className={loading ? 'hidden' : ''} />

      <div className="mt-4 flex flex-wrap gap-2">
        {indicators.map((indicator) => (
          <label key={indicator.name} className="flex items-center space-x-2 text-sm">
            <input
              type="checkbox"
              defaultChecked
              onChange={(e) => toggleIndicator(indicator.name, e.target.checked)}
              className="rounded"
            />
            <span style={{ color: indicator.color }}>{indicator.name}</span>
          </label>
        ))}
      </div>
    </div>
  );
};

export default TradingChart;
