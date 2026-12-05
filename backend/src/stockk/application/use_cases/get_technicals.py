from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from stockk.application.ports.market_data import MarketDataProvider
from stockk.domain.analysis.indicators import (
    atr,
    bollinger,
    bollinger_signal,
    macd,
    macd_signal,
    moving_average_signal,
    range_stats,
    rsi,
    rsi_signal,
    sma,
)
from stockk.domain.evidence.evidence import EvidenceValue
from stockk.domain.evidence.factories import from_indicator
from stockk.domain.market.instrument import Instrument


@dataclass(frozen=True, slots=True)
class TechnicalValue:
    value: Decimal | None
    signal: str
    evidence_id: str | None


@dataclass(frozen=True, slots=True)
class TrendIndicators:
    sma20: TechnicalValue
    sma50: TechnicalValue
    sma200: TechnicalValue
    price: TechnicalValue


@dataclass(frozen=True, slots=True)
class MomentumIndicators:
    rsi14: TechnicalValue
    macd_line: TechnicalValue
    macd_signal: TechnicalValue
    macd_histogram: TechnicalValue


@dataclass(frozen=True, slots=True)
class VolatilityIndicators:
    bollinger_middle: TechnicalValue
    bollinger_upper: TechnicalValue
    bollinger_lower: TechnicalValue
    percent_b: TechnicalValue
    atr14: TechnicalValue


@dataclass(frozen=True, slots=True)
class RangeIndicators:
    high: TechnicalValue
    low: TechnicalValue
    pct_from_high: TechnicalValue
    pct_from_low: TechnicalValue


@dataclass(frozen=True, slots=True)
class TechnicalsResult:
    trend: TrendIndicators
    momentum: MomentumIndicators
    volatility: VolatilityIndicators
    range: RangeIndicators
    bars_used: int
    as_of: date | None
    from_cache: bool
    source_provider: str


class GetTechnicals:
    def __init__(self, provider: MarketDataProvider) -> None:
        self._provider = provider

    async def __call__(self, instrument: Instrument) -> TechnicalsResult:
        end = datetime.now(UTC).date()
        start = end - timedelta(days=450)
        sourced = await self._provider.get_price_history(instrument, start, end)
        bars = sourced.value
        closes = tuple(bar.close for bar in bars)
        highs = tuple(bar.high for bar in bars)
        lows = tuple(bar.low for bar in bars)
        latest_date = bars[-1].trading_date if bars else None
        as_of = datetime.combine(latest_date, time.min, tzinfo=UTC) if latest_date else None

        def metric(name: str, value: Decimal | None, signal: str) -> TechnicalValue:
            if as_of is None:
                return TechnicalValue(value, signal, None)
            evidence_value: EvidenceValue = value
            evidence = from_indicator(
                name,
                evidence_value,
                instrument,
                sourced.source,
                as_of,
                sourced.retrieved_at,
                "Daily OHLC bars from the market-data provider.",
            )
            return TechnicalValue(value, signal, evidence.id)

        last_close = closes[-1] if closes else None
        average20 = sma(closes, 20)
        average50 = sma(closes, 50)
        average200 = sma(closes, 200)
        momentum = macd(closes)
        rsi14 = rsi(closes)
        bands = bollinger(closes)
        average_true_range = atr(highs, lows, closes)
        recent_range = range_stats(highs, lows, closes)

        return TechnicalsResult(
            trend=TrendIndicators(
                sma20=metric("sma20", average20, moving_average_signal(last_close, average20)),
                sma50=metric("sma50", average50, moving_average_signal(last_close, average50)),
                sma200=metric("sma200", average200, moving_average_signal(last_close, average200)),
                price=metric(
                    "price",
                    last_close,
                    moving_average_signal(last_close, average50),
                ),
            ),
            momentum=MomentumIndicators(
                rsi14=metric("rsi14", rsi14, rsi_signal(rsi14)),
                macd_line=metric("macd_line", momentum.line, macd_signal(momentum.histogram)),
                macd_signal=metric("macd_signal", momentum.signal, macd_signal(momentum.histogram)),
                macd_histogram=metric(
                    "macd_histogram", momentum.histogram, macd_signal(momentum.histogram)
                ),
            ),
            volatility=VolatilityIndicators(
                bollinger_middle=metric(
                    "bollinger_middle",
                    bands.middle,
                    bollinger_signal(bands.percent_b),
                ),
                bollinger_upper=metric(
                    "bollinger_upper",
                    bands.upper,
                    bollinger_signal(bands.percent_b),
                ),
                bollinger_lower=metric(
                    "bollinger_lower",
                    bands.lower,
                    bollinger_signal(bands.percent_b),
                ),
                percent_b=metric(
                    "percent_b",
                    bands.percent_b,
                    bollinger_signal(bands.percent_b),
                ),
                atr14=metric(
                    "atr14",
                    average_true_range,
                    "neutral" if average_true_range is not None else "not enough data",
                ),
            ),
            range=RangeIndicators(
                high=metric(
                    "range_high",
                    recent_range.high,
                    "neutral" if recent_range.high is not None else "not enough data",
                ),
                low=metric(
                    "range_low",
                    recent_range.low,
                    "neutral" if recent_range.low is not None else "not enough data",
                ),
                pct_from_high=metric(
                    "pct_from_high",
                    recent_range.pct_from_high,
                    "neutral" if recent_range.pct_from_high is not None else "not enough data",
                ),
                pct_from_low=metric(
                    "pct_from_low",
                    recent_range.pct_from_low,
                    "neutral" if recent_range.pct_from_low is not None else "not enough data",
                ),
            ),
            bars_used=len(bars),
            as_of=latest_date,
            from_cache=sourced.from_cache,
            source_provider=sourced.source.provider,
        )
