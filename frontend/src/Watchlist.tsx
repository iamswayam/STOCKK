import type { InstrumentRef } from "./store";
import { keyOf } from "./store";
import type { Tick } from "./stream";
import { formatPercent, formatRupees, formatSignedChange } from "./format";

interface Props {
  instruments: InstrumentRef[];
  ticks: Map<string, Tick>;
  flashKeys: Set<string>;
  selectedKey: string;
  onSelect(instrument: InstrumentRef): void;
  onRemove(instrument: InstrumentRef): void;
}

export function Watchlist({ instruments, ticks, flashKeys, selectedKey, onSelect, onRemove }: Props) {
  return (
    <section class="watchlist panel" aria-label="Watchlist">
      <div class="section-heading">
        <h2>Watchlist</h2>
        <span>{instruments.length}/20</span>
      </div>
      {instruments.length === 0 ? (
        <p class="plain-state">Search for a symbol to add it.</p>
      ) : (
        <table>
          <thead>
            <tr>
              <th>Symbol</th>
              <th>Last</th>
              <th>Chg</th>
              <th>Chg %</th>
              <th aria-label="Actions" />
            </tr>
          </thead>
          <tbody>
            {instruments.map((instrument) => {
              const key = keyOf(instrument);
              const tick = ticks.get(key);
              const negative = tick?.change.startsWith("-") ?? false;
              return (
                <tr
                  key={key}
                  class={selectedKey === key ? "selected" : ""}
                  onClick={() => onSelect(instrument)}
                >
                  <td>
                    <span class="watch-symbol">{instrument.symbol}</span>
                    <span class="exchange-tag">{instrument.exchange}</span>
                    {tick?.delayed && <span class="delayed-tag">delayed</span>}
                  </td>
                  <td
                    class={`numeric price-cell ${flashKeys.has(key) ? `tick-flash ${negative ? "tick-loss" : "tick-gain"}` : ""}`}
                  >
                    {formatRupees(tick?.price)}
                  </td>
                  <td class={`numeric ${tick ? (negative ? "loss" : "gain") : ""}`}>
                    {formatSignedChange(tick?.change)}
                  </td>
                  <td class={`numeric ${tick ? (negative ? "loss" : "gain") : ""}`}>
                    {formatPercent(tick?.change_percent)}
                  </td>
                  <td class="remove-cell">
                    <button
                      type="button"
                      class="remove-button"
                      aria-label={`Remove ${instrument.symbol}`}
                      onClick={(event) => {
                        event.stopPropagation();
                        onRemove(instrument);
                      }}
                    >
                      x
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      )}
    </section>
  );
}
