export function createConcurrencyLimiter(limit: number) {
  if (!Number.isInteger(limit) || limit < 1) {
    throw new RangeError('Concurrency limit must be a positive integer.');
  }
  const queue: Array<() => void> = [];
  let active = 0;

  const pump = () => {
    while (active < limit && queue.length > 0) {
      const start = queue.shift();
      if (!start) return;
      active += 1;
      start();
    }
  };

  return function runWithLimit<T>(task: () => Promise<T>): Promise<T> {
    return new Promise<T>((resolve, reject) => {
      queue.push(() => {
        void task()
          .then(resolve)
          .catch(reject)
          .finally(() => {
            active -= 1;
            pump();
          });
      });
      pump();
    });
  };
}

export const runQuoteRequest = createConcurrencyLimiter(2);
