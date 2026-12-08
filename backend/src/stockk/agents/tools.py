from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.application.use_cases.get_fundamentals import GetFundamentals
from stockk.application.use_cases.get_news import GetNews
from stockk.application.use_cases.get_quote import GetQuote
from stockk.application.use_cases.get_technicals import GetTechnicals
from stockk.domain.evidence.evidence import Evidence, EvidenceKind, EvidenceValue
from stockk.domain.evidence.factories import from_indicator, from_news_item
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_MAX_TOOL_OUTPUT_TOKENS = 600


@dataclass(frozen=True, slots=True)
class ToolResult:
    content: str
    evidence: tuple[Evidence, ...]


@dataclass(slots=True)
class EvidenceBook:
    _by_id: dict[str, Evidence] = field(default_factory=dict)

    def add(self, evidence: tuple[Evidence, ...]) -> None:
        for item in evidence:
            self._by_id.setdefault(item.id, item)

    def values(self) -> tuple[Evidence, ...]:
        return tuple(self._by_id.values())

    def contains(self, evidence_id: str) -> bool:
        return evidence_id in self._by_id


class ResearchTools:
    def __init__(
        self,
        instrument: Instrument,
        market_data: MarketDataProvider,
        fundamentals: FundamentalsProvider,
        news: NewsProvider,
    ) -> None:
        self._instrument = instrument
        self._market_data = market_data
        self._fundamentals = fundamentals
        self._news = news
        self._tools: dict[str, Callable[[], Awaitable[ToolResult]]] = {
            "quote": self._quote,
            "price_summary": self._price_summary,
            "technicals": self._technicals,
            "fundamentals": self._get_fundamentals,
            "news": self._get_news,
        }

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(self._tools)

    async def run(self, name: str) -> ToolResult:
        result = await self._tools[name]()
        if len(result.content) // 4 > _MAX_TOOL_OUTPUT_TOKENS:
            raise ValueError(f"{name} produced tool output beyond the token budget")
        return result

    async def _quote(self) -> ToolResult:
        result = await GetQuote(self._market_data)(self._instrument)
        return _result({}, (result.evidence,))

    async def _price_summary(self) -> ToolResult:
        end = datetime.now(UTC).date()
        start = end - timedelta(days=365)
        sourced = await self._market_data.get_price_history(self._instrument, start, end)
        bars = sourced.value
        if not bars:
            return _result({"data": "unavailable", "bars": 0}, ())

        latest = bars[-1]
        as_of = datetime.combine(latest.trading_date, time.min, tzinfo=UTC)
        retrieved_at = sourced.retrieved_at
        evidence: list[Evidence] = []
        for window in (30, 90):
            selected = bars[-window:]
            first_close = selected[0].close
            last_close = selected[-1].close
            period_return = (
                (last_close - first_close) / first_close * Decimal(100)
                if first_close
                else Decimal(0)
            )
            metrics: dict[str, EvidenceValue] = {
                "period_return_percent": period_return,
                "high": max(bar.high for bar in selected),
                "low": min(bar.low for bar in selected),
                "average_volume": Decimal(sum(bar.volume for bar in selected)) / len(selected),
            }
            for name, value in metrics.items():
                evidence.append(
                    from_indicator(
                        f"{window}d_{name}",
                        value,
                        self._instrument,
                        sourced.source,
                        as_of,
                        retrieved_at,
                        f"Daily OHLC bars over the last {len(selected)} trading days.",
                    )
                )
        return _result(
            {"as_of": latest.trading_date, "bars": len(bars)},
            tuple(evidence),
        )

    async def _technicals(self) -> ToolResult:
        result = await GetTechnicals(self._market_data)(self._instrument)
        source = SourceRef(result.source_provider)
        as_of = (
            datetime.combine(result.as_of, time.min, tzinfo=UTC)
            if result.as_of is not None
            else None
        )
        retrieved_at = datetime.now(UTC)
        evidence: list[Evidence] = []
        close = result.trend.price.value
        if as_of is not None and close is not None:
            evidence.append(
                _indicator_fact(
                    "price",
                    close,
                    self._instrument,
                    source,
                    as_of,
                    retrieved_at,
                    f"Latest close for {self._instrument.symbol} is {_rupees(close)}.",
                )
            )
            for name, period, metric in (
                ("sma20", 20, result.trend.sma20),
                ("sma50", 50, result.trend.sma50),
                ("sma200", 200, result.trend.sma200),
            ):
                value = metric.value
                if value is not None:
                    summary = _moving_average_fact(close, value, period)
                    evidence.append(
                        _indicator_fact(
                            name,
                            value,
                            self._instrument,
                            source,
                            as_of,
                            retrieved_at,
                            summary,
                        )
                    )

            metric = result.momentum.rsi14
            value = metric.value
            if value is not None:
                evidence.append(
                    _indicator_fact(
                        "rsi14",
                        value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        f"RSI14 is {_number(value)} ({metric.signal}).",
                    )
                )
            metric = result.momentum.macd_histogram
            value = metric.value
            if value is not None:
                evidence.append(
                    _indicator_fact(
                        "macd_histogram",
                        value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        f"MACD histogram is {_number(value)} ({metric.signal}).",
                    )
                )
            metric = result.volatility.percent_b
            value = metric.value
            if value is not None:
                evidence.append(
                    _indicator_fact(
                        "percent_b",
                        value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        f"Bollinger %B is {_number(value)} ({metric.signal}).",
                    )
                )
            metric = result.volatility.atr14
            value = metric.value
            if value is not None and close != 0:
                atr_percent = value / close * Decimal(100)
                evidence.append(
                    _indicator_fact(
                        "atr14",
                        value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        f"ATR14 is {_rupees(value)} ({_number(atr_percent, 2)}% of close).",
                    )
                )
            high = result.range.high.value
            low = result.range.low.value
            if high is not None and low is not None and high != 0 and low != 0:
                below_high = (high - close) / high * Decimal(100)
                above_low = (close - low) / low * Decimal(100)
                range_value = f"high={high};low={low}"
                evidence.append(
                    _indicator_fact(
                        "range_52w",
                        range_value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        f"Close is {_number(below_high, 1)}% below the 52-week high "
                        f"{_rupees(high)} and {_number(above_low, 1)}% above the "
                        f"52-week low {_rupees(low)}.",
                    )
                )
        return _result(
            {"as_of": result.as_of, "bars_used": result.bars_used},
            tuple(evidence),
        )

    async def _get_fundamentals(self) -> ToolResult:
        result = await GetFundamentals(self._fundamentals)(self._instrument)
        snapshot = result.snapshot
        groups = (
            ("Valuation", (("P/E", "pe_ratio", "multiple"), ("P/B", "pb_ratio", "multiple"))),
            ("Profitability", (("EPS", "eps", "rupees"), ("ROE", "roe", "percent"))),
            ("Balance sheet", (("Debt/equity", "debt_to_equity", "multiple"),)),
            (
                "Financials",
                (("Revenue", "revenue", "rupees"), ("Net income", "net_income", "rupees")),
            ),
            ("Company size", (("Market cap", "market_cap", "rupees"),)),
            ("Shareholder returns", (("Dividend yield", "dividend_yield", "percent"),)),
        )
        evidence = []
        for group_name, metrics in groups:
            available = [
                (label, field, style, getattr(snapshot, field))
                for label, field, style in metrics
                if getattr(snapshot, field) is not None
            ]
            if not available:
                continue
            parts = [
                f"{label} {_format_fundamental(value, style)}"
                for label, _field, style, value in available
            ]
            evidence.append(
                Evidence(
                    kind=EvidenceKind.FUNDAMENTALS,
                    subject=snapshot.instrument,
                    source=result.evidence.source,
                    as_of=snapshot.as_of,
                    retrieved_at=result.retrieved_at,
                    summary=f"{group_name}: {', '.join(parts)}.",
                    data=tuple((field, value) for _label, field, _style, value in available),
                )
            )
        return _result(
            {
                "as_of": snapshot.as_of,
                "period_end": snapshot.period_end,
                "missing_metrics": snapshot.missing_fields,
            },
            tuple(evidence),
        )

    async def _get_news(self) -> ToolResult:
        result = await GetNews(self._news)(self._instrument, 5)
        items: list[dict[str, object]] = []
        evidence: list[Evidence] = []
        for item in result.items[:5]:
            safe_title = _safe_title(item.title)
            safe_item = NewsItem(
                title=safe_title,
                url=item.url,
                publisher=item.publisher,
                published_at=item.published_at,
                instrument=item.instrument,
            )
            news_evidence = from_news_item(
                safe_item, SourceRef(self._news.name), result.retrieved_at
            )
            items.append(
                {
                    "id": news_evidence.id,
                    "publisher": _CONTROL_CHARS.sub(" ", item.publisher)[:80],
                    "published_at": item.published_at,
                }
            )
            evidence.append(news_evidence)
        return _result({"headlines": items}, tuple(evidence))


