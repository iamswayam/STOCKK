import { useEffect, useState } from "preact/hooks";
import { fetchHistory, type HistoryBar } from "./api";
import { Chart, type HistoryRange, RANGE_DAYS } from "./Chart";
import { formatISTTime, formatPercent, formatRupees, formatSignedChange, formatVolume } from "./format";
import type { InstrumentRef } from "./store";
import { keyOf } from "./store";
import type { Tick } from "./stream";

interface Props {
  instrument?: InstrumentRef;
  tick?: Tick;
}

export function StockPanel({ instrument, tick }: Props) {
  const [range, setRange] = useState<HistoryRange>("6M");
  const [bars, setBars] = useState<HistoryBar[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!instrument) return;
    const controller = new AbortController();
    setLoading(true);
    setError("");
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
  }, [instrument ? keyOf(instrument) : "", range]);

  if (!instrument) return <section class="stock-panel panel"><p class="plain-state">Add a symbol to begin.</p></section>;
  const name = instrument.name ?? instrument.symbol;
  const negative = tick?.change.startsWith("-") ?? false;

  return (
    <section class="stock-panel panel">
      <div class="stock-header">
        <div>
          <div class="stock-title">
            <h1>{instrument.symbol}</h1>
            <span class="exchange-tag">{instrument.exchange}</span>
          </div>
          <p>{name}</p>
        </div>
        <div class="stock-price">
          <strong>{formatRupees(tick?.price)}</strong>
          <span class={tick ? (negative ? "loss" : "gain") : ""}>
            {formatSignedChange(tick?.change)} &nbsp; {formatPercent(tick?.change_percent)}
          </span>
          <small>as of {formatISTTime(tick?.as_of)} IST</small>
        </div>
      </div>
      <div class="quote-grid">
        <Metric label="Open" value={formatRupees(tick?.open)} />
        <Metric label="High" value={formatRupees(tick?.high)} />
        <Metric label="Low" value={formatRupees(tick?.low)} />
        <Metric label="Prev close" value={formatRupees(tick?.previous_close)} />
        <Metric label="Volume" value={formatVolume(tick?.volume)} />
      </div>
      <Chart bars={bars} loading={loading} error={error} range={range} onRangeChange={setRange} />
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div class="metric"><span>{label}</span><strong>{value}</strong></div>;
}
