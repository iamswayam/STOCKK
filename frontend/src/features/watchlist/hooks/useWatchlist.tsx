import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react';

import { getLocalStorage } from '@/shared/lib/storage';
import {
  addWatchlistInstrument,
  readWatchlist,
  removeWatchlistInstrument,
  writeWatchlist,
  type AddResult,
  type WatchlistInstrument,
  type WatchlistState,
} from './watchlistStorage';

interface WatchlistContextValue extends WatchlistState {
  add: (instrument: WatchlistInstrument) => AddResult;
  remove: (instrument: WatchlistInstrument) => void;
}

const WatchlistContext = createContext<WatchlistContextValue | null>(null);

export function WatchlistProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<WatchlistState>(() => readWatchlist());

  useEffect(() => {
    writeWatchlist(state, getLocalStorage());
  }, [state]);

  const add = useCallback(
    (instrument: WatchlistInstrument): AddResult => {
      const outcome = addWatchlistInstrument(state, instrument);
      setState(outcome.state);
      return outcome.result;
    },
    [state],
  );

  const remove = useCallback((instrument: WatchlistInstrument) => {
    setState((current) => removeWatchlistInstrument(current, instrument));
  }, []);

  const value = useMemo(() => ({ ...state, add, remove }), [state, add, remove]);
  return <WatchlistContext.Provider value={value}>{children}</WatchlistContext.Provider>;
}

export function useWatchlist(): WatchlistContextValue {
  const value = useContext(WatchlistContext);
  if (!value) {
    throw new Error('useWatchlist must be used within WatchlistProvider.');
  }
  return value;
}
