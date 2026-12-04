import asyncio
from collections.abc import AsyncIterator
from datetime import UTC, datetime
from decimal import Decimal
from typing import Literal

import pytest

from stockk.application.services.live_quotes import LiveQuoteHub
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.live_tick import LiveTick

INSTRUMENT = Instrument("RELIANCE", Exchange.NSE)


class FakeFeed:
    def __init__(self) -> None:
        self.queue: asyncio.Queue[LiveTick] = asyncio.Queue()
        self.subscribed: list[Instrument] = []
        self.unsubscribed: list[Instrument] = []

    @property
    def status(self) -> Literal["connected"]:
        return "connected"

    @property
    def last_tick_at(self) -> datetime | None:
        return None

    @property
    def last_error_stage(self) -> None:
        return None

    @property
    def last_error_reason(self) -> None:
        return None

    async def start(self) -> None:
        return

    async def stop(self) -> None:
        return

    async def subscribe(self, instrument: Instrument) -> None:
        self.subscribed.append(instrument)

    async def unsubscribe(self, instrument: Instrument) -> None:
        self.unsubscribed.append(instrument)

    async def ticks(self) -> AsyncIterator[LiveTick]:
        while True:
            yield await self.queue.get()


def tick(price: str) -> LiveTick:
    value = Decimal(price)
    return LiveTick(
        INSTRUMENT,
        value,
        Decimal("99"),
        value,
        value,
        value,
        1,
        datetime(2026, 12, 3, 10, 0, tzinfo=UTC),
    )


async def _next(iterator: AsyncIterator[LiveTick]) -> LiveTick:
    return await anext(iterator)


@pytest.mark.anyio
async def test_two_clients_share_one_broker_subscription_and_last_client_unsubscribes() -> None:
    feed = FakeFeed()
    hub = LiveQuoteHub(feed)
    await hub.start()
    first = hub.subscribe((INSTRUMENT,))
    second = hub.subscribe((INSTRUMENT,))
    first_wait = asyncio.create_task(_next(first))
    await asyncio.sleep(0)
    second_wait = asyncio.create_task(_next(second))
    await asyncio.sleep(0)

    assert feed.subscribed == [INSTRUMENT]
    await feed.queue.put(tick("100"))
    assert await first_wait == tick("100")
    assert await second_wait == tick("100")

    await first.aclose()
    assert feed.unsubscribed == []
    await second.aclose()
    assert feed.unsubscribed == [INSTRUMENT]
    await hub.stop()


@pytest.mark.anyio
async def test_new_client_receives_latest_tick_immediately() -> None:
    feed = FakeFeed()
    hub = LiveQuoteHub(feed)
    await hub.start()
    first = hub.subscribe((INSTRUMENT,))
    first_wait = asyncio.create_task(_next(first))
    await asyncio.sleep(0)
    await feed.queue.put(tick("100"))
    assert await first_wait == tick("100")
    await first.aclose()

    second = hub.subscribe((INSTRUMENT,))
    assert await asyncio.wait_for(_next(second), timeout=1) == tick("100")

    await second.aclose()
    await hub.stop()


@pytest.mark.anyio
async def test_slow_client_queue_drops_oldest_tick() -> None:
    feed = FakeFeed()
    hub = LiveQuoteHub(feed, queue_size=1)
    await hub.start()
    stream = hub.subscribe((INSTRUMENT,))
    initial = asyncio.create_task(_next(stream))
    await asyncio.sleep(0)
    await feed.queue.put(tick("100"))
    assert await initial == tick("100")

    await feed.queue.put(tick("101"))
    await asyncio.sleep(0)
    await feed.queue.put(tick("102"))
    await asyncio.sleep(0)

    assert await _next(stream) == tick("102")
    await stream.aclose()
    await hub.stop()
