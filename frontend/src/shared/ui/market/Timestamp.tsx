import { formatAbsoluteIst, formatRelativeTime } from '@/shared/lib/time';
import { Tooltip } from '@/shared/ui/controls/Tooltip';
import styles from './Timestamp.module.css';

interface TimestampProps {
  value: string;
}

export function Timestamp({ value }: TimestampProps) {
  const absolute = formatAbsoluteIst(value);
  const relative = formatRelativeTime(value);
  return (
    <Tooltip content={absolute}>
      <button type="button" className={`${styles.timestamp} numeric`} aria-label={absolute}>
        <time dateTime={value}>{relative} · IST</time>
      </button>
    </Tooltip>
  );
}
