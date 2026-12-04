import { useState } from "preact/hooks";
import { formatRupees } from "./format";
import type { HistoryBar } from "./api";

export type HistoryRange = "1M" | "3M" | "6M" | "1Y";
const RANGE_DAYS: Record<HistoryRange, number> = { "1M": 30, "3M": 90, "6M": 180, "1Y": 365 };

interface Props {
  bars: HistoryBar[];
  loading: boolean;
  error: string;
  range: HistoryRange;
  onRangeChange(range: HistoryRange): void;
}

export function Chart({ bars, loading, error, range, onRangeChange }: Props) {
  const [pointerIndex, setPointerIndex] = useState<number | null>(null);
  const points = bars
    .map((bar) => ({ date: bar.trading_date, price: Number(bar.close) }))
    .filter((point) => Number.isFinite(point.price));
  const width = 720;
  const height = 220;
  const inset = { top: 16, right: 12, bottom: 20, left: 12 };
  const min = Math.min(...points.map((point) => point.price));
  const max = Math.max(...points.map((point) => point.price));
  const spread = max - min || 1;
  const plotted = points.map((point, index) => ({
    ...point,
    x: inset.left + (index / Math.max(points.length - 1, 1)) * (width - inset.left - inset.right),
    y:
      inset.top +
      ((max - point.price) / spread) * (height - inset.top - inset.bottom),
  }));
  const line = plotted.map((point) => `${point.x},${point.y}`).join(" ");
  const area = plotted.length
    ? `M ${plotted[0].x},${height - inset.bottom} L ${plotted.map((point) => `${point.x},${point.y}`).join(" L ")} L ${plotted[plotted.length - 1].x},${height - inset.bottom} Z`
    : "";
  const active = pointerIndex == null ? null : plotted[pointerIndex] ?? null;

  return (
    <section class="chart-section" aria-label="Daily close chart">
      <div class="chart-heading">
        <h3>Daily close</h3>
        <div class="range-buttons" aria-label="History range">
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
      {loading ? (
        <div class="chart-skeleton" aria-label="Loading daily history" />
      ) : error ? (
        <p class="plain-state">{error}</p>
      ) : points.length < 2 ? (
        <p class="plain-state">Daily history is unavailable.</p>
      ) : (
        <div class="chart-frame">
          <div class="chart-extrema">
            <span>{formatRupees(String(max))}</span>
            <span>{formatRupees(String(min))}</span>
          </div>
          <svg
            viewBox={`0 0 ${width} ${height}`}
            role="img"
            aria-label={`Daily closing prices from ${points[0].date} to ${points[points.length - 1].date}`}
            onPointerMove={(event) => {
              const rect = event.currentTarget.getBoundingClientRect();
              const ratio = Math.max(0, Math.min(1, (event.clientX - rect.left) / rect.width));
              setPointerIndex(Math.round(ratio * (plotted.length - 1)));
            }}
            onPointerLeave={() => setPointerIndex(null)}
          >
            <path class="chart-area" d={area} />
            <polyline class="chart-line" points={line} />
            {active && (
              <>
                <line class="chart-crosshair" x1={active.x} x2={active.x} y1={inset.top} y2={height - inset.bottom} />
                <circle class="chart-point" cx={active.x} cy={active.y} r="3" />
              </>
            )}
          </svg>
          {active && (
            <div class="chart-tooltip">
              <time>{active.date}</time><strong>{formatRupees(String(active.price))}</strong>
            </div>
          )}
        </div>
      )}
    </section>
  );
}

export { RANGE_DAYS };
