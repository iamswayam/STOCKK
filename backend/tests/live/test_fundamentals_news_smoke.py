from __future__ import annotations

from datetime import UTC
from importlib.metadata import version

import pytest

from stockk.application.errors import ProviderRateLimitedError
from stockk.core.config import Settings
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.infrastructure.market_data.yahoo_gateway import YahooFinanceGateway
from stockk.infrastructure.market_data.yahoo_provider import YahooMarketDataProvider
from stockk.infrastructure.news.rss_provider import RSSNewsProvider


class _InspectingYahooGateway(YahooFinanceGateway):
    def __init__(self) -> None:
        super().__init__()
        self.observed_info: dict[str, object] = {}

    def fetch_fundamentals(self, symbol: str) -> dict[str, object]:
        data = super().fetch_fundamentals(symbol)
        self.observed_info = {
            key: data[key]
            for key in ("dividendYield", "returnOnEquity", "debtToEquity")
            if key in data
        }
        return data


@pytest.mark.live
@pytest.mark.anyio
async def test_yahoo_reliance_fundamentals_smoke() -> None:
    gateway = _InspectingYahooGateway()
    provider = YahooMarketDataProvider(gateway=gateway)
    try:
        result = await provider.get_fundamentals(Instrument("RELIANCE", Exchange.NSE))
    except ProviderRateLimitedError as exc:
        pytest.skip(str(exc))

    print(f"yfinance {version('yfinance')} RELIANCE.NS raw ratio fields: {gateway.observed_info}")
    print(
        "normalized fractions:",
        {
            "dividend_yield": result.value.dividend_yield,
            "roe": result.value.roe,
            "debt_to_equity": result.value.debt_to_equity,
        },
    )
    assert result.value.instrument.key == "NSE:RELIANCE"
    assert result.value.as_of.tzinfo == UTC
    assert result.value.period_end is None


@pytest.mark.live
@pytest.mark.anyio
async def test_configured_rss_feed_smoke() -> None:
    settings = Settings(_env_file=None)  # type: ignore[call-arg]
    if not settings.news_feed_urls:
        pytest.skip("No terms-approved RSS feeds are configured.")
    provider = RSSNewsProvider(
        settings.news_feed_urls,
        timeout_seconds=settings.news_http_timeout_seconds,
        max_items=settings.news_max_items,
        user_agent=settings.news_user_agent,
    )
    result = await provider.get_news(None, 1)

    assert len(result.value) <= 1
    assert result.source.provider == "public-rss"
    assert result.retrieved_at.tzinfo == UTC
