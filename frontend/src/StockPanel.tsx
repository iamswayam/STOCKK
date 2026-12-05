import { useEffect, useState } from "preact/hooks";
import type { ComponentChildren } from "preact";
import {
  fetchFundamentals,
  fetchHistory,
  fetchTechnicals,
  type FundamentalsResponse,
  type HistoryBar,
  type IndicatorValue,
  type TechnicalsResponse,
} from "./api";
import { Chart, type HistoryRange, RANGE_DAYS } from "./Chart";
import {
  formatCrores,
  formatFractionPercent,
  formatISTDateTime,
  formatISTTime,
  formatMetricValue,
  formatMultiple,
  formatPercent,
  formatRupees,
  formatSignedChange,
  formatVolume,
} from "./format";
import type { InstrumentRef } from "./store";
import { keyOf } from "./store";
import type { Tick } from "./stream";

type PanelTab = "overview" | "technicals" | "fundamentals";
const PANEL_TABS: PanelTab[] = ["overview", "technicals", "fundamentals"];
const SESSION_TAB_KEY = "stockk.panel-tab";

interface Props {
  instrument?: InstrumentRef;
  tick?: Tick;
}

function readPanelTab(): PanelTab {
  try {
    const saved = sessionStorage.getItem(SESSION_TAB_KEY);
    return saved === "technicals" || saved === "fundamentals" ? saved : "overview";
  } catch {
    return "overview";
  }
}

