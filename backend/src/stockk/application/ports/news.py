from typing import Protocol

from stockk.application.ports.market_data import Sourced
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem


class NewsProvider(Protocol):
    name: str

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]: ...
