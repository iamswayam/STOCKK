import { useEffect, useRef, useState } from "preact/hooks";
import type {
  IChartApi,
  ISeriesApi,
  MouseEventHandler,
  Time,
} from "lightweight-charts";
import { formatRupees, formatVolume } from "./format";
import type { HistoryBar } from "./api";
import { mapHistoryRows, mergeLiveTick, type Candle } from "./chartData";
import type { Tick } from "./stream";

export type HistoryRange = "1M" | "3M" | "6M" | "1Y" | "5Y";
export const RANGE_DAYS: Record<HistoryRange, number> = {
  "1M": 30,
  "3M": 90,
  "6M": 180,
  "1Y": 365,
  "5Y": 1825,
};

type ChartMode = "candles" | "line";

interface Props {
  bars: HistoryBar[];
  loading: boolean;
  error: string;
  range: HistoryRange;
  onRangeChange(range: HistoryRange): void;
  tick?: Tick;
}

interface ChartColors {
  gain: string;
  loss: string;
  ink: string;
  muted: string;
  border: string;
  bg: string;
  surface: string;
}

const priceFormatter = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
});

export function Chart({ bars, loading, error, range, onRangeChange, tick }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const candlesSeriesRef = useRef<ISeriesApi<"Candlestick"> | null>(null);
  const lineSeriesRef = useRef<ISeriesApi<"Line"> | null>(null);
  const volumeSeriesRef = useRef<ISeriesApi<"Histogram"> | null>(null);
  const candlesRef = useRef<Candle[]>([]);
  const colorRef = useRef<ChartColors | null>(null);
  const [chartReady, setChartReady] = useState(false);
  const [chartError, setChartError] = useState("");
  const [mode, setMode] = useState<ChartMode>("candles");
  const [legend, setLegend] = useState<Candle | null>(null);

  useEffect(() => {
    let disposed = false;
    let chart: IChartApi | null = null;
    let resizeObserver: ResizeObserver | null = null;
    let themeObserver: MutationObserver | null = null;
    let crosshairHandler: MouseEventHandler<Time> | null = null;

    void import("lightweight-charts")
      .then(({ createChart, CandlestickSeries, LineSeries, HistogramSeries, ColorType, CrosshairMode }) => {
        const container = containerRef.current;
        if (disposed || !container) return;

        chart = createChart(container, {
          width: Math.max(container.clientWidth, 1),
          height: Math.max(container.clientHeight, 1),
          layout: {
            background: { type: ColorType.Solid, color: "transparent" },
            textColor: "#66625a",
            fontFamily: getComputedStyle(document.documentElement).fontFamily,
            attributionLogo: true,
          },
          localization: {
            locale: "en-IN",
            priceFormatter: (price: number) => priceFormatter.format(price),
            timeFormatter: formatChartDate,
          },
          grid: {
            vertLines: { color: "#e4dfd2" },
            horzLines: { color: "#e4dfd2" },
          },
          crosshair: {
            mode: CrosshairMode.Normal,
            vertLine: { labelBackgroundColor: "#ffffff" },
            horzLine: { labelBackgroundColor: "#ffffff" },
          },
          rightPriceScale: {
            borderColor: "#e4dfd2",
            minimumWidth: 84,
            scaleMargins: { top: 0.1, bottom: 0.22 },
          },
          timeScale: {
            borderColor: "#e4dfd2",
            timeVisible: false,
            tickMarkFormatter: formatChartDate,
          },
        });
        const candles = chart.addSeries(CandlestickSeries, {
          upColor: "#1b7a4b",
          downColor: "#b0372e",
          borderUpColor: "#1b7a4b",
          borderDownColor: "#b0372e",
          wickUpColor: "#1b7a4b",
          wickDownColor: "#b0372e",
          priceFormat: { type: "price", precision: 2, minMove: 0.01 },
        });
        const line = chart.addSeries(LineSeries, {
          color: "#1b1a17",
          lineWidth: 2,
          visible: false,
          priceFormat: { type: "price", precision: 2, minMove: 0.01 },
        });
        const volume = chart.addSeries(HistogramSeries, {
          priceScaleId: "volume",
          priceFormat: { type: "volume" },
          lastValueVisible: false,
          priceLineVisible: false,
        });
        chart.priceScale("volume").applyOptions({
          scaleMargins: { top: 0.8, bottom: 0 },
          visible: false,
        });
        chartRef.current = chart;
        candlesSeriesRef.current = candles;
        lineSeriesRef.current = line;
        volumeSeriesRef.current = volume;

        crosshairHandler = (event) => {
          if (event.time === undefined) {
            setLegend(candlesRef.current.at(-1) ?? null);
            return;
          }
          const time = timeKey(event.time);
          setLegend(candlesRef.current.find((candle) => candle.time === time) ?? null);
        };
        chart.subscribeCrosshairMove(crosshairHandler);

        const applyTheme = () => {
          if (!chart) return;
          const colors = readChartColors();
          colorRef.current = colors;
          chart.applyOptions({
            layout: {
              background: { type: ColorType.Solid, color: colors.bg },
              textColor: colors.muted,
            },
            grid: {
              vertLines: { color: colors.border },
              horzLines: { color: colors.border },
            },
            crosshair: {
              vertLine: { labelBackgroundColor: colors.surface },
              horzLine: { labelBackgroundColor: colors.surface },
            },
            rightPriceScale: { borderColor: colors.border },
            timeScale: { borderColor: colors.border },
          });
          candles.applyOptions({
            upColor: colors.gain,
            downColor: colors.loss,
            borderUpColor: colors.gain,
            borderDownColor: colors.loss,
            wickUpColor: colors.gain,
            wickDownColor: colors.loss,
          });
          line.applyOptions({ color: colors.ink });
          volume.setData(volumeData(candlesRef.current, colors));
        };
        applyTheme();
        themeObserver = new MutationObserver(applyTheme);
        themeObserver.observe(document.documentElement, {
          attributes: true,
          attributeFilter: ["data-theme"],
        });

        const resize = () => {
          const width = Math.floor(container.clientWidth);
          const height = Math.floor(container.clientHeight);
          if (width > 0 && height > 0) chart?.resize(width, height);
        };
        if (typeof ResizeObserver !== "undefined") {
          resizeObserver = new ResizeObserver(resize);
          resizeObserver.observe(container);
        }
        resize();
        setChartReady(true);
      })
      .catch(() => {
        if (!disposed) setChartError("Chart could not be loaded.");
      });

    return () => {
      disposed = true;
      resizeObserver?.disconnect();
      themeObserver?.disconnect();
      if (chart && crosshairHandler) chart.unsubscribeCrosshairMove(crosshairHandler);
      chart?.remove();
      chartRef.current = null;
      candlesSeriesRef.current = null;
      lineSeriesRef.current = null;
      volumeSeriesRef.current = null;
    };
  }, []);

  useEffect(() => {
    if (!chartReady) return;
    const history = mapHistoryRows(bars);
    const next = tick ? mergeLiveTick(history, tick) : history;
    candlesRef.current = next;
    setLegend(next.at(-1) ?? null);
    candlesSeriesRef.current?.setData(candlestickData(next));
    lineSeriesRef.current?.setData(lineData(next));
    volumeSeriesRef.current?.setData(volumeData(next, colorRef.current));
    if (next.length) chartRef.current?.timeScale().fitContent();
  }, [bars, chartReady]);

  useEffect(() => {
    if (!chartReady || !tick) return;
    const previous = candlesRef.current;
    const next = mergeLiveTick(previous, tick);
    if (next === previous) return;
    candlesRef.current = next;
    const latest = next.at(-1);
    if (!latest) return;
    setLegend(latest);
    candlesSeriesRef.current?.update(candlestickData([latest])[0]);
    lineSeriesRef.current?.update(lineData([latest])[0]);
    volumeSeriesRef.current?.update(volumeData([latest], colorRef.current)[0]);
  }, [chartReady, tick]);

  useEffect(() => {
    candlesSeriesRef.current?.applyOptions({ visible: mode === "candles" });
    lineSeriesRef.current?.applyOptions({ visible: mode === "line" });
  }, [chartReady, mode]);

  const visibleError = error || chartError;

  return (
    <section class="chart-section" aria-label="Daily price chart">
      <div class="chart-heading">
        <h3>Price history</h3>
        <div class="chart-controls">
          <div class="chart-mode" role="group" aria-label="Chart type">
            <button type="button" aria-pressed={mode === "candles"} onClick={() => setMode("candles")}>
              Candles
            </button>
            <button type="button" aria-pressed={mode === "line"} onClick={() => setMode("line")}>
              Line
            </button>
          </div>
          <div class="range-buttons" role="group" aria-label="History range">
            {(Object.keys(RANGE_DAYS) as HistoryRange[]).map((value) => (
              <button
                type="button"
                class={range === value ? "active" : ""}
                aria-pressed={range === value}
                key={value}
                onClick={() => onRangeChange(value)}
              >
                {value}
              </button>
            ))}
          </div>
        </div>
      </div>
      <div class="chart-legend" aria-live="polite">
        <span>{legend ? formatChartDate(legend.time) : "—"}</span>
        <span>O {legend ? formatRupees(String(legend.open)) : "—"}</span>
        <span>H {legend ? formatRupees(String(legend.high)) : "—"}</span>
        <span>L {legend ? formatRupees(String(legend.low)) : "—"}</span>
        <span>C {legend ? formatRupees(String(legend.close)) : "—"}</span>
        <span>Vol {legend ? formatVolume(legend.volume) : "—"}</span>
      </div>
      {loading ? (
        <p class="plain-state chart-state">Loading price history…</p>
      ) : visibleError ? (
        <p class="plain-state chart-state" role="status">{visibleError}</p>
      ) : !bars.length && !tick ? (
        <p class="plain-state chart-state">Daily history is unavailable.</p>
      ) : null}
      <div
        class="chart-canvas"
        ref={containerRef}
        role="img"
        aria-label={`Daily ${mode === "candles" ? "candlestick" : "line"} chart`}
      />
      <p class="chart-attribution">
        TradingView Lightweight Charts™ Copyright (c) 2025 TradingView, Inc.{" "}
        <a href="https://www.tradingview.com/" target="_blank" rel="noopener noreferrer">
          https://www.tradingview.com/
        </a>
      </p>
    </section>
  );
}

