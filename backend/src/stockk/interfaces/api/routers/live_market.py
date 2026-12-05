from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncGenerator, AsyncIterator
from decimal import ROUND_HALF_EVEN, Decimal
from typing import Annotated, Any, Literal, cast

import structlog
from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import StreamingResponse

from stockk.application.errors import ApplicationError, ExternalServiceUnavailableError
from stockk.application.ports.instrument_directory import InstrumentDirectory
from stockk.application.ports.live_feed import LiveFeed
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.services.live_quotes import LiveQuoteHub
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.live_tick import LiveTick
from stockk.interfaces.api.schemas.live_market import (
    BrokerStatusResponse,
    InstrumentSearchItem,
)

router = APIRouter(prefix="/api/v1", tags=["live-market"])
_logger = structlog.get_logger(__name__)
_HEARTBEAT_SECONDS = 15
_MAX_SYMBOLS = 30


@router.get("/broker/status", response_model=BrokerStatusResponse)
async def broker_status(request: Request) -> BrokerStatusResponse:
    enabled = cast(bool, request.app.state.broker_enabled)
    feed = cast(LiveFeed | None, request.app.state.live_feed)
    state = feed.status if enabled and feed is not None else "failed"
    mode: Literal["live", "fallback", "off"]
    if not enabled:
        mode = "off"
    elif state == "connected":
        mode = "live"
    else:
        mode = "fallback"
    return BrokerStatusResponse(
        mode=mode,
        state=state,
        last_tick_at=feed.last_tick_at if feed is not None else None,
        last_error_stage=feed.last_error_stage if feed is not None else None,
        last_error_reason=feed.last_error_reason if feed is not None else None,
    )


@router.get("/search", response_model=tuple[InstrumentSearchItem, ...])
async def search_instruments(
    request: Request,
    q: Annotated[str, Query(min_length=1, max_length=100)],
    limit: Annotated[int, Query(ge=1, le=50)] = 10,
) -> tuple[InstrumentSearchItem, ...]:
    directory = cast(InstrumentDirectory, request.app.state.instrument_directory)
    results = directory.search(q, limit)
    return tuple(
        InstrumentSearchItem(
            exchange=instrument.exchange.value,
            symbol=instrument.symbol,
            name=instrument.name or instrument.symbol,
        )
        for instrument in results
    )


