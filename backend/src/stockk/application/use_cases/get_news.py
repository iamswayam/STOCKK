from dataclasses import dataclass
from datetime import datetime

from stockk.application.ports.news import NewsProvider
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.evidence import Evidence
from stockk.domain.evidence.factories import from_news_item
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem


@dataclass(frozen=True, slots=True)
class NewsResult:
    items: tuple[NewsItem, ...]
    evidences: tuple[Evidence, ...]
    from_cache: bool
    retrieved_at: datetime


class GetNews:
    def __init__(self, provider: NewsProvider) -> None:
        self._provider = provider

    async def __call__(self, instrument: Instrument | None, limit: int = 10) -> NewsResult:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise InvalidValueError("limit must be between 1 and 50.")
        sourced = await self._provider.get_news(instrument, limit)
        evidences = tuple(
            from_news_item(item, sourced.source, sourced.retrieved_at) for item in sourced.value
        )
        return NewsResult(
            items=sourced.value,
            evidences=evidences,
            from_cache=sourced.from_cache,
            retrieved_at=sourced.retrieved_at,
        )
