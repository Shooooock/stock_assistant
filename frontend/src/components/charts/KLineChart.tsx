import { useEffect, useRef } from "react";
import { CandlestickData, createChart, HistogramData, IChartApi } from "lightweight-charts";
import type { Candle } from "../../types/api";

type Props = {
  candles: Candle[];
  showMa?: boolean;
};

function ma(candles: Candle[], window: number) {
  return candles
    .map((item, index) => {
      if (index + 1 < window) return null;
      const span = candles.slice(index + 1 - window, index + 1);
      const value = span.reduce((sum, row) => sum + row.close, 0) / window;
      return { time: item.time, value: Number(value.toFixed(2)) };
    })
    .filter(Boolean) as { time: string; value: number }[];
}

function isFiniteCandle(item: Candle) {
  return [item.open, item.high, item.low, item.close, item.volume].every((value) => Number.isFinite(value));
}

export function KLineChart({ candles, showMa = true }: Props) {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!containerRef.current) return;
    const chartCandles = candles.filter(isFiniteCandle);
    if (chartCandles.length === 0) return;

    const chart = createChart(containerRef.current, {
      layout: {
        background: { color: "#fbfcfd" },
        textColor: "#27323f"
      },
      grid: {
        vertLines: { color: "#edf1f4" },
        horzLines: { color: "#edf1f4" }
      },
      rightPriceScale: {
        borderColor: "#dbe3ea"
      },
      timeScale: {
        borderColor: "#dbe3ea",
        timeVisible: true
      },
      crosshair: {
        mode: 0
      },
      autoSize: true
    });

    const candleSeries = chart.addCandlestickSeries({
      upColor: "#d94b4b",
      downColor: "#14966b",
      wickUpColor: "#d94b4b",
      wickDownColor: "#14966b",
      borderVisible: false
    });
    const volumeSeries = chart.addHistogramSeries({
      color: "#95a3b3",
      priceFormat: { type: "volume" },
      priceScaleId: "volume"
    });
    chart.priceScale("volume").applyOptions({ scaleMargins: { top: 0.78, bottom: 0 } });

    candleSeries.setData(
      chartCandles.map<CandlestickData>((item) => ({
        time: item.time,
        open: item.open,
        high: item.high,
        low: item.low,
        close: item.close
      }))
    );
    volumeSeries.setData(
      chartCandles.map<HistogramData>((item) => ({
        time: item.time,
        value: item.volume,
        color: item.close >= item.open ? "rgba(217,75,75,.28)" : "rgba(20,150,107,.28)"
      }))
    );
    if (showMa) {
      const ma5 = chart.addLineSeries({ color: "#d59d22", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      const ma20 = chart.addLineSeries({ color: "#3f7fc2", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      const ma60 = chart.addLineSeries({ color: "#7a5fb4", lineWidth: 1, priceLineVisible: false, lastValueVisible: false });
      ma5.setData(ma(chartCandles, 5));
      ma20.setData(ma(chartCandles, 20));
      ma60.setData(ma(chartCandles, 60));
    }
    chart.timeScale().fitContent();
    chartRef.current = chart;

    return () => chart.remove();
  }, [candles, showMa]);

  if (candles.filter(isFiniteCandle).length === 0) {
    return <div className="chartLoading">暂无可绘制行情</div>;
  }

  return <div className="klineChart" ref={containerRef} />;
}