export function StockPanel({ instrument, tick }: Props) {
  const [tab, setTab] = useState<PanelTab>(readPanelTab);
  const [range, setRange] = useState<HistoryRange>("6M");
  const [bars, setBars] = useState<HistoryBar[]>([]);
  const [technicals, setTechnicals] = useState<TechnicalsResponse | null>(null);
  const [fundamentals, setFundamentals] = useState<FundamentalsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const instrumentKey = instrument ? keyOf(instrument) : "";

  useEffect(() => {
    try {
      sessionStorage.setItem(SESSION_TAB_KEY, tab);
    } catch {
      return;
    }
  }, [tab]);

  useEffect(() => {
    if (!instrument || tab !== "overview") return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setBars([]);
    void fetchHistory(instrument, RANGE_DAYS[range], controller.signal)
      .then((history) => setBars(history.bars))
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setBars([]);
        setError("Daily history could not be loaded.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [instrumentKey, range, tab]);

  useEffect(() => {
    if (!instrument || tab !== "technicals") return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setTechnicals(null);
    void fetchTechnicals(instrument, controller.signal)
      .then(setTechnicals)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setTechnicals(null);
        setError("Technicals could not be loaded.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [instrumentKey, tab]);

  useEffect(() => {
    if (!instrument || tab !== "fundamentals") return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
    setFundamentals(null);
    void fetchFundamentals(instrument, controller.signal)
      .then(setFundamentals)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setFundamentals(null);
        setError("Fundamentals could not be loaded.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [instrumentKey, tab]);

  if (!instrument) {
    return <section class="stock-panel panel"><p class="plain-state">Add a symbol to begin.</p></section>;
  }
  const negative = tick?.change.startsWith("-") ?? false;

  return (
    <section class="stock-panel panel" aria-label={`${instrument.symbol} research`}>
      <div class="stock-header">
        <div>
          <div class="stock-title">
            <h1>{instrument.symbol}</h1>
            <span class="exchange-tag">{instrument.exchange}</span>
          </div>
          <p>{instrument.name ?? instrument.symbol}</p>
        </div>
        <div class="stock-price">
          <strong>{formatRupees(tick?.price)}</strong>
          <span class={tick ? (negative ? "loss" : "gain") : ""}>
            {formatSignedChange(tick?.change)} &nbsp; {formatPercent(tick?.change_percent)}
          </span>
          <small>as of {formatISTTime(tick?.as_of)} IST</small>
        </div>
      </div>
      <div class="panel-tabs" role="tablist" aria-label="Stock data">
        {PANEL_TABS.map((item, index) => (
          <button
            type="button"
            role="tab"
            id={`stock-tab-${item}`}
            aria-selected={tab === item}
            aria-controls="stock-tab-panel"
            tabIndex={tab === item ? 0 : -1}
            onClick={() => setTab(item)}
            onKeyDown={(event) => {
              if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
              event.preventDefault();
              const nextIndex = (index + (event.key === "ArrowRight" ? 1 : -1) + PANEL_TABS.length) % PANEL_TABS.length;
              setTab(PANEL_TABS[nextIndex]);
              const buttons = event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]');
              buttons?.[nextIndex]?.focus();
            }}
          >
            {item[0].toUpperCase() + item.slice(1)}
          </button>
        ))}
      </div>
      <div
        id="stock-tab-panel"
        class="tab-panel"
        role="tabpanel"
        aria-labelledby={`stock-tab-${tab}`}
        tabIndex={0}
      >
        {tab === "overview" ? (
          <Overview
            bars={bars}
            error={error}
            loading={loading}
            range={range}
            setRange={setRange}
            tick={tick}
          />
        ) : tab === "technicals" ? (
          <TechnicalsView data={technicals} error={error} loading={loading} />
        ) : (
          <FundamentalsView data={fundamentals} error={error} loading={loading} />
        )}
      </div>
    </section>
  );
}

function Overview({
  bars,
  error,
  loading,
  range,
  setRange,
  tick,
}: {
  bars: HistoryBar[];
  error: string;
  loading: boolean;
  range: HistoryRange;
  setRange(range: HistoryRange): void;
  tick?: Tick;
}) {
  return (
    <>
      <div class="quote-grid">
        <Metric label="Open" value={formatRupees(tick?.open)} />
        <Metric label="High" value={formatRupees(tick?.high)} />
        <Metric label="Low" value={formatRupees(tick?.low)} />
        <Metric label="Prev close" value={formatRupees(tick?.previous_close)} />
        <Metric label="Volume" value={formatVolume(tick?.volume)} />
      </div>
      <Chart bars={bars} loading={loading} error={error} range={range} onRangeChange={setRange} tick={tick} />
    </>
  );
}

function TechnicalsView({
  data,
  error,
  loading,
}: {
  data: TechnicalsResponse | null;
  error: string;
  loading: boolean;
}) {
  if (loading) return <p class="plain-state">Loading technicals…</p>;
  if (error) return <p class="plain-state" role="status">{error}</p>;
  if (!data) return <p class="plain-state">Technicals are unavailable.</p>;
  return (
    <>
      <div class="technical-grid">
        <TechnicalBlock title="Trend">
          <TechnicalRow label="SMA 20" value={data.trend.sma20} currency />
          <TechnicalRow label="SMA 50" value={data.trend.sma50} currency />
          <TechnicalRow label="SMA 200" value={data.trend.sma200} currency />
          <TechnicalRow label="Price" value={data.trend.price} currency />
        </TechnicalBlock>
        <TechnicalBlock title="Momentum">
          <TechnicalRow label="RSI 14" value={data.momentum.rsi14} />
          <TechnicalRow label="MACD" value={data.momentum.macd.line} currency />
          <TechnicalRow label="Signal" value={data.momentum.macd.signal} currency />
          <TechnicalRow label="Histogram" value={data.momentum.macd.histogram} currency />
        </TechnicalBlock>
        <TechnicalBlock title="Volatility">
          <TechnicalRow label="Bollinger mid" value={data.volatility.bollinger.middle} currency />
          <TechnicalRow label="Upper band" value={data.volatility.bollinger.upper} currency />
          <TechnicalRow label="Lower band" value={data.volatility.bollinger.lower} currency />
          <TechnicalRow label="%B" value={data.volatility.bollinger.percent_b} />
          <TechnicalRow label="ATR 14" value={data.volatility.atr14} currency />
        </TechnicalBlock>
        <TechnicalBlock title="Range">
          <TechnicalRow label="252-day high" value={data.range.high} currency />
          <TechnicalRow label="252-day low" value={data.range.low} currency />
          <TechnicalRow label="From high" value={data.range.pct_from_high} percent />
          <TechnicalRow label="From low" value={data.range.pct_from_low} percent />
        </TechnicalBlock>
      </div>
      <p class="panel-footnote">
        Daily data, end of day; source Yahoo (delayed). {data.bars_used} bars through {data.as_of ?? "—"}.
      </p>
    </>
  );
}

function TechnicalBlock({ title, children }: { title: string; children: ComponentChildren }) {
  return (
    <section class="technical-block">
      <h2 class="section-label">{title}</h2>
      <table class="metric-table"><tbody>{children}</tbody></table>
    </section>
  );
}

function TechnicalRow({
  label,
  value,
  currency = false,
  percent = false,
}: {
  label: string;
  value: IndicatorValue;
  currency?: boolean;
  percent?: boolean;
}) {
  const direction = value.signal === "above" || value.signal === "bullish momentum" ||
    value.signal === "overbought" || value.signal === "above upper band"
    ? "up"
    : value.signal === "below" || value.signal === "bearish momentum" ||
        value.signal === "oversold" || value.signal === "below lower band"
      ? "down"
      : "";
  const signalText = value.signal === "neutral" ? "—" : value.signal;
  const display = value.value === null
    ? "—"
    : currency
      ? formatRupees(value.value)
      : `${formatMetricValue(value.value)}${percent ? "%" : ""}`;
  return (
    <tr title={value.evidence_id ?? undefined}>
      <th scope="row">{label}</th>
      <td class="numeric">{display}</td>
      <td class={`signal ${direction ? `signal-${direction}` : ""}`}>
        {direction ? `${direction === "up" ? "▲" : "▼"} ` : ""}{signalText}
      </td>
    </tr>
  );
}

function FundamentalsView({
  data,
  error,
  loading,
}: {
  data: FundamentalsResponse | null;
  error: string;
  loading: boolean;
}) {
  if (loading) return <p class="plain-state">Loading fundamentals…</p>;
  if (error) return <p class="plain-state" role="status">{error}</p>;
  if (!data) return <p class="plain-state">Fundamentals are unavailable.</p>;
  return (
    <>
      <table class="fundamentals-table">
        <tbody>
          <FundamentalRow label="P/E" value={formatMetricValue(data.pe_ratio)} />
          <FundamentalRow label="P/B" value={formatMetricValue(data.pb_ratio)} />
          <FundamentalRow label="EPS" value={formatRupees(data.eps)} />
          <FundamentalRow label="ROE" value={formatFractionPercent(data.roe)} />
          <FundamentalRow label="Dividend yield" value={formatFractionPercent(data.dividend_yield)} />
          <FundamentalRow label="Debt to equity" value={formatMultiple(data.debt_to_equity)} />
          <FundamentalRow label="Market cap (₹ cr)" value={formatCrores(data.market_cap)} />
          <FundamentalRow label="Revenue (₹ cr)" value={formatCrores(data.revenue)} />
          <FundamentalRow label="Net income (₹ cr)" value={formatCrores(data.net_income)} />
        </tbody>
      </table>
      <p class="panel-footnote">
        As of {formatISTDateTime(data.as_of)} IST. Free data may be incomplete.
      </p>
    </>
  );
}

function FundamentalRow({ label, value }: { label: string; value: string }) {
  return <tr><th scope="row">{label}</th><td class="numeric">{value}</td></tr>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div class="metric"><span>{label}</span><strong>{value}</strong></div>;
}
