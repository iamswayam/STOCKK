import { ExternalLink } from 'lucide-react';

import { useMarketNews } from '../hooks/useMarketNews';
import { EmptyState } from '@/shared/ui/states/EmptyState';
import { Skeleton } from '@/shared/ui/states/Skeleton';
import { Timestamp } from '@/shared/ui/market/Timestamp';
import styles from './MarketHeadlines.module.css';

export function MarketHeadlines() {
  const news = useMarketNews();
  const items = news.data?.items ?? [];

  return (
    <section className={styles.section} aria-labelledby="market-headlines-heading">
      <div className={styles.sectionHeader}>
        <div>
          <p className={styles.kicker}>From public sources</p>
          <h2 id="market-headlines-heading">Market headlines</h2>
        </div>
        <span className={styles.caption}>Titles and links only</span>
      </div>

      {news.isPending ? (
        <div className={styles.loading} aria-label="Loading market headlines">
          {[0, 1, 2].map((item) => (
            <Skeleton key={item} className={styles.skeleton} label="Loading headline" />
          ))}
        </div>
      ) : items.length === 0 || news.isError ? (
        <EmptyState title="No news sources are enabled yet." />
      ) : (
        <ol className={styles.list}>
          {items.map((item) => (
            <li key={item.evidence_id} className={styles.item}>
              <a href={item.url} target="_blank" rel="noopener noreferrer">
                <span>{item.title}</span>
                <ExternalLink aria-hidden="true" size={15} />
              </a>
              <div className={styles.meta}>
                <span>{item.publisher}</span>
                <span aria-hidden="true">·</span>
                <Timestamp value={item.published_at} />
              </div>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