function readChartColors(): ChartColors {
  const style = getComputedStyle(document.documentElement);
  const read = (name: string, fallback: string) => style.getPropertyValue(name).trim() || fallback;
  return {
    gain: read("--gain", "#1b7a4b"),
    loss: read("--loss", "#b0372e"),
    ink: read("--ink", "#1b1a17"),
    muted: read("--muted", "#66625a"),
    border: read("--border", "#e4dfd2"),
    bg: read("--bg", "#faf8f3"),
    surface: read("--surface", "#ffffff"),
  };
}

function candlestickData(candles: readonly Candle[]) {
  return candles.map(({ time, open, high, low, close }) => ({ time, open, high, low, close }));
}

function lineData(candles: readonly Candle[]) {
  return candles.map(({ time, close }) => ({ time, value: close }));
}

function volumeData(candles: readonly Candle[], colors: ChartColors | null) {
  return candles.map((candle) => ({
    time: candle.time,
    value: candle.volume,
    color: colors
      ? candle.close >= candle.open
        ? colors.gain
        : colors.loss
      : candle.close >= candle.open
        ? "#1b7a4b"
        : "#b0372e",
  }));
}

function timeKey(time: Time): string {
  if (typeof time === "string") return time;
  if (typeof time === "number") return new Date(time * 1000).toISOString().slice(0, 10);
  return `${time.year}-${String(time.month).padStart(2, "0")}-${String(time.day).padStart(2, "0")}`;
}

function formatChartDate(time: Time): string {
  const key = timeKey(time);
  const date = new Date(`${key}T00:00:00+05:30`);
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "2-digit",
  }).format(date);
}