def _result(data: object, evidence: tuple[Evidence, ...]) -> ToolResult:
    content = json.dumps(
        {
            "data": data,
            "evidence": [
                {"id": item.id, "summary": item.summary, "kind": item.kind.value}
                for item in evidence
            ],
        },
        default=_json_value,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    if len(content) // 4 > _MAX_TOOL_OUTPUT_TOKENS:
        raise ValueError("tool output exceeded the 600-token budget")
    return ToolResult(content, evidence)


def _json_value(value: object) -> str:
    if isinstance(value, (Decimal, date, datetime)):
        return str(value)
    raise TypeError(f"unsupported tool output value: {type(value).__name__}")


def _safe_title(title: str) -> str:
    sanitized = _CONTROL_CHARS.sub(" ", title)
    return sanitized[:160]


def _indicator_fact(
    name: str,
    value: EvidenceValue,
    instrument: Instrument,
    source: SourceRef,
    as_of: datetime,
    retrieved_at: datetime,
    summary: str,
) -> Evidence:
    return from_indicator(
        name,
        value,
        instrument,
        source,
        as_of,
        retrieved_at,
        "Daily OHLC bars from the market-data provider.",
        summary,
    )


def _moving_average_fact(close: Decimal, average: Decimal, period: int) -> str:
    direction = "above" if close >= average else "below"
    difference = (close - average) / average * Decimal(100) if average else Decimal(0)
    return (
        f"Close {_rupees(close)} is {direction} SMA{period} {_rupees(average)} "
        f"({_number(difference, 1, signed=True)}%)."
    )


def _number(value: Decimal, places: int = 2, *, signed: bool = False) -> str:
    unit = Decimal(1).scaleb(-places)
    rounded = value.quantize(unit, rounding=ROUND_HALF_UP)
    prefix = "+" if signed and rounded > 0 else ""
    return f"{prefix}{rounded:,.{places}f}"


def _rupees(value: Decimal) -> str:
    return f"₹{_number(value)}"


def _format_fundamental(value: Decimal, style: str) -> str:
    if style == "rupees":
        return _rupees(value)
    if style == "percent":
        return f"{_number(value * Decimal(100))}%"
    return _number(value)
