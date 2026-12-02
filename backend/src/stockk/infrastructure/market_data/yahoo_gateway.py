from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from typing import Protocol

import yfinance as yf

type PlainRow = dict[str, object]


class _IndexValue(Protocol):
    def date(self) -> date: ...


class _Row(Protocol):
    def __getitem__(self, column: str) -> object: ...


class _Frame(Protocol):
    @property
    def empty(self) -> bool: ...

    def dropna(self, *, subset: list[str]) -> _Frame: ...

    def iterrows(self) -> Iterator[tuple[_IndexValue, _Row]]: ...


class YahooRateLimitError(Exception):
    """Raised when Yahoo Finance explicitly rejects a request for rate limiting."""


class YahooNoDataError(Exception):
    """Raised when Yahoo Finance reports that a symbol has no market data."""


class YahooGateway(Protocol):
    def fetch_quote(self, symbol: str) -> PlainRow | None: ...

    def fetch_history(self, symbol: str, start: date, end_exclusive: date) -> list[PlainRow]: ...

    def fetch_fundamentals(self, symbol: str) -> PlainRow: ...


def _plain_rows(frame: _Frame) -> list[PlainRow]:
    required = ("Open", "High", "Low", "Close", "Volume")
    if frame.empty:
        return []
    clean_frame = frame.dropna(subset=list(required))
    rows: list[PlainRow] = []
    for timestamp, row in clean_frame.iterrows():
        rows.append(
            {
                "trading_date": timestamp.date().isoformat(),
                "open": float(str(row["Open"])),
                "high": float(str(row["High"])),
                "low": float(str(row["Low"])),
                "close": float(str(row["Close"])),
                "volume": int(float(str(row["Volume"]))),
            }
        )
    return rows


def _translate_yahoo_error(error: Exception) -> Exception:
    if isinstance(error, yf.exceptions.YFRateLimitError):
        return YahooRateLimitError()
    if isinstance(
        error,
        (
            yf.exceptions.YFPricesMissingError,
            yf.exceptions.YFTickerMissingError,
            yf.exceptions.YFTzMissingError,
        ),
    ):
        return YahooNoDataError()
    return error


class YahooFinanceGateway:
    def __init__(self) -> None:
        yf.config.debug.hide_exceptions = False

    def fetch_quote(self, symbol: str) -> PlainRow | None:
        try:
            ticker = yf.Ticker(symbol)
            fast_info = ticker.fast_info
            price = fast_info.last_price
            rows = _plain_rows(
                ticker.history(
                    period="5d",
                    interval="1d",
                    auto_adjust=False,
                    actions=False,
                    keepna=False,
                )
            )
        except Exception as exc:
            translated = _translate_yahoo_error(exc)
            if translated is not exc:
                raise translated from exc
            raise
        if price is None or len(rows) < 2:
            return None
        return {
            "price": float(price),
            "previous_close": rows[-2]["close"],
            "volume": rows[-1]["volume"],
        }

    def fetch_history(self, symbol: str, start: date, end_exclusive: date) -> list[PlainRow]:
        try:
            frame = yf.Ticker(symbol).history(
                start=start.isoformat(),
                end=end_exclusive.isoformat(),
                interval="1d",
                auto_adjust=False,
                actions=False,
                keepna=False,
            )
        except Exception as exc:
            translated = _translate_yahoo_error(exc)
            if translated is not exc:
                raise translated from exc
            raise
        return _plain_rows(frame)

    def fetch_fundamentals(self, symbol: str) -> PlainRow:
        try:
            info = yf.Ticker(symbol).info
        except Exception as exc:
            translated = _translate_yahoo_error(exc)
            if translated is not exc:
                raise translated from exc
            raise
        if not isinstance(info, dict):
            return {}
        return dict(info)
