import { AlertCircle } from 'lucide-react';

import { Button } from '@/shared/ui/controls/Button';
import styles from './ErrorState.module.css';

interface ErrorStateProps {
  title?: string;
  message: string;
  requestId?: string | null;
  onRetry?: () => void;
}

export function ErrorState({
  title = 'This information is unavailable',
  message,
  requestId,
  onRetry,
}: ErrorStateProps) {
  return (
    <div className={styles.error} role="alert">
      <AlertCircle aria-hidden="true" size={18} />
      <div>
        <strong>{title}</strong>
        <p>{message}</p>
        {requestId ? (
          <p className={styles.reference}>
            Request reference: <code>{requestId}</code>
          </p>
        ) : null}
      </div>
      {onRetry ? (
        <Button type="button" onClick={onRetry}>
          Try again
        </Button>
      ) : null}
    </div>
  );
}
