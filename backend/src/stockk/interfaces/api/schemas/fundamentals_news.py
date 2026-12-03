from datetime import date, datetime

from pydantic import BaseModel

from stockk.interfaces.api.schemas.market_data import EvidenceResponse


class FundamentalsResponse(BaseModel):
    symbol: str
    exchange: str
    as_of: datetime
    period_end: date | None
    market_cap: str | None
    pe_ratio: str | None
    pb_ratio: str | None
    eps: str | None
    dividend_yield: str | None
    roe: str | None
    debt_to_equity: str | None
    revenue: str | None
    net_income: str | None
    missing_fields: tuple[str, ...]
    from_cache: bool
    evidence: EvidenceResponse


class NewsItemResponse(BaseModel):
    title: str
    url: str
    publisher: str
    published_at: datetime
    evidence_id: str


class NewsResponse(BaseModel):
    items: tuple[NewsItemResponse, ...]
    configured: bool | None = None
    source_provider: str | None = None
    retrieved_at: datetime | None = None
    from_cache: bool | None = None
