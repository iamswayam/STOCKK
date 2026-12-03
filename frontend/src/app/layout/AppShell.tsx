import type { ReactNode } from 'react';

import { SearchBar } from '@/features/search';
import { ThemeToggle } from '@/shared/theme/ThemeToggle';
import styles from './AppShell.module.css';

interface AppShellProps {
  aboutOpen: boolean;
  onAboutToggle: () => void;
  children: ReactNode;
}

export function AppShell({ aboutOpen, onAboutToggle, children }: AppShellProps) {
  return (
    <>
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>
      <div className={styles.page}>
        <header className={styles.header}>
          <div className={styles.headerTop}>
            <a href="#main-content" className={styles.brand} aria-label="STOCKK home">
              <span className={styles.wordmark}>STOCKK</span>
              <span className={styles.tagline}>Evidence-first research for Indian equities</span>
            </a>
            <nav className={styles.headerNav} aria-label="Main navigation">
              <button
                type="button"
                onClick={onAboutToggle}
                aria-expanded={aboutOpen}
                aria-controls="about-section"
              >
                {aboutOpen ? 'Close About' : 'About'}
              </button>
              <ThemeToggle />
            </nav>
          </div>
          <div className={styles.searchRow}>
            <SearchBar />
          </div>
        </header>
        <main id="main-content" className={styles.main} tabIndex={-1}>
          {children}
        </main>
        <footer className={styles.footer}>
          <p>Data sources: Yahoo Finance and configured public news feeds.</p>
          <p>
            Research and education only. Not investment advice. Free public data may be delayed or
            unavailable.
          </p>
          <button type="button" onClick={onAboutToggle} aria-expanded={aboutOpen}>
            About STOCKK and data limitations
          </button>
        </footer>
      </div>
    </>
  );
}
