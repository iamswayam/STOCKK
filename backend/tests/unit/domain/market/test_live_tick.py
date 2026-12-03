from datetime import UTC, datetime
from decimal import Decimal

import pytest

from stockk.domain.errors import InvalidValueError
from stockk.domain.market.instrument import Exchange, Instrument
from stockk.domain.market.live_tick import LiveTick


def test_live_tick_change_percent_uses_percentage_points() -> None:
    tick = LiveTick(
        Instrument("RELIANCE", Exchange.NSE),
        Decimal("100.16"),
        Decimal("100"),
        Decimal("99"),
        Decimal("101"),
        Decimal("98"),
        12,
        datetime(2026, 12, 3, 10, 0, tzinfo=UTC),
    )

    assert tick.change == Decimal("0.16")
    assert tick.change_percent == Decimal("0.16")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("price", Decimal("0")),
        ("previous_close", Decimal("-1")),
        ("open", 100),
        ("volume", -1),
        ("volume", True),
        ("as_of", datetime(2026, 12, 3, 10, 0)),
    ],
)
def test_live_tick_rejects_invalid_values(field: str, value: object) -> None:
    values: dict[str, object] = {
        "instrument": Instrument("RELIANCE", Exchange.NSE),
        "price": Decimal("100"),
        "previous_close": Decimal("100"),
        "open": Decimal("100"),
        "high": Decimal("101"),
        "low": Decimal("99"),
        "volume": 0,
        "as_of": datetime(2026, 12, 3, 10, 0, tzinfo=UTC),
    }
    values[field] = value

    with pytest.raises(InvalidValueError):
        LiveTick(**values)  # type: ignore[arg-type]
