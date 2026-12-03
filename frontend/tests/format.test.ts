import { describe, expect, it } from 'vitest';

import {
  formatCrores,
  formatPercent,
  formatRupees,
  formatSignedPercent,
} from '@/shared/lib/format';
import { formatAbsoluteIst } from '@/shared/lib/time';

describe('market display formatting', () => {
  it('uses Indian grouping and exact decimal strings for rupees and crores', () => {
    expect(formatRupees('12345678.90')).toBe('₹1,23,45,678.90');
    expect(formatCrores('12300000')).toBe('₹1.23 Cr');
  });

  it('formats fractional percentages and unavailable values', () => {
    expect(formatPercent('0.12')).toBe('12.00%');
    expect(formatSignedPercent('0.6819')).toBe('+0.68%');
    expect(formatSignedPercent('-0.123')).toBe('-0.12%');
    expect(formatRupees(null)).toBe('—');
    expect(formatPercent(null)).toBe('—');
  });

  it('converts UTC timestamps to IST across a date boundary', () => {
    expect(formatAbsoluteIst('2026-12-03T20:00:00Z')).toBe('4 Dec 2026, 01:30 IST');
  });
});
