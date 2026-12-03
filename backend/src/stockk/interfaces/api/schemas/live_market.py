from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class BrokerStatusResponse(BaseModel):
    mode: Literal["live", "fallback", "off"]
    state: Literal["connecting", "connected", "failed"]
    last_tick_at: datetime | None


class InstrumentSearchItem(BaseModel):
    exchange: str
    symbol: str
    name: str
