from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class BrokerStatusResponse(BaseModel):
    mode: Literal["live", "fallback", "off"]
    state: Literal["connecting", "connected", "failed"]
    last_tick_at: datetime | None
    last_error_stage: (
        Literal["login_totp", "login_validate", "scrip_master", "websocket_connect"] | None
    )
    last_error_reason: str | None


class InstrumentSearchItem(BaseModel):
    exchange: str
    symbol: str
    name: str
