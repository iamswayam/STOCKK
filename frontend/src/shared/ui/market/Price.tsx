import { formatRupees } from '@/shared/lib/format';
import styles from './Price.module.css';

interface PriceProps {
  value: string | null;
  className?: string;
  emphasis?: boolean;
}

export function Price({ value, className = '', emphasis = false }: PriceProps) {
  return (
    <span
      className={`${styles.price} ${emphasis ? styles.emphasis : ''} numeric ${className}`.trim()}
      aria-label={value === null ? 'not available' : undefined}
    >
      {formatRupees(value)}
    </span>
  );
}
