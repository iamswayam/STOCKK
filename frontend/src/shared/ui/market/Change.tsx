import { Triangle } from 'lucide-react';

import { formatSignedPercent, formatSignedRupees, isNegativeDecimal } from '@/shared/lib/format';
import styles from './Change.module.css';

interface ChangeProps {
  change: string;
  changePercent?: string;
}

export function Change({ change, changePercent }: ChangeProps) {
  const negative = isNegativeDecimal(change);
  const className = negative ? styles.loss : styles.gain;
  return (
    <span className={`${styles.change} ${className} numeric`}>
      <Triangle
        aria-hidden="true"
        size={12}
        fill="currentColor"
        className={negative ? styles.down : undefined}
      />
      <span>{formatSignedRupees(change)}</span>
      {changePercent ? <span>({formatSignedPercent(changePercent)})</span> : null}
      <span className={styles.srOnly}>{negative ? 'down' : 'up'}</span>
    </span>
  );
}
