from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from stockk.application.ports.market_data import MarketDataProvider
from stockk.domain.evidence.evidence import Evidence
from stockk.domain.evidence.factories import from_quote
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.quote import Quote


@dataclass(frozen=True, slots=True)
class QuoteResult:
    quote: Quote
    evidence: Evidence
    from_cache: bool
    retrieved_at: datetime


class GetQuote:
    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider

    async def __call__(self, instrument: Instrument) -> QuoteResult:
        sourced = await self._provider.get_quote(instrument)
        evidence = from_quote(sourced.value, sourced.source, sourced.retrieved_at)
        return QuoteResult(
            quote=sourced.value,
            evidence=evidence,
            from_cache=sourced.from_cache,
            retrieved_at=sourced.retrieved_at,
        )
