from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Mapping
from contextlib import suppress
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, Literal

import structlog

from stockk.core.config import Settings
from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.live_tick import LiveTick
from stockk.infrastructure.kotak.auth import (
    KotakStage,
    KotakStageError,
    create_client,
    login,
    make_stage_failure,
)
from stockk.infrastructure.kotak.scrip_master import KotakScripMaster

_logger = structlog.get_logger(__name__)
_QUEUE_SIZE = 512
_MAX_ATTEMPTS = 3
_KOTAK_TIMEZONE = timezone(timedelta(hours=5, minutes=30))


class KotakLiveFeed:
    def __init__(self, settings: Settings, directory: KotakScripMaster) -> None:
        self._settings = settings
        self._directory = directory
        self._state: Literal["connecting", "connected", "failed"] = "connecting"
        self._last_tick_at: datetime | None = None
        self._last_error_stage: KotakStage | None = None
        self._last_error_reason: str | None = None
        self._queue: asyncio.Queue[LiveTick] = asyncio.Queue(maxsize=_QUEUE_SIZE)
        self._desired: dict[str, Instrument] = {}
        self._websocket: Any | None = None
        self._lock = asyncio.Lock()
        self._task: asyncio.Task[None] | None = None

    @property
    def status(self) -> Literal["connecting", "connected", "failed"]:
        return self._state

    @property
    def last_tick_at(self) -> datetime | None:
        return self._last_tick_at

    @property
    def last_error_stage(self) -> KotakStage | None:
        return self._last_error_stage

    @property
    def last_error_reason(self) -> str | None:
        return self._last_error_reason

    async def start(self) -> None:
        if self._task is None:
            self._task = asyncio.create_task(self._run())

    async def stop(self) -> None:
        if self._task is None:
            return
        self._task.cancel()
        with suppress(asyncio.CancelledError):
            await self._task
        self._task = None
        self._websocket = None

    async def subscribe(self, instrument: Instrument) -> None:
        segment, token = self._directory.token_for(instrument)
        async with self._lock:
            self._desired[instrument.key] = instrument
            if self._websocket is not None:
                await self._websocket.subscribe_scrips([_ws_token(segment, token)])

    async def unsubscribe(self, instrument: Instrument) -> None:
        async with self._lock:
            self._desired.pop(instrument.key, None)
            if self._websocket is not None:
                try:
                    segment, token = self._directory.token_for(instrument)
                except ValueError:
                    return
                await self._websocket.unsubscribe_scrips([_ws_token(segment, token)])

    async def ticks(self) -> AsyncIterator[LiveTick]:
        while True:
            yield await self._queue.get()

    async def _run(self) -> None:
        cycle_id = object()
        for attempt in range(_MAX_ATTEMPTS):
            self._state = "connecting"
            stage: KotakStage = "login_totp"
            client: Any | None = None
            try:
                created_client = await asyncio.to_thread(create_client, self._settings)
                client = created_client
                stage = "scrip_master"
                try:
                    await asyncio.to_thread(self._directory.refresh_if_needed, created_client)
                except Exception as exc:
                    raise make_stage_failure(
                        "scrip_master", exc, self._settings, client=client
                    ) from None
                stage = "login_totp"
                try:
                    await asyncio.to_thread(
                        login, created_client, self._settings, cycle_id=cycle_id
                    )
                except KotakStageError:
                    raise
                except Exception as exc:
                    raise make_stage_failure(
                        "login_totp", exc, self._settings, client=client
                    ) from None
                stage = "websocket_connect"
                websocket = created_client.create_websocket()
                async with websocket:
                    async with self._lock:
                        tokens = [
                            _ws_token(*self._directory.token_for(instrument))
                            for instrument in self._desired.values()
                        ]
                        if tokens:
                            await websocket.subscribe_scrips(tokens)
                        self._websocket = websocket
                        self._state = "connected"
                    async for message in websocket:
                        if getattr(message, "type", None) != "scrip":
                            continue
                        try:
                            tick = map_kotak_message(message.model_dump(), self._directory)
                        except ValueError as exc:
                            _logger.warning(
                                "Kotak market-data message rejected",
                                error_type=type(exc).__name__,
                            )
                            continue
                        if tick is not None:
                            self._last_tick_at = tick.as_of
                            self._offer(tick)
                raise ConnectionError("Kotak market-data stream disconnected.")
            except asyncio.CancelledError:
                raise
            except KotakStageError as failure:
                self._record_failure(failure, attempt + 1)
                if (
                    not failure.retryable
                    or failure.credential_error
                    or attempt + 1 == _MAX_ATTEMPTS
                ):
                    self._state = "failed"
                    return
                await asyncio.sleep(2**attempt)
            except Exception as exc:
                self._websocket = None
                stage_failure = make_stage_failure(stage, exc, self._settings, client=client)
                self._record_failure(stage_failure, attempt + 1)
                if not stage_failure.retryable or attempt + 1 == _MAX_ATTEMPTS:
                    self._state = "failed"
                    return
                await asyncio.sleep(2**attempt)

    def _record_failure(self, failure: KotakStageError, attempt: int) -> None:
        self._last_error_stage = failure.stage
        self._last_error_reason = failure.reason
        self._websocket = None
        _logger.warning(
            "Kotak market-data connection attempt failed",
            stage=failure.stage,
            reason=failure.reason,
            attempt=attempt,
        )

    def _offer(self, tick: LiveTick) -> None:
        if self._queue.full():
            self._queue.get_nowait()
        self._queue.put_nowait(tick)


def map_kotak_message(
    message: Mapping[str, object], directory: KotakScripMaster
) -> LiveTick | None:
    if message.get("type") != "scrip":
        return None
    segment = message.get("exchange_segment")
    token = message.get("instrument_token")
    if not isinstance(segment, str) or not isinstance(token, str):
        raise ValueError("Kotak market-data message has no instrument identity.")
    instrument = directory.instrument_for_token(segment, token)
    if instrument is None:
        return None

    timestamp = _integer(message.get("last_update_time"), "last_update_time")
    if timestamp <= 0:
        timestamp = _integer(message.get("last_trade_time"), "last_trade_time")
    if timestamp <= 0:
        return None
    try:
        broker_wall_time = datetime.fromtimestamp(timestamp, UTC).replace(tzinfo=_KOTAK_TIMEZONE)
        as_of = broker_wall_time.astimezone(UTC)
        return LiveTick(
            instrument=instrument,
            price=_decimal(message.get("last_traded_price"), "last_traded_price"),
            previous_close=_decimal(message.get("close_price"), "close_price"),
            open=_decimal(message.get("open_price"), "open_price"),
            high=_decimal(message.get("high_price"), "high_price"),
            low=_decimal(message.get("low_price"), "low_price"),
            volume=_integer(message.get("volume_traded_today"), "volume_traded_today"),
            as_of=as_of,
        )
    except (InvalidValueError, OSError, OverflowError, ValueError) as exc:
        raise ValueError("Kotak market-data message contains invalid quote values.") from exc


def _decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, str, Decimal)):
        raise ValueError(f"{field} is not numeric.")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError(f"{field} is not numeric.") from exc
    if not result.is_finite():
        raise ValueError(f"{field} is not finite.")
    return result


def _integer(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field} is not an integer.")
    return value


def _ws_token(segment: str, token: str) -> Any:
    from neo_api_client.websocket.feed import WsToken

    return WsToken(segment, token)