@router.get("/stream")
async def stream_quotes(
    request: Request,
    symbols: Annotated[str, Query(min_length=1)],
) -> StreamingResponse:
    instruments = _resolve_stream_symbols(
        cast(InstrumentDirectory, request.app.state.instrument_directory),
        symbols,
    )
    return StreamingResponse(
        _stream(request, instruments),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


def _resolve_stream_symbols(
    directory: InstrumentDirectory,
    symbols: str,
) -> tuple[Instrument, ...]:
    requested = [value.strip() for value in symbols.split(",")]
    if not requested or any(not value for value in requested):
        raise HTTPException(status_code=422, detail="Provide exchange-qualified symbols.")
    if len(requested) > _MAX_SYMBOLS:
        raise HTTPException(status_code=422, detail="A stream supports at most 30 symbols.")

    instruments: dict[str, Instrument] = {}
    for value in requested:
        try:
            exchange_value, symbol = value.split(":", maxsplit=1)
            exchange = Exchange(exchange_value.upper())
            requested_instrument = Instrument(symbol=symbol, exchange=exchange)
        except (ValueError, TypeError):
            raise HTTPException(
                status_code=422, detail="Symbols must use the EXCHANGE:SYMBOL format."
            ) from None
        matches = directory.search(requested_instrument.symbol, 50)
        instrument = next(
            (
                match
                for match in matches
                if match.exchange == requested_instrument.exchange
                and match.symbol == requested_instrument.symbol
            ),
            None,
        )
        if instrument is None:
            raise HTTPException(status_code=422, detail="A requested symbol was not found.")
        instruments[instrument.key] = instrument
    return tuple(instruments.values())


async def _stream(request: Request, instruments: tuple[Instrument, ...]) -> AsyncIterator[str]:
    feed = cast(LiveFeed | None, request.app.state.live_feed)
    hub = cast(LiveQuoteHub | None, request.app.state.live_quote_hub)
    provider = cast(MarketDataProvider, request.app.state.market_data_provider)
    fallback_queue: asyncio.Queue[LiveTick] = asyncio.Queue(maxsize=64)
    live_iterator: AsyncGenerator[LiveTick, None] | None = None
    active_task: asyncio.Task[LiveTick] | None = None
    fallback_task: asyncio.Task[None] | None = None
    fallback_queue_task: asyncio.Task[LiveTick] | None = None
    active_mode: str | None = None
    heartbeat_at = asyncio.get_running_loop().time() + _HEARTBEAT_SECONDS
    previous_status: tuple[str, str] | None = None

    yield "retry: 3000\n\n"
    try:
        while not await request.is_disconnected():
            state = feed.status if feed is not None else "failed"
            mode = "live" if feed is not None and state == "connected" else "fallback"
            status = (mode, state)
            if status != previous_status:
                yield format_sse("status", {"mode": mode, "state": state})
                previous_status = status

            if mode != active_mode:
                active_mode = mode
                heartbeat_at = asyncio.get_running_loop().time() + _HEARTBEAT_SECONDS
                if active_task is not None:
                    await _cancel_task(active_task)
                    active_task = None
                if live_iterator is not None:
                    await live_iterator.aclose()
                    live_iterator = None
                if fallback_task is not None:
                    await _cancel_task(fallback_task)
                    fallback_task = None
                if fallback_queue_task is not None:
                    await _cancel_task(fallback_queue_task)
                    fallback_queue_task = None
                while not fallback_queue.empty():
                    fallback_queue.get_nowait()

            if mode == "live":
                if hub is None:
                    raise ExternalServiceUnavailableError()
                if live_iterator is None:
                    live_iterator = hub.subscribe(instruments)
                if active_task is None:
                    active_task = asyncio.create_task(live_iterator.__anext__())
                wait_task: asyncio.Task[LiveTick] | asyncio.Task[None] = active_task
            else:
                if fallback_task is None:
                    fallback_task = asyncio.create_task(
                        _poll_fallback(provider, instruments, fallback_queue)
                    )
                if fallback_queue_task is None:
                    fallback_queue_task = asyncio.create_task(fallback_queue.get())
                wait_task = fallback_queue_task

            remaining = max(0.0, heartbeat_at - asyncio.get_running_loop().time())
            done, _ = await asyncio.wait({wait_task}, timeout=min(1.0, remaining))
            if wait_task in done:
                heartbeat_at = asyncio.get_running_loop().time() + _HEARTBEAT_SECONDS
                if mode == "live":
                    try:
                        tick = active_task.result() if active_task is not None else None
                    except StopAsyncIteration:
                        active_task = None
                        continue
                    active_task = None
                    if tick is not None:
                        yield format_tick_event(tick, source="kotak-neo", delayed=False)
                else:
                    tick = fallback_queue_task.result() if fallback_queue_task is not None else None
                    fallback_queue_task = None
                    if tick is not None:
                        yield format_tick_event(tick, source="yfinance", delayed=True)
            elif asyncio.get_running_loop().time() >= heartbeat_at:
                yield format_heartbeat()
                heartbeat_at = asyncio.get_running_loop().time() + _HEARTBEAT_SECONDS
    finally:
        for task in (active_task, fallback_task, fallback_queue_task):
            if task is not None:
                await _cancel_task(task)
        if live_iterator is not None:
            await live_iterator.aclose()


async def _poll_fallback(
    provider: MarketDataProvider,
    instruments: tuple[Instrument, ...],
    queue: asyncio.Queue[LiveTick],
) -> None:
    while True:
        for instrument in instruments:
            try:
                sourced = await provider.get_quote(instrument)
            except ApplicationError as exc:
                _logger.warning(
                    "Yahoo fallback quote unavailable",
                    symbol=instrument.symbol,
                    error_code=exc.code,
                )
                continue
            quote = sourced.value
            tick = LiveTick(
                instrument=instrument,
                price=quote.price,
                previous_close=quote.previous_close,
                open=quote.price,
                high=quote.price,
                low=quote.price,
                volume=quote.volume,
                as_of=quote.as_of,
            )
            if queue.full():
                queue.get_nowait()
            queue.put_nowait(tick)
        await asyncio.sleep(15)


async def _cancel_task(task: asyncio.Task[Any]) -> None:
    task.cancel()
    await asyncio.gather(task, return_exceptions=True)


def format_tick_event(tick: LiveTick, *, source: str, delayed: bool) -> str:
    return format_sse(
        "tick",
        {
            "symbol": tick.instrument.symbol,
            "exchange": tick.instrument.exchange.value,
            "price": str(tick.price),
            "previous_close": str(tick.previous_close),
            "open": str(tick.open),
            "high": str(tick.high),
            "low": str(tick.low),
            "change": _format_sse_decimal(tick.change),
            "change_percent": _format_sse_decimal(tick.change_percent),
            "volume": tick.volume,
            "as_of": tick.as_of.isoformat(),
            "source": source,
            "delayed": delayed,
        },
    )


def _format_sse_decimal(value: Decimal) -> str:
    return format(value.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN), ".2f")


def format_sse(event: str, data: object) -> str:
    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=True)
    return f"event: {event}\ndata: {payload}\n\n"


def format_heartbeat() -> str:
    return ": heartbeat\n\n"
