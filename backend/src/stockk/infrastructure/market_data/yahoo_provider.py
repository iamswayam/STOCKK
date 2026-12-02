from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from stockk.application.errors import (
    ExternalServiceUnavailableError,
    NotFoundError,
    ProviderRateLimitedError,
)
from stockk.application.ports.market_data import MarketDataProvider, Sourced
from stockk.domain.errors import InvalidValueError
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.market.price_bar import PriceBar
from stockk.domain.market.quote import Quote
from stockk.infrastructure.market_data.symbols import to_yahoo_symbol
from stockk.infrastructure.market_data.yahoo_gateway import (
    YahooFinanceGateway,
    YahooGateway,
    YahooNoDataError,
    YahooRateLimitError,
)


def _utc_now() -> datetime:
    return datetime.now(UTC)


def _as_decimal(value: object) -> Decimal:
    if isinstance(value, bool):
        raise ValueError("provider returned a boolean for a numeric market value")
    try:
        converted = Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError("provider returned a non-numeric market value") from exc
    if not converted.is_finite():
        raise ValueError("provider returned a non-finite market value")
    return converted


def _as_volume(value: object) -> int:
    volume = _as_decimal(value)
    if volume != volume.to_integral_value() or volume < 0:
        raise ValueError("provider returned an invalid volume")
    return int(volume)


class YahooMarketDataProvider(MarketDataProvider):
    name = "yfinance"

    def __init__(
        self,
        gateway: YahooGateway | None = None,
        clock: Callable[[], datetime] = _utc_now,
    ) -> None:
        self._gateway = gateway if gateway is not None else YahooFinanceGateway()
        self._clock = clock

    async def get_quote(self, instrument: Instrument) -> Sourced[Quote]:
        symbol = to_yahoo_symbol(instrument)
        try:
            data = await asyncio.to_thread(self._gateway.fetch_quote, symbol)
        except YahooRateLimitError as exc:
            raise ProviderRateLimitedError() from exc
        except YahooNoDataError as exc:
            raise NotFoundError() from exc
        except Exception as exc:
            raise ExternalServiceUnavailableError() from exc
        if data is None:
            raise NotFoundError()
        try:
            now = self._clock()
            quote = Quote(
                instrument=instrument,
                price=_as_decimal(data["price"]),
                previous_close=_as_decimal(data["previous_close"]),
                volume=_as_volume(data["volume"]),
                as_of=now,
            )
        except (InvalidValueError, KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ExternalServiceUnavailableError() from exc
        return Sourced(
            value=quote,
            source=SourceRef(
                provider=self.name,
                url=f"https://finance.yahoo.com/quote/{symbol}",
            ),
            retrieved_at=now,
            from_cache=False,
        )

    async def get_price_history(
        self, instrument: Instrument, start: date, end: date
    ) -> Sourced[tuple[PriceBar, ...]]:
        symbol = to_yahoo_symbol(instrument)
        try:
            end_exclusive = end + timedelta(days=1)
            rows = await asyncio.to_thread(
                self._gateway.fetch_history, symbol, start, end_exclusive
            )
        except OverflowError as exc:
            raise ExternalServiceUnavailableError() from exc
        except YahooRateLimitError as exc:
            raise ProviderRateLimitedError() from exc
        except YahooNoDataError as exc:
            raise NotFoundError() from exc
        except Exception as exc:
            raise ExternalServiceUnavailableError() from exc
        if not rows:
            raise NotFoundError()
        try:
            bars = tuple(
                PriceBar(
                    instrument=instrument,
                    trading_date=date.fromisoformat(str(row["trading_date"])),
                    open=_as_decimal(row["open"]),
                    high=_as_decimal(row["high"]),
                    low=_as_decimal(row["low"]),
                    close=_as_decimal(row["close"]),
                    volume=_as_volume(row["volume"]),
                )
                for row in rows
            )
        except (InvalidValueError, KeyError, TypeError, ValueError, OverflowError) as exc:
            raise ExternalServiceUnavailableError() from exc
        return Sourced(
            value=bars,
            source=SourceRef(
                provider=self.name,
                url=f"https://finance.yahoo.com/quote/{symbol}/history",
            ),
            retrieved_at=self._clock(),
            from_cache=False,
        )
