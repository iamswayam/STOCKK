from datetime import date, datetime

from pydantic import BaseModel


class EvidenceResponse(BaseModel):
    id: str
    kind: str
    summary: str
    source_provider: str
    as_of: datetime
    retrieved_at: datetime


class QuoteResponse(BaseModel):
    symbol: str
    exchange: str
    price: str
    previous_close: str
    change: str
    change_percent: str
    volume: int
    as_of: datetime
    from_cache: bool
    evidence: EvidenceResponse


class PriceBarResponse(BaseModel):
    trading_date: date
    open: str
    high: str
    low: str
    close: str
    volume: int


class PriceHistoryResponse(BaseModel):
    symbol: str
    exchange: str
    start: date
    end: date
    bars: tuple[PriceBarResponse, ...]
    source_provider: str
    retrieved_at: datetime
    from_cache: bool
