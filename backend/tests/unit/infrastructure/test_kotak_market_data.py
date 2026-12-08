from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest

from stockk.domain.market.instrument import Exchange, Instrument
from stockk.infrastructure.kotak.feed import map_kotak_message
from stockk.infrastructure.kotak.scrip_master import KotakScripMaster


def _directory(path: Path) -> KotakScripMaster:
    path.mkdir(exist_ok=True)
    (path / "nse_cm-2026-12-03.csv").write_text(
        "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
        "11536,nse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n"
        "11537,nse_cm,TCS-EQ,TCS,Tata Consultancy Services,INE467B01029\n"
        "11538,nse_cm,TATASTEEL-EQ,TATASTEEL,Tata Steel,INE081A01020\n",
        encoding="utf-8",
    )
    (path / "bse_cm-2026-12-03.csv").write_text(
        "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
        "500325,bse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n",
        encoding="utf-8",
    )
    return KotakScripMaster(path)


def test_scrip_master_search_orders_exact_prefix_then_name(tmp_path: Path) -> None:
    directory = _directory(tmp_path)

    exact = directory.search("reliance", 4)
    prefix = directory.search("T", 10)
    name = directory.search("consultancy", 10)

    assert [instrument.exchange for instrument in exact] == [Exchange.BSE, Exchange.NSE]
    assert prefix[0].symbol == "TATASTEEL"
    assert prefix[1].symbol == "TCS"
    assert [instrument.symbol for instrument in name] == ["TCS"]


def test_scrip_master_loads_cached_files_on_first_use(tmp_path: Path) -> None:
    directory = KotakScripMaster(tmp_path)
    (tmp_path / "nse_cm-2026-12-03.csv").write_text(
        "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
        "11536,nse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n",
        encoding="utf-8",
    )
    (tmp_path / "bse_cm-2026-12-03.csv").write_text(
        "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
        "500325,bse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n",
        encoding="utf-8",
    )

    assert [item.exchange for item in directory.search("reliance", 4)] == [
        Exchange.BSE,
        Exchange.NSE,
    ]


@pytest.mark.parametrize("wrapped", [False, True])
def test_scrip_master_refresh_accepts_sdk_payload_shapes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    wrapped: bool,
) -> None:
    payload = {
        "filesPaths": [
            "https://cdn.kotaksecurities.com/files/nse_cm_daily.csv",
            "https://cdn.kotaksecurities.com/files/bse_cm_daily.csv",
        ]
    }
    response = {"data": payload} if wrapped else payload
    csv_contents = {
        "nse_cm": (
            "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
            "11536,nse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n"
        ),
        "bse_cm": (
            "pSymbol,pExchSeg,pTrdSymbol,pSymbolName,pCompanyName,pIsin\n"
            "500325,bse_cm,RELIANCE-EQ,RELIANCE,Reliance Industries,INE002A01018\n"
        ),
    }

    class DownloadResponse:
        def __init__(self, segment: str) -> None:
            self.segment = segment

        def __enter__(self) -> DownloadResponse:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def raise_for_status(self) -> None:
            return None

        def iter_bytes(self) -> Iterator[bytes]:
            yield csv_contents[self.segment].encode()

    def fake_stream(method: str, url: str, **kwargs: object) -> DownloadResponse:
        assert method == "GET"
        segment = "nse_cm" if "nse_cm" in url else "bse_cm"
        return DownloadResponse(segment)

    monkeypatch.setattr(httpx, "stream", fake_stream)
    directory = KotakScripMaster(tmp_path / "cache")
    client = SimpleNamespace(scrip_master=lambda: response)

    directory.refresh_if_needed(client)

    assert directory.token_for(Instrument("RELIANCE", Exchange.NSE)) == (
        "nse_cm",
        "11536",
    )


def test_sdk_market_picture_maps_to_live_tick(tmp_path: Path) -> None:
    directory = _directory(tmp_path)
    message = {
        "type": "scrip",
        "exchange_segment": "nse_cm",
        "instrument_token": "11536",
        "trading_symbol": "RELIANCE-EQ",
        "level": 4,
        "last_traded_price": 123.45,
        "open_price": 120.0,
        "high_price": 124.0,
        "low_price": 119.5,
        "close_price": 122.0,
        "average_trade_price": 0.0,
        "last_trade_time": 1796292000,
        "last_update_time": 1796292000,
        "last_trade_qty": 1,
        "total_buy_quantity": 2,
        "total_sell_quantity": 3,
        "volume_traded_today": 250,
        "open_interest": 0,
        "net_change": 1.45,
        "net_change_percent": 1.0,
        "upper_circuit_limit": 0.0,
        "lower_circuit_limit": 0.0,
        "yearly_high": 0.0,
        "yearly_low": 0.0,
        "total_traded_value": 0.0,
        "market_lot": 1,
        "precision": 2,
        "multiplier": 1,
        "auction": False,
        "buy": [],
        "sell": [],
    }

    tick = map_kotak_message(message, directory)

    assert tick is not None
    assert tick.instrument == Instrument(
        "RELIANCE", Exchange.NSE, "Reliance Industries", "INE002A01018"
    )
    assert str(tick.price) == "123.45"
    assert str(tick.previous_close) == "122.0"
    assert tick.volume == 250
    assert tick.as_of.tzinfo is not None


def test_kotak_wall_clock_timestamp_is_converted_from_ist_to_utc(tmp_path: Path) -> None:
    directory = _directory(tmp_path)
    message = {
        "type": "scrip",
        "exchange_segment": "nse_cm",
        "instrument_token": "11536",
        "last_traded_price": 123.45,
        "open_price": 120.0,
        "high_price": 124.0,
        "low_price": 119.5,
        "close_price": 122.0,
        "last_update_time": int(datetime(2026, 12, 4, 9, 15, 55, tzinfo=UTC).timestamp()),
        "volume_traded_today": 250,
    }

    tick = map_kotak_message(message, directory)

    assert tick is not None
    assert tick.as_of == datetime(2026, 12, 4, 3, 45, 55, tzinfo=UTC)
