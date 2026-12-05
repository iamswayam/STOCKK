from decimal import Decimal

from stockk.domain.analysis.indicators import (
    atr,
    bollinger,
    bollinger_signal,
    ema,
    macd,
    macd_signal,
    moving_average_signal,
    range_stats,
    rsi,
    rsi_signal,
    sma,
)


def _values(start: int, count: int) -> tuple[Decimal, ...]:
    return tuple(Decimal(value) for value in range(start, start + count))


def test_sma_of_twenty_closes_is_ten_point_five() -> None:
    assert sma(_values(1, 20), 20) == Decimal("10.50")


def test_constant_series_has_zero_macd_atr_and_bollinger_width() -> None:
    closes = (Decimal("42"),) * 40
    highs = closes
    lows = closes

    result = macd(closes)
    bands = bollinger(closes)
    assert result.line == result.signal == result.histogram == Decimal("0.00")
    assert atr(highs, lows, closes) == Decimal("0.00")
    assert bands.middle == bands.upper == bands.lower == Decimal("42.00")


def test_rsi_reaches_extremes_for_monotonic_series() -> None:
    assert rsi(_values(1, 15)) == Decimal("100.00")
    assert rsi(tuple(reversed(_values(1, 15)))) == Decimal("0.00")


def test_ema_converges_to_a_constant_series() -> None:
    assert ema((Decimal("12.34"),) * 20, 5) == Decimal("12.34")


def test_insufficient_bars_return_none_without_fabricated_values() -> None:
    closes = _values(1, 10)
    assert sma(closes, 20) is None
    assert ema(closes, 20) is None
    assert macd(closes).line is None
    assert rsi(closes) is None
    assert bollinger(closes).middle is None
    assert atr(closes, closes, closes) is None
    empty_range = range_stats((), (), ())
    assert empty_range.high is empty_range.low is None


def test_rsi_signal_boundaries() -> None:
    assert rsi_signal(None) == "not enough data"
    assert rsi_signal(Decimal("70")) == "neutral"
    assert rsi_signal(Decimal("70.01")) == "overbought"
    assert rsi_signal(Decimal("30")) == "neutral"
    assert rsi_signal(Decimal("29.99")) == "oversold"


def test_macd_signal_boundaries() -> None:
    assert macd_signal(None) == "not enough data"
    assert macd_signal(Decimal("0")) == "neutral"
    assert macd_signal(Decimal("0.01")) == "bullish momentum"
    assert macd_signal(Decimal("-0.01")) == "bearish momentum"


def test_price_to_average_signal_and_missing_data() -> None:
    assert moving_average_signal(None, Decimal("10")) == "not enough data"
    assert moving_average_signal(Decimal("10"), Decimal("11")) == "below"
    assert moving_average_signal(Decimal("11"), Decimal("10")) == "above"


def test_bollinger_signal_boundaries() -> None:
    assert bollinger_signal(None) == "not enough data"
    assert bollinger_signal(Decimal("-0.01")) == "below lower band"
    assert bollinger_signal(Decimal("0")) == "inside bands"
    assert bollinger_signal(Decimal("1")) == "inside bands"
    assert bollinger_signal(Decimal("1.01")) == "above upper band"
