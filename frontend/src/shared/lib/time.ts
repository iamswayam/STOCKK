const istFormatter = new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata',
  day: 'numeric',
  month: 'short',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
});

export function formatAbsoluteIst(value: string | Date): string {
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return '—';
  return `${istFormatter.format(date)} IST`;
}

export function formatRelativeTime(value: string | Date, now = new Date()): string {
  const date = value instanceof Date ? value : new Date(value);
  if (!Number.isFinite(date.getTime())) return 'time unavailable';

  const differenceSeconds = Math.round((date.getTime() - now.getTime()) / 1000);
  const magnitude = Math.abs(differenceSeconds);
  if (magnitude < 45) return differenceSeconds > 0 ? 'in a moment' : 'just now';

  const units: { size: number; label: string }[] = [
    { size: 60, label: 'min' },
    { size: 60, label: 'hr' },
    { size: 24, label: 'day' },
  ];
  let amount = differenceSeconds;
  for (const [index, unit] of units.entries()) {
    amount = Math.round(amount / unit.size);
    if (Math.abs(amount) < (units[index + 1]?.size ?? Number.POSITIVE_INFINITY)) {
      const label = Math.abs(amount) === 1 ? unit.label : `${unit.label}s`;
      return amount < 0 ? `${Math.abs(amount)} ${label} ago` : `in ${amount} ${label}`;
    }
  }
  return `${Math.abs(amount)} days ago`;
}
