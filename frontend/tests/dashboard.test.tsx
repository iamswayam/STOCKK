import '@testing-library/jest-dom/vitest';

import { render, screen } from '@testing-library/react';
import { expect, it, vi } from 'vitest';

import { App } from '@/app/App';
import { AppProviders } from '@/app/providers';
import type { components } from '@/shared/api/schema';

const quote: components['schemas']['QuoteResponse'] = {
  symbol: 'RELIANCE',
  exchange: 'NSE',
  price: '2500.50',
  previous_close: '2480.00',
  change: '20.50',
  change_percent: '0.008266129',
  volume: 1000,
  as_of: '2026-12-03T08:30:00Z',
  from_cache: false,
  evidence: {
    id: 'evidence-reliance-001',
    kind: 'quote',
    summary: 'Latest available quote',
    source_provider: 'Local test service',
    as_of: '2026-12-03T08:30:00Z',
    retrieved_at: '2026-12-03T08:30:05Z',
  },
};

const news: components['schemas']['NewsResponse'] = {
  items: [],
  source_provider: 'configured feeds',
  retrieved_at: '2026-12-03T08:30:05Z',
  from_cache: false,
};

it('renders the dense watchlist table and honest news empty state', async () => {
  window.localStorage.clear();
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: RequestInfo | URL) => {
      const path = input.toString();
      const symbol = path.match(/\/instruments\/[^/]+\/([^/]+)\/quote$/)?.[1];
      const payload = path.includes('/api/v1/news')
        ? news
        : {
            ...quote,
            symbol: symbol ?? quote.symbol,
            evidence: { ...quote.evidence, id: `evidence-${symbol ?? quote.symbol}-001` },
          };
      return new Response(JSON.stringify(payload), {
        status: 200,
        headers: { 'content-type': 'application/json' },
      });
    }),
  );
  render(
    <AppProviders>
      <App />
    </AppProviders>,
  );

  expect(screen.getByRole('table')).toBeInTheDocument();
  expect(await screen.findByText('₹2,500.50')).toBeInTheDocument();
  expect(await screen.findByRole('row', { name: /RELIANCE/ })).toBeInTheDocument();
  expect(await screen.findByRole('row', { name: /TCS/ })).toBeInTheDocument();
  expect(await screen.findByRole('row', { name: /HDFCBANK/ })).toBeInTheDocument();
  expect(await screen.findByText('No news sources are enabled yet.')).toBeInTheDocument();
  expect(screen.getByRole('columnheader', { name: 'Change' })).toBeInTheDocument();
});
