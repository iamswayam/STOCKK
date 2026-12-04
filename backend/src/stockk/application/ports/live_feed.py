from collections.abc import AsyncIterator
from datetime import datetime
from typing import Literal, Protocol

from stockk.domain.market.instrument import Instrument
from stockk.domain.market.live_tick import LiveTick


class LiveFeed(Protocol):
    @property
    def status(self) -> Literal["connecting", "connected", "failed"]: ...

    @property
    def last_tick_at(self) -> datetime | None: ...

    @property
    def last_error_stage(
        self,
    ) -> Literal["login_totp", "login_validate", "scrip_master", "websocket_connect"] | None: ...

    @property
    def last_error_reason(self) -> str | None: ...

    async def start(self) -> None: ...

    async def stop(self) -> None: ...

    async def subscribe(self, instrument: Instrument) -> None: ...

    async def unsubscribe(self, instrument: Instrument) -> None: ...

    def ticks(self) -> AsyncIterator[LiveTick]: ...
