import { useEffect, useRef, useState } from "preact/hooks";
import { searchInstruments, type SearchResult } from "./api";
import type { InstrumentRef } from "./store";

interface Props {
  onAdd(instrument: InstrumentRef): void;
}

export function Search({ onAdd }: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[]>([]);
  const [active, setActive] = useState(0);
  const [error, setError] = useState("");
  const [open, setOpen] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    const value = query.trim();
    if (value.length < 1) {
      setResults([]);
      setOpen(false);
      setError("");
      return;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      void searchInstruments(value, controller.signal)
        .then((items) => {
          setResults(items);
          setActive(0);
          setOpen(true);
          setError("");
        })
        .catch((cause: unknown) => {
          if (cause instanceof DOMException && cause.name === "AbortError") return;
          setResults([]);
          setError("Search is unavailable.");
          setOpen(true);
        });
    }, 200);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  const choose = (item: SearchResult) => {
    onAdd({ exchange: item.exchange, symbol: item.symbol, name: item.name });
    setQuery("");
    setOpen(false);
    inputRef.current?.focus();
  };

  return (
    <div class="search-wrap">
      <label class="sr-only" for="instrument-search">Search NSE and BSE</label>
      <input
        id="instrument-search"
        ref={inputRef}
        type="search"
        value={query}
        placeholder="Search symbol or company"
        autoComplete="off"
        aria-expanded={open}
        aria-controls="search-results"
        onInput={(event) => setQuery(event.currentTarget.value)}
        onFocus={() => results.length > 0 && setOpen(true)}
        onKeyDown={(event) => {
          if (!open) return;
          if (event.key === "ArrowDown") {
            event.preventDefault();
            setActive((index) => Math.min(index + 1, results.length - 1));
          } else if (event.key === "ArrowUp") {
            event.preventDefault();
            setActive((index) => Math.max(index - 1, 0));
          } else if (event.key === "Enter" && results[active]) {
            event.preventDefault();
            choose(results[active]);
          } else if (event.key === "Escape") {
            setOpen(false);
          }
        }}
        onBlur={() => setTimeout(() => setOpen(false), 120)}
      />
      {open && (results.length > 0 || error) && (
        <div class="search-results" id="search-results" role="listbox">
          {error ? (
            <p class="plain-state">{error}</p>
          ) : results.length === 0 ? (
            <p class="plain-state">No matching instruments.</p>
          ) : (
            results.map((item, index) => (
              <button
                type="button"
                role="option"
                aria-selected={index === active}
                class="search-result"
                key={`${item.exchange}:${item.symbol}`}
                onMouseDown={(event) => event.preventDefault()}
                onClick={() => choose(item)}
              >
                <span><strong>{item.symbol}</strong><small>{item.name}</small></span>
                <span class="exchange-tag">{item.exchange}</span>
              </button>
            ))
          )}
        </div>
      )}
    </div>
  );
}
