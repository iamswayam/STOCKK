import styles from './Skeleton.module.css';

interface SkeletonProps {
  className?: string | undefined;
  label?: string;
}

export function Skeleton({ className = '', label = 'Loading' }: SkeletonProps) {
  return (
    <div className={`${styles.skeleton} ${className}`.trim()} role="status" aria-label={label} />
  );
}
