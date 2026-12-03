import { WatchlistSection } from '@/features/watchlist';
import { MarketHeadlines } from './MarketHeadlines';
import styles from './DashboardPage.module.css';

export function DashboardPage() {
  return (
    <div className={styles.dashboard}>
      <section className={styles.intro}>
        <p className={styles.kicker}>The daily market note</p>
        <h1>Clarity before conviction.</h1>
        <p>
          Follow the companies you care about. Each quote shows its source, retrieval time, and
          whether it came from a saved result.
        </p>
      </section>
      <WatchlistSection />
      <MarketHeadlines />
    </div>
  );
}
