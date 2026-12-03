import { Search } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { useWatchlist, type Exchange } from '@/features/watchlist';
import { Button } from '@/shared/ui/controls/Button';
import { ToggleGroup } from '@/shared/ui/controls/ToggleGroup';
import { normalizeSearchSymbol } from '../symbolValidation';
import styles from './SearchBar.module.css';

const popularSymbols = [
  'RELIANCE',
  'TCS',
  'HDFCBANK',
  'INFY',
  'ICICIBANK',
  'ITC',
  'SBIN',
  'BHARTIARTL',
  'LT',
  'KOTAKBANK',
  'HINDUNILVR',
  'AXISBANK',
];

export function SearchBar() {
  const [symbolInput, setSymbolInput] = useState('');
  const [exchange, setExchange] = useState<Exchange>('NSE');
  const [message, setMessage] = useState('');
  const { add } = useWatchlist();

  const addSymbol = (input: string) => {
    const validation = normalizeSearchSymbol(input);
    if (!validation.valid) {
      setMessage(validation.message);
      return;
    }

    const result = add({ symbol: validation.symbol, exchange });
    setSymbolInput(validation.symbol);
    if (result === 'limit') {
      setMessage('Your watchlist is full. Remove a company before adding another.');
      return;
    }
    if (result === 'duplicate') {
      setMessage(`${validation.symbol} is already in your watchlist.`);
    } else {
      setMessage(`${validation.symbol} added to your watchlist.`);
    }
    window.requestAnimationFrame(() => {
      document.getElementById(`quote-${exchange}-${validation.symbol}`)?.scrollIntoView({
        behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
        block: 'center',
      });
    });
  };

  const onSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    addSymbol(symbolInput);
  };

  return (
    <div className={styles.search}>
      <form className={styles.form} onSubmit={onSubmit} role="search">
        <label className={styles.inputWrap}>
          <span className={styles.srOnly}>Company symbol</span>
          <Search aria-hidden="true" size={18} />
          <input
            value={symbolInput}
            onChange={(event) => {
              setSymbolInput(event.currentTarget.value);
              if (message) setMessage('');
            }}
            placeholder="Search a symbol"
            autoComplete="off"
            maxLength={24}
            aria-describedby="search-message"
          />
        </label>
        <ToggleGroup.Root
          ariaLabel="Exchange"
          value={exchange}
          onValueChange={(value) => {
            if (value === 'NSE' || value === 'BSE') setExchange(value);
          }}
          className={styles.exchange}
        >
          <ToggleGroup.Item value="NSE" className={styles.exchangeItem}>
            NSE
          </ToggleGroup.Item>
          <ToggleGroup.Item value="BSE" className={styles.exchangeItem}>
            BSE
          </ToggleGroup.Item>
        </ToggleGroup.Root>
        <Button type="submit" variant="solid" className={styles.submit}>
          Add
        </Button>
      </form>
      <div className={styles.exampleArea}>
        <div className={styles.popular}>
          <span>Popular examples, not recommendations</span>
          <div className={styles.symbols}>
            {popularSymbols.map((symbol) => (
              <button
                type="button"
                key={symbol}
                onClick={() => addSymbol(symbol)}
                className={styles.symbol}
                aria-label={`Add ${symbol} example on ${exchange}`}
              >
                {symbol}
              </button>
            ))}
          </div>
        </div>
        <p id="search-message" className={styles.message} aria-live="polite">
          {message}
        </p>
      </div>
    </div>
  );
}
