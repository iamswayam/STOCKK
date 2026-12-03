from __future__ import annotations

import asyncio
from collections.abc import AsyncGenerator
from contextlib import suppress
from dataclasses import dataclass

from stockk.application.ports.live_feed import LiveFeed
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.live_tick import LiveTick


@dataclass(slots=True)
class _Client:
    instruments: dict[str, Instrument]
    queue: asyncio.Queue[LiveTick]


class LiveQuoteHub:
    def __init__(self, feed: LiveFeed, *, queue_size: int = 64) -> None:
        if queue_size < 1:
            raise ValueError("queue_size must be positive.")
        self._feed = feed
        self._queue_size = queue_size
        self._clients: dict[int, _Client] = {}
        self._subscription_counts: dict[str, int] = {}
        self._instruments: dict[str, Instrument] = {}
        self._latest: dict[str, LiveTick] = {}
        self._lock = asyncio.Lock()
        self._listener: asyncio.Task[None] | None = None
        self._next_client_id = 0

    async def start(self) -> None:
        if self._listener is None:
            self._listener = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        if self._listener is not None:
            self._listener.cancel()
            with suppress(asyncio.CancelledError):
                await self._listener
            self._listener = None
        async with self._lock:
            for instrument in self._instruments.values():
                await self._feed.unsubscribe(instrument)
            self._clients.clear()
            self._subscription_counts.clear()
            self._instruments.clear()

    async def _listen(self) -> None:
        async for tick in self._feed.ticks():
            key = tick.instrument.key
            self._latest[key] = tick
            for client in tuple(self._clients.values()):
                if key in client.instruments:
                    self._offer(client.queue, tick)

    def _offer(self, queue: asyncio.Queue[LiveTick], tick: LiveTick) -> None:
        if queue.full():
            queue.get_nowait()
        queue.put_nowait(tick)

    async def subscribe(
        self, instruments: tuple[Instrument, ...]
    ) -> AsyncGenerator[LiveTick, None]:
        unique = {instrument.key: instrument for instrument in instruments}
        if not unique:
            raise ValueError("At least one instrument is required.")
        client_id = self._next_client_id
        self._next_client_id += 1
        client = _Client(unique, asyncio.Queue(maxsize=self._queue_size))

        async with self._lock:
            self._clients[client_id] = client
            processed: list[tuple[str, Instrument]] = []
            try:
                for key, instrument in unique.items():
                    count = self._subscription_counts.get(key, 0)
                    self._instruments[key] = instrument
                    self._subscription_counts[key] = count + 1
                    processed.append((key, instrument))
                    if count == 0:
                        await self._feed.subscribe(instrument)
                    latest = self._latest.get(key)
                    if latest is not None:
                        self._offer(client.queue, latest)
            except BaseException:
                self._clients.pop(client_id, None)
                for key, instrument in processed:
                    count = self._subscription_counts.get(key, 0)
                    if count <= 1:
                        self._subscription_counts.pop(key, None)
                        self._instruments.pop(key, None)
                        await self._feed.unsubscribe(instrument)
                    else:
                        self._subscription_counts[key] = count - 1
                raise

        try:
            while True:
                yield await client.queue.get()
        finally:
            async with self._lock:
                self._clients.pop(client_id, None)
                for key, instrument in unique.items():
                    count = self._subscription_counts.get(key, 0)
                    if count == 0:
                        continue
                    count -= 1
                    if count == 0:
                        del self._subscription_counts[key]
                        self._instruments.pop(key, None)
                        await self._feed.unsubscribe(instrument)
                    else:
                        self._subscription_counts[key] = count
