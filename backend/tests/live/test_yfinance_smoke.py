from datetime import UTC, datetime, timedelta

import pytest

from stockk.application.errors import ProviderRateLimitedError
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.infrastructure.market_data.yahoo_provider import YahooMarketDataProvider


@pytest.mark.live
@pytest.mark.anyio
async def test_yfinance_reliance_quote_smoke() -> None:
    provider = YahooMarketDataProvider()
    try:
        result = await provider.get_quote(Instrument("RELIANCE", Exchange.NSE))
    except ProviderRateLimitedError as exc:
        pytest.skip(str(exc))

    assert result.value.instrument.key == "NSE:RELIANCE"
    assert result.value.price > 0
    assert result.value.previous_close > 0
    assert result.retrieved_at.tzinfo == UTC
    assert result.value.as_of <= datetime.now(UTC) + timedelta(seconds=1)
