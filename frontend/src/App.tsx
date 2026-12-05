import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import { Search } from "./Search";
import { StockPanel } from "./StockPanel";
import { Watchlist } from "./Watchlist";
import { applyTheme, nextTheme, readThemeMode, type ThemeMode } from "./theme";
import {
  addInstrument,
  DEFAULT_WATCHLIST,
  keyOf,
  readWatchlist,
  removeInstrument,
  WATCHLIST_KEY,
  type InstrumentRef,
  type StorageLike,
} from "./store";
import { createTickBatcher, parseStatusEvent, parseTickEvent, type StreamStatus, type Tick } from "./stream";

type StatusLabel = "Kotak live" | "Yahoo delayed" | "Offline";

function browserStorage(): StorageLike | undefined {
  try {
    return window.localStorage;
  } catch {
    return undefined;
  }
}

function statusLabel(status: StreamStatus | null): StatusLabel {
  if (!status || status.mode === "off") return "Offline";
  if (status.mode === "live" && status.state === "connected") return "Kotak live";
  return status.mode === "fallback" ? "Yahoo delayed" : "Offline";
}

export function App() {
  const storage = useMemo(browserStorage, []);
  const [watchlist, setWatchlist] = useState<InstrumentRef[]>(() => readWatchlist(storage));
  const [selectedKey, setSelectedKey] = useState(() => keyOf(watchlist[0] ?? DEFAULT_WATCHLIST[0]));
  const [ticks, setTicks] = useState<Map<string, Tick>>(() => new Map());
  const [flashKeys, setFlashKeys] = useState<Set<string>>(() => new Set());
  const [status, setStatus] = useState<StreamStatus | null>(null);
  const [theme, setTheme] = useState<ThemeMode>(readThemeMode);
  const [notice, setNotice] = useState("");
  const flashTimer = useRef<number | undefined>(undefined);

  const selected = watchlist.find((item) => keyOf(item) === selectedKey) ?? watchlist[0];
  const streamInstruments = useMemo(() => {
    const items = [...watchlist];
    if (selected && !items.some((item) => keyOf(item) === keyOf(selected))) items.push(selected);
    return items;
  }, [watchlist, selectedKey]);
  const streamSymbols = streamInstruments
    .map((item) => `${item.exchange}:${item.symbol}`)
    .join(",");

  useEffect(() => {
    if (!storage) return;
    try {
      storage.setItem(WATCHLIST_KEY, JSON.stringify(watchlist));
    } catch {
      setNotice("Watchlist could not be saved in this browser.");
    }
  }, [storage, watchlist]);

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  useEffect(() => {
    if (!streamSymbols) return;
    let source: EventSource | undefined;
    let batcher: ReturnType<typeof createTickBatcher> | undefined;
    const timer = window.setTimeout(() => {
      source = new EventSource(`/api/v1/stream?symbols=${encodeURIComponent(streamSymbols)}`);
      batcher = createTickBatcher((batch) => {
        setTicks((previous) => {
          const next = new Map(previous);
          for (const tick of batch) next.set(keyOf(tick), tick);
          return next;
        });
        const keys = new Set(batch.map(keyOf));
        setFlashKeys(keys);
        if (flashTimer.current !== undefined) window.clearTimeout(flashTimer.current);
        flashTimer.current = window.setTimeout(() => setFlashKeys(new Set()), 400);
      });
      source.addEventListener("tick", (event) => {
        const tick = parseTickEvent((event as MessageEvent<string>).data);
        if (tick) batcher?.push(tick);
      });
      source.addEventListener("status", (event) => {
        const next = parseStatusEvent((event as MessageEvent<string>).data);
        if (next) setStatus(next);
      });
      source.onerror = () => setStatus({ mode: "off", state: "failed" });
    }, 300);
    return () => {
      window.clearTimeout(timer);
      batcher?.dispose();
      source?.close();
    };
  }, [streamSymbols]);

  const add = (instrument: InstrumentRef) => {
    const next = addInstrument(watchlist, instrument);
    if (next === watchlist) {
      if (watchlist.some((item) => keyOf(item) === keyOf(instrument))) {
        setSelectedKey(keyOf(instrument));
        setNotice("");
        return;
      }
      setNotice(watchlist.length >= 20 ? "Watchlist is full (20 symbols)." : "Already in watchlist.");
      return;
    }
    setWatchlist(next);
    setSelectedKey(keyOf(instrument));
    setNotice("");
  };
  const remove = (instrument: InstrumentRef) => {
    const next = removeInstrument(watchlist, keyOf(instrument));
    setWatchlist(next);
    if (selectedKey === keyOf(instrument)) setSelectedKey(keyOf(next[0] ?? DEFAULT_WATCHLIST[0]));
  };

  return (
    <div class="app-shell">
      <header class="topbar">
        <a class="wordmark" href="/" aria-label="STOCKK home">STOCKK</a>
        <Search onAdd={add} />
        <div class="top-actions">
          <span class={`connection ${statusLabel(status) === "Kotak live" ? "is-live" : statusLabel(status) === "Yahoo delayed" ? "is-delayed" : ""}`}>
            <i aria-hidden="true" />{statusLabel(status)}
          </span>
          <button
            class="theme-button"
            type="button"
            onClick={() => setTheme((value) => nextTheme(value))}
            aria-label={`Theme: ${theme}. Click to change.`}
            title={`Theme: ${theme}`}
          >
            {theme === "light" ? "Light" : theme === "dark" ? "Dark" : "System"}
          </button>
        </div>
      </header>
      <main class="terminal-grid">
        <aside>
          <Watchlist
            instruments={watchlist}
            ticks={ticks}
            flashKeys={flashKeys}
            selectedKey={selectedKey}
            onSelect={(instrument) => setSelectedKey(keyOf(instrument))}
            onRemove={remove}
          />
          {notice && <p class="notice" role="status">{notice}</p>}
        </aside>
        <StockPanel instrument={selected} tick={selected ? ticks.get(keyOf(selected)) : undefined} />
      </main>
      <footer>Research and education only. Not investment advice. Live data from your broker, for personal use.</footer>
    </div>
  );
}
