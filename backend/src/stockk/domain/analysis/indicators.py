from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from decimal import ROUND_HALF_EVEN, Decimal

_TWO_PLACES = Decimal("0.01")
_HUNDRED = Decimal("100")


@dataclass(frozen=True, slots=True)
class Macd:
    line: Decimal | None
    signal: Decimal | None
    histogram: Decimal | None


@dataclass(frozen=True, slots=True)
class Bollinger:
    middle: Decimal | None
    upper: Decimal | None
    lower: Decimal | None
    percent_b: Decimal | None


@dataclass(frozen=True, slots=True)
class RangeStats:
    high: Decimal | None
    low: Decimal | None
    pct_from_high: Decimal | None
    pct_from_low: Decimal | None


def _rounded(value: Decimal) -> Decimal:
    return value.quantize(_TWO_PLACES, rounding=ROUND_HALF_EVEN)


def _period(period: int) -> None:
    if isinstance(period, bool) or not isinstance(period, int) or period <= 0:
        raise ValueError("period must be a positive integer.")


def sma(closes: Sequence[Decimal], period: int) -> Decimal | None:
    _period(period)
    if len(closes) < period:
        return None
    values = closes[-period:]
    return _rounded(sum(values, Decimal(0)) / Decimal(period))


def _ema_series(values: Sequence[Decimal], period: int) -> tuple[Decimal | None, ...]:
    _period(period)
    result: list[Decimal | None] = [None] * len(values)
    if len(values) < period:
        return tuple(result)
    average = sum(values[:period], Decimal(0)) / Decimal(period)
    result[period - 1] = average
    multiplier = Decimal(2) / Decimal(period + 1)
    for index in range(period, len(values)):
        average = (values[index] - average) * multiplier + average
        result[index] = average
    return tuple(result)


def ema(closes: Sequence[Decimal], period: int) -> Decimal | None:
    values = _ema_series(closes, period)
    result = values[-1] if values else None
    return _rounded(result) if result is not None else None


def macd(
    closes: Sequence[Decimal],
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9,
) -> Macd:
    _period(fast_period)
    _period(slow_period)
    _period(signal_period)
    if fast_period >= slow_period:
        raise ValueError("fast_period must be less than slow_period.")
    fast = _ema_series(closes, fast_period)
    slow = _ema_series(closes, slow_period)
    line_values = tuple(
        fast_value - slow_value if fast_value is not None and slow_value is not None else None
        for fast_value, slow_value in zip(fast, slow, strict=True)
    )
    defined_lines = tuple(value for value in line_values if value is not None)
    signal_values = _ema_series(defined_lines, signal_period)
    line = line_values[-1] if line_values else None
    signal = signal_values[-1] if signal_values else None
    return Macd(
        _rounded(line) if line is not None else None,
        _rounded(signal) if signal is not None else None,
        _rounded(line - signal) if line is not None and signal is not None else None,
    )


def rsi(closes: Sequence[Decimal], period: int = 14) -> Decimal | None:
    _period(period)
    if len(closes) <= period:
        return None
    changes = tuple(closes[index] - closes[index - 1] for index in range(1, len(closes)))
    gains = tuple(max(change, Decimal(0)) for change in changes)
    losses = tuple(max(-change, Decimal(0)) for change in changes)
    average_gain = sum(gains[:period], Decimal(0)) / Decimal(period)
    average_loss = sum(losses[:period], Decimal(0)) / Decimal(period)
    for gain, loss in zip(gains[period:], losses[period:], strict=True):
        average_gain = (average_gain * Decimal(period - 1) + gain) / Decimal(period)
        average_loss = (average_loss * Decimal(period - 1) + loss) / Decimal(period)
    if average_gain == 0 and average_loss == 0:
        return Decimal("50.00")
    if average_loss == 0:
        return Decimal("100.00")
    relative_strength = average_gain / average_loss
    return _rounded(_HUNDRED - _HUNDRED / (Decimal(1) + relative_strength))


def bollinger(
    closes: Sequence[Decimal], period: int = 20, deviations: Decimal = Decimal(2)
) -> Bollinger:
    _period(period)
    if len(closes) < period:
        return Bollinger(None, None, None, None)
    values = closes[-period:]
    mean = sum(values, Decimal(0)) / Decimal(period)
    variance = sum(((value - mean) ** 2 for value in values), Decimal(0)) / Decimal(period)
    standard_deviation = variance.sqrt()
    upper = mean + deviations * standard_deviation
    lower = mean - deviations * standard_deviation
    width = upper - lower
    percent_b = (values[-1] - lower) / width if width else None
    return Bollinger(
        _rounded(mean),
        _rounded(upper),
        _rounded(lower),
        _rounded(percent_b) if percent_b is not None else None,
    )


def atr(
    highs: Sequence[Decimal], lows: Sequence[Decimal], closes: Sequence[Decimal], period: int = 14
) -> Decimal | None:
    _period(period)
    if len(highs) != len(lows) or len(highs) != len(closes):
        raise ValueError("highs, lows, and closes must have equal lengths.")
    if len(closes) < period:
        return None
    true_ranges = []
    for index, (high, low) in enumerate(zip(highs, lows, strict=True)):
        if index == 0:
            true_range = high - low
        else:
            previous_close = closes[index - 1]
            true_range = max(
                high - low,
                abs(high - previous_close),
                abs(low - previous_close),
            )
        true_ranges.append(true_range)
    average = sum(true_ranges[:period], Decimal(0)) / Decimal(period)
    for true_range in true_ranges[period:]:
        average = (average * Decimal(period - 1) + true_range) / Decimal(period)
    return _rounded(average)


def range_stats(
    highs: Sequence[Decimal],
    lows: Sequence[Decimal],
    closes: Sequence[Decimal],
    window: int = 252,
) -> RangeStats:
    _period(window)
    if len(highs) != len(lows) or len(highs) != len(closes):
        raise ValueError("highs, lows, and closes must have equal lengths.")
    if not closes:
        return RangeStats(None, None, None, None)
    recent_highs = highs[-window:]
    recent_lows = lows[-window:]
    high = max(recent_highs)
    low = min(recent_lows)
    close = closes[-1]
    return RangeStats(
        _rounded(high),
        _rounded(low),
        _rounded((close - high) / high * _HUNDRED) if high else None,
        _rounded((close - low) / low * _HUNDRED) if low else None,
    )


def rsi_signal(value: Decimal | None) -> str:
    if value is None:
        return "not enough data"
    if value > Decimal(70):
        return "overbought"
    if value < Decimal(30):
        return "oversold"
    return "neutral"


def macd_signal(histogram: Decimal | None) -> str:
    if histogram is None:
        return "not enough data"
    if histogram > 0:
        return "bullish momentum"
    if histogram < 0:
        return "bearish momentum"
    return "neutral"


def moving_average_signal(price: Decimal | None, average: Decimal | None) -> str:
    if price is None or average is None:
        return "not enough data"
    return "above" if price >= average else "below"


def bollinger_signal(percent_b: Decimal | None) -> str:
    if percent_b is None:
        return "not enough data"
    if percent_b > 1:
        return "above upper band"
    if percent_b < 0:
        return "below lower band"
    return "inside bands"
