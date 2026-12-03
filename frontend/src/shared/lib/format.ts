interface DecimalParts {
  negative: boolean;
  integer: string;
  fraction: string;
}

interface RoundedParts {
  negative: boolean;
  integer: bigint;
  fraction: string;
}

function expandDecimal(value: string): DecimalParts | null {
  const match = /^([+-]?)(\d+)(?:\.(\d*))?(?:e([+-]?\d+))?$/i.exec(value.trim());
  if (!match) return null;

  const sign = match[1] ?? '';
  const whole = match[2] ?? '';
  const fractional = match[3] ?? '';
  const exponent = Number(match[4] ?? '0');
  if (!Number.isSafeInteger(exponent) || Math.abs(exponent) > 10_000) return null;

  const digits = `${whole}${fractional}`;
  const point = whole.length + exponent;
  const expandedWhole =
    point <= 0 ? '0' : point >= digits.length ? digits.padEnd(point, '0') : digits.slice(0, point);
  const expandedFraction =
    point <= 0
      ? `${'0'.repeat(-point)}${digits}`
      : point >= digits.length
        ? ''
        : digits.slice(point);
  const normalizedWhole = expandedWhole.replace(/^0+(?=\d)/, '');
  const normalizedFraction = expandedFraction.replace(/0+$/, '');
  return {
    negative: sign === '-' && (/[1-9]/.test(normalizedWhole) || /[1-9]/.test(normalizedFraction)),
    integer: normalizedWhole || '0',
    fraction: normalizedFraction,
  };
}

function roundDecimal(value: string, places: number): RoundedParts | null {
  if (!Number.isInteger(places) || places < 0 || places > 20) return null;
  const parts = expandDecimal(value);
  if (!parts) return null;
  const scale = 10n ** BigInt(places);
  const kept = parts.fraction.slice(0, places).padEnd(places, '0');
  let scaled = BigInt(parts.integer) * scale + BigInt(kept || '0');
  if ((parts.fraction[places] ?? '0') >= '5') scaled += 1n;
  return {
    negative: parts.negative && scaled !== 0n,
    integer: scaled / scale,
    fraction: places === 0 ? '' : (scaled % scale).toString().padStart(places, '0'),
  };
}

function groupIndian(integer: bigint): string {
  return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 0 }).format(integer);
}

function formatDecimal(
  value: string,
  places: number,
  signMode: 'negative' | 'always' = 'negative',
) {
  const rounded = roundDecimal(value, places);
  if (!rounded) return '—';
  const sign = rounded.negative ? '-' : signMode === 'always' ? '+' : '';
  const fraction = places ? `.${rounded.fraction}` : '';
  return `${sign}${groupIndian(rounded.integer)}${fraction}`;
}

function shiftDecimal(value: string, places: number): string | null {
  const parts = expandDecimal(value);
  if (!parts) return null;
  const digits = `${parts.integer}${parts.fraction}`;
  const point = parts.integer.length + places;
  const integer =
    point <= 0 ? '0' : point >= digits.length ? digits.padEnd(point, '0') : digits.slice(0, point);
  const fraction =
    point <= 0
      ? `${'0'.repeat(-point)}${digits}`
      : point >= digits.length
        ? ''
        : digits.slice(point);
  return `${parts.negative ? '-' : ''}${integer}.${fraction || '0'}`;
}

export function formatRupees(value: string | null, places = 2): string {
  if (value === null) return '—';
  const formatted = formatDecimal(value, places);
  if (formatted === '—') return formatted;
  return formatted.startsWith('-') ? `-₹${formatted.slice(1)}` : `₹${formatted}`;
}

export function formatCrores(value: string | null, places = 2): string {
  if (value === null) return '—';
  const crores = shiftDecimal(value, -7);
  if (crores === null) return '—';
  const formatted = formatDecimal(crores, places);
  if (formatted === '—') return formatted;
  return `${formatted.startsWith('-') ? `-₹${formatted.slice(1)}` : `₹${formatted}`} Cr`;
}

export function formatPercent(fraction: string | null, places = 2): string {
  if (fraction === null) return '—';
  const percent = shiftDecimal(fraction, 2);
  if (percent === null) return '—';
  return `${formatDecimal(percent, places)}%`;
}

export function formatRatio(value: string | null, places = 2): string {
  return value === null ? '—' : `${formatDecimal(value, places)}×`;
}

export function formatSignedRupees(value: string): string {
  const rounded = roundDecimal(value, 2);
  if (!rounded) return '—';
  const formatted = formatDecimal(value, 2, 'always');
  return rounded.negative
    ? `-₹${formatted.slice(1)}`
    : `+₹${formatted.startsWith('+') ? formatted.slice(1) : formatted}`;
}

export function formatSignedPercent(value: string): string {
  const percent = shiftDecimal(value, 2);
  if (percent === null) return '—';
  const rounded = roundDecimal(percent, 2);
  if (!rounded) return '—';
  const formatted = formatDecimal(percent, 2, 'always');
  return `${formatted}%`;
}

export function isNegativeDecimal(value: string): boolean {
  return expandDecimal(value)?.negative ?? false;
}

export function formatUnavailable(value: string | null): { text: string; label?: string } {
  return value === null ? { text: '—', label: 'not available' } : { text: value };
}
