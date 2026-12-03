import { Copy, Trash2 } from 'lucide-react';
import { useState } from 'react';

import { ApiError } from '@/shared/api/ApiError';
import { formatSignedPercent } from '@/shared/lib/format';
import { Change } from '@/shared/ui/market/Change';
import { Price } from '@/shared/ui/market/Price';
import { Timestamp } from '@/shared/ui/market/Timestamp';
import { Badge } from '@/shared/ui/surfaces/Badge';
import { ErrorState } from '@/shared/ui/states/ErrorState';
import { Skeleton } from '@/shared/ui/states/Skeleton';
import type { WatchlistInstrument } from '../hooks/watchlistStorage';
import { useQuote } from '../hooks/useQuote';
import styles from './QuoteCard.module.css';

interface QuoteCardProps {
  instrument: WatchlistInstrument;
  onRemove: (instrument: WatchlistInstrument) => void;
}

export function QuoteCard({ instrument, onRemove }: QuoteCardProps) {
  const quote = useQuote(instrument);
  const [copyStatus, setCopyStatus] = useState('');
  const rowId = `quote-${instrument.exchange}-${instrument.symbol}`;

  if (quote.isPending) {
    return (
      <tr id={rowId} aria-busy="true">
        <th scope="row">{instrument.symbol}</th>
        <td>{instrument.exchange}</td>
        <td colSpan={5}>
          <Skeleton className={styles.skeleton} label={`Loading ${instrument.symbol}`} />
        </td>
      </tr>
    );
  }

  if (quote.isError) {
    const error =
      quote.error instanceof ApiError
        ? quote.error
        : ApiError.network();
    return (
      <tr id={rowId}>
        <th scope="row">{instrument.symbol}</th>
        <td>{instrument.exchange}</td>
        <td colSpan={4}>
          <ErrorState
            title={error.title}
            message={error.detail}
            requestId={error.requestId}
            onRetry={() => void quote.refetch()}
          />
        </td>
        <td>
          <button
            type="button"
            className={styles.remove}
            aria-label={`Remove ${instrument.symbol} from watchlist`}
            onClick={() => onRemove(instrument)}
          >
            <Trash2 aria-hidden="true" size={14} />
          </button>
        </td>
      </tr>
    );
  }

  const data = quote.data;
  const copyEvidence = async () => {
    if (!navigator.clipboard?.writeText) {
      setCopyStatus('Clipboard unavailable');
      return;
    }
    try {
      await navigator.clipboard.writeText(data.evidence.id);
      setCopyStatus('Evidence ID copied');
    } catch {
      setCopyStatus('Could not copy evidence ID');
    }
  };

  return (
    <tr id={rowId}>
      <th scope="row" className={styles.symbol}>
        {data.symbol}
      </th>
      <td>
        <Badge>{data.exchange}</Badge>
      </td>
      <td>
        <Price value={data.price} />
      </td>
      <td>
        <Change change={data.change} />
      </td>
      <td className="numeric">{formatSignedPercent(data.change_percent)}</td>
      <td>
        <Timestamp value={data.as_of} />
        <small className={styles.source}>{data.evidence.source_provider}</small>
      </td>
      <td>
        {data.from_cache ? <Badge className={styles.saved}>Saved</Badge> : <span>Live</span>}
        <button
          type="button"
          className={styles.evidence}
          aria-label={`Copy evidence ID for ${data.symbol}`}
          onClick={() => void copyEvidence()}
          title={copyStatus || `Evidence ${data.evidence.id}`}
        >
          <Copy aria-hidden="true" size={13} />
          <code>{data.evidence.id.slice(0, 8)}</code>
        </button>
        <button
          type="button"
          className={styles.remove}
          aria-label={`Remove ${data.symbol} from watchlist`}
          onClick={() => onRemove(instrument)}
        >
          <Trash2 aria-hidden="true" size={14} />
        </button>
        <span className={styles.srOnly} aria-live="polite">
          {copyStatus}
        </span>
      </td>
    </tr>
  );
}
