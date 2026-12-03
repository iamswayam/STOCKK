import packageMetadata from '../../../package.json';
import styles from './AboutPage.module.css';

export function AboutPage({ hidden }: { hidden: boolean }) {
  return (
    <article id="about-section" className={styles.article} hidden={hidden}>
      <p className={styles.kicker}>About STOCKK</p>
      <h1>Research starts with knowing where a fact came from.</h1>
      <p className={styles.lede}>
        STOCKK is a read-only research tool for Indian equities. It brings market information and
        source notes together so you can check what supports a claim.
      </p>

      <section>
        <h2>Evidence first</h2>
        <p>
          Market figures and headlines are shown with their source and retrieval time when
          available. A headline is a link to a publisher, not a verified conclusion.
        </p>
      </section>

      <section>
        <h2>Sources and limits</h2>
        <p>
          Quotes and company figures come from Yahoo Finance through an unofficial public interface.
          Values can be delayed, missing, or temporarily unavailable. News appears only when a feed
          with permission for automated retrieval has been configured.
        </p>
      </section>

      <section className={styles.notice}>
        <h2>Research and education only</h2>
        <p>
          STOCKK is not investment advice, does not recommend securities, and does not place orders.
          Check information with original sources and a qualified professional before making
          financial decisions.
        </p>
      </section>

      <p className={`${styles.version} numeric`}>
        App version {packageMetadata.version} ·{' '}
        <a href="https://github.com/iamswayam/STOCKK" target="_blank" rel="noopener noreferrer">
          Project repository
        </a>
      </p>
    </article>
  );
}
