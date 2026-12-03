import { RefreshCw } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useQueryClient } from '@tanstack/react-query';

import { queryKeys } from '@/shared/api/queryKeys';
import { Badge } from '@/shared/ui/surfaces/Badge';
import { EmptyState } from '@/shared/ui/states/EmptyState';
import { Button } from '@/shared/ui/controls/Button';
import { useWatchlist } from '../hooks/useWatchlist';
import { QuoteCard } from './QuoteCard';
import styles from './WatchlistSection.module.css';

const REFRESH_COOLDOWN_MS = 15_000;

export function WatchlistSection() {
  const { items, isExamples, remove } = useWatchlist();
  const queryClient = useQueryClient();
  const [cooldownUntil, setCooldownUntil] = useState(0);
  const [now, setNow] = useState(0);
  const remaining = Math.max(0, Math.ceil((cooldownUntil - now) / 1000));

  useEffect(() => {
    if (remaining === 0) return undefined;
    const timer = window.setInterval(() => setNow(Date.now()), 250);
    return () => window.clearInterval(timer);
  }, [remaining]);

  const refresh = () => {
    const currentTime = Date.now();
    if (currentTime < cooldownUntil) return;
    setCooldownUntil(currentTime + REFRESH_COOLDOWN_MS);
    setNow(currentTime);
    void queryClient.invalidateQueries({ queryKey: queryKeys.quotes() });
  };

  return (
    <section aria-labelledby="watchlist-heading" className={styles.section}>
      <div className={styles.sectionHeader}>
        <div>
          <div className={styles.titleRow}>
            <h2 id="watchlist-heading">Watchlist</h2>
            {isExamples ? <Badge>Examples</Badge> : null}
          </div>
          <p>Latest available quotes, one company at a time.</p>
        </div>
        <Button type="button" onClick={refresh} disabled={remaining > 0}>
          <RefreshCw aria-hidden="true" size={16} />
          {remaining > 0 ? `Refresh in ${remaining}s` : 'Refresh quotes'}
        </Button>
      </div>
      {items.length > 0 ? (
        <div className={styles.tableWrap}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">Symbol</th>
                <th scope="col">Exchange</th>
                <th scope="col">Price</th>
                <th scope="col">Change</th>
                <th scope="col">Percent</th>
                <th scope="col">As of</th>
                <th scope="col">Result</th>
              </tr>
            </thead>
            <tbody>
              {items.map((instrument) => (
                <QuoteCard
                  key={`${instrument.exchange}:${instrument.symbol}`}
                  instrument={instrument}
                  onRemove={remove}
                />
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <EmptyState title="Your watchlist is empty">
          Search for a symbol above to add a company.
        </EmptyState>
      )}
    </section>
  );
}
