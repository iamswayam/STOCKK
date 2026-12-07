import { useEffect, useMemo, useRef, useState } from "preact/hooks";
import {
  fetchInstrumentNews,
  fetchMarketNews,
  type NewsItem,
  type NewsResponse,
} from "./api";
import { AgentPanel } from "./AgentPanel";
import { Search } from "./Search";
import { StockPanel } from "./StockPanel";
import { Watchlist } from "./Watchlist";
import { formatISTDateTime } from "./format";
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
        <aside class="watchlist-column">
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
        <ResearchRail instrument={selected} />
      </main>
      <footer>Research and education only. Not investment advice. Live data from your broker, for personal use.</footer>
    </div>
  );
}

type HeadlineTab = "stock" | "market";
type RailTab = "ask" | "headlines";
const RAIL_TAB_KEY = "stockk.rail-tab";

function ResearchRail({ instrument }: { instrument?: InstrumentRef }) {
  const [tab, setTab] = useState<RailTab>(readRailTab);

  useEffect(() => {
    try {
      window.sessionStorage.setItem(RAIL_TAB_KEY, tab);
    } catch {
      return;
    }
  }, [tab]);

  return (
    <aside class="headline-rail panel" aria-label="Research">
      <div class="rail-primary-tabs" role="tablist" aria-label="Research panel">
        <button
          type="button"
          role="tab"
          id="rail-tab-ask"
          aria-controls="rail-panel-ask"
          aria-selected={tab === "ask"}
          tabIndex={tab === "ask" ? 0 : -1}
          data-rail-tab="ask"
          onClick={() => setTab("ask")}
          onKeyDown={(event) => {
            if (event.key === "ArrowRight") {
              event.preventDefault();
              setTab("headlines");
              event.currentTarget.parentElement
                ?.querySelector<HTMLButtonElement>('[data-rail-tab="headlines"]')
                ?.focus();
            }
          }}
        >
          Ask
        </button>
        <button
          type="button"
          role="tab"
          id="rail-tab-headlines"
          aria-controls="rail-panel-headlines"
          aria-selected={tab === "headlines"}
          tabIndex={tab === "headlines" ? 0 : -1}
          data-rail-tab="headlines"
          onClick={() => setTab("headlines")}
          onKeyDown={(event) => {
            if (event.key === "ArrowLeft") {
              event.preventDefault();
              setTab("ask");
              event.currentTarget.parentElement
                ?.querySelector<HTMLButtonElement>('[data-rail-tab="ask"]')
                ?.focus();
            }
          }}
        >
          Headlines
        </button>
      </div>
      <div
        id="rail-panel-ask"
        role="tabpanel"
        aria-labelledby="rail-tab-ask"
        hidden={tab !== "ask"}
      >
        <AgentPanel active={tab === "ask"} instrument={instrument} />
      </div>
      <div
        id="rail-panel-headlines"
        role="tabpanel"
        aria-labelledby="rail-tab-headlines"
        hidden={tab !== "headlines"}
      >
        <HeadlinesPanel instrument={instrument} />
      </div>
    </aside>
  );
}

function readRailTab(): RailTab {
  try {
    return window.sessionStorage.getItem(RAIL_TAB_KEY) === "ask" ? "ask" : "headlines";
  } catch {
    return "headlines";
  }
}

function HeadlinesPanel({ instrument }: { instrument?: InstrumentRef }) {
  const [tab, setTab] = useState<HeadlineTab>("stock");
  const [response, setResponse] = useState<NewsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (tab === "stock" && !instrument) {
      setResponse(null);
      return;
    }
    const controller = new AbortController();
    setLoading(true);
    setError("");
    const request = tab === "market"
      ? fetchMarketNews(controller.signal)
      : instrument
        ? fetchInstrumentNews(instrument, controller.signal)
        : Promise.resolve({ items: [], configured: false });
    void request
      .then(setResponse)
      .catch((cause: unknown) => {
        if (cause instanceof DOMException && cause.name === "AbortError") return;
        setResponse(null);
        setError("Headlines could not be loaded.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [tab, instrument ? keyOf(instrument) : ""]);

  const chooseTab = (next: HeadlineTab) => setTab(next);
  const emptyMessage = response?.configured === false
    ? "No news sources are enabled yet."
    : "No recent headlines.";

  return (
    <div class="headlines-content">
      <div class="rail-header">
        <h2 class="section-label">Headlines</h2>
        <div class="rail-tabs" role="tablist" aria-label="Headline source">
          <button
            type="button"
            role="tab"
            id="headline-tab-stock"
            aria-controls="headline-panel"
            aria-selected={tab === "stock"}
            tabIndex={tab === "stock" ? 0 : -1}
            onClick={() => chooseTab("stock")}
            onKeyDown={(event) => {
              if (event.key === "ArrowRight") {
                event.preventDefault();
                chooseTab("market");
                event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[1]?.focus();
              }
            }}
          >
            This stock
          </button>
          <button
            type="button"
            role="tab"
            id="headline-tab-market"
            aria-controls="headline-panel"
            aria-selected={tab === "market"}
            tabIndex={tab === "market" ? 0 : -1}
            onClick={() => chooseTab("market")}
            onKeyDown={(event) => {
              if (event.key === "ArrowLeft") {
                event.preventDefault();
                chooseTab("stock");
                event.currentTarget.parentElement?.querySelectorAll<HTMLButtonElement>('[role="tab"]')[0]?.focus();
              }
            }}
          >
            Market
          </button>
        </div>
      </div>
      <div id="headline-panel" role="tabpanel" aria-labelledby={`headline-tab-${tab}`}>
      {loading ? (
        <p class="plain-state">Loading headlines…</p>
      ) : error ? (
        <p class="plain-state" role="status">{error}</p>
      ) : !response?.items.length ? (
        <p class="plain-state">{emptyMessage}</p>
      ) : (
        <ol class="headline-list">
          {response.items.map((item) => <Headline key={`${item.url}:${item.published_at}`} item={item} />)}
        </ol>
      )}
      </div>
      <footer class="news-attribution">
        <small>
          News index:{" "}
          <a href="https://www.gdeltproject.org/" target="_blank" rel="noopener noreferrer">
            GDELT Project
          </a>
        </small>
      </footer>
    </div>
  );
}

function Headline({ item }: { item: NewsItem }) {
  const published = new Date(item.published_at);
  const elapsedMinutes = Math.max(0, Math.floor((Date.now() - published.getTime()) / 60_000));
  const relative = elapsedMinutes < 60
    ? `${elapsedMinutes}m ago`
    : elapsedMinutes < 1440
      ? `${Math.floor(elapsedMinutes / 60)}h ago`
      : `${Math.floor(elapsedMinutes / 1440)}d ago`;
  const publisher = item.publisher || new URL(item.url).hostname.replace(/^www\./, "");
  return (
    <li class="headline-item">
      <a href={item.url} target="_blank" rel="noopener noreferrer">{item.title}</a>
      <div class="headline-meta">
        <span>{publisher}</span>
        <time title={`${formatISTDateTime(item.published_at)} IST`}>{relative}</time>
      </div>
    </li>
  );
}
