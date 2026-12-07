from __future__ import annotations

import json
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from stockk.application.ports.fundamentals import FundamentalsProvider
from stockk.application.ports.market_data import MarketDataProvider
from stockk.application.ports.news import NewsProvider
from stockk.application.use_cases.get_fundamentals import GetFundamentals
from stockk.application.use_cases.get_news import GetNews
from stockk.application.use_cases.get_quote import GetQuote
from stockk.application.use_cases.get_technicals import GetTechnicals
from stockk.domain.evidence.evidence import Evidence, EvidenceValue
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
        quote = result.quote
        return _result(
            {
                "price": quote.price,
                "change": quote.change,
                "change_percent": quote.change_percent,
                "previous_close": quote.previous_close,
                "volume": quote.volume,
                "as_of": quote.as_of,
            },
            (result.evidence,),
        )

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
        periods: dict[str, object] = {}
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
            periods[f"{window}_trading_days"] = metrics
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
        return _result({"as_of": latest.trading_date, "periods": periods}, tuple(evidence))

    async def _technicals(self) -> ToolResult:
        result = await GetTechnicals(self._market_data)(self._instrument)
        source = SourceRef(result.source_provider)
        as_of = (
            datetime.combine(result.as_of, time.min, tzinfo=UTC)
            if result.as_of is not None
            else None
        )
        retrieved_at = datetime.now(UTC)
        fields = {
            "sma20": result.trend.sma20,
            "sma50": result.trend.sma50,
            "sma200": result.trend.sma200,
            "rsi14": result.momentum.rsi14,
            "macd_histogram": result.momentum.macd_histogram,
            "atr14": result.volatility.atr14,
        }
        evidence: list[Evidence] = []
        values: dict[str, object] = {}
        for name, metric in fields.items():
            values[name] = {"value": metric.value, "signal": metric.signal}
            if as_of is not None:
                evidence.append(
                    from_indicator(
                        name,
                        metric.value,
                        self._instrument,
                        source,
                        as_of,
                        retrieved_at,
                        "Daily OHLC bars from the market-data provider.",
                    )
                )
        return _result(
            {"as_of": result.as_of, "bars_used": result.bars_used, "indicators": values},
            tuple(evidence),
        )

    async def _get_fundamentals(self) -> ToolResult:
        result = await GetFundamentals(self._fundamentals)(self._instrument)
        snapshot = result.snapshot
        metric_names = (
            "market_cap",
            "pe_ratio",
            "pb_ratio",
            "eps",
            "dividend_yield",
            "roe",
            "debt_to_equity",
            "revenue",
            "net_income",
        )
        values = {name: getattr(snapshot, name) for name in metric_names}
        return _result(
            {
                "as_of": snapshot.as_of,
                "period_end": snapshot.period_end,
                "metrics": values,
                "missing_metrics": snapshot.missing_fields,
            },
            (result.evidence,),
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
            items.append(
                {
                    "title": safe_title,
                    "publisher": _CONTROL_CHARS.sub(" ", item.publisher)[:80],
                    "published_at": item.published_at,
                }
            )
            evidence.append(
                from_news_item(safe_item, SourceRef(self._news.name), result.retrieved_at)
            )
        return _result({"headlines": items}, tuple(evidence))


def _result(data: object, evidence: tuple[Evidence, ...]) -> ToolResult:
    content = json.dumps(
        {
            "data": data,
            "evidence": [{"id": item.id, "kind": item.kind.value} for item in evidence],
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
