from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

import httpx

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.domain.market.instrument import Exchange, Instrument

_IST = ZoneInfo("Asia/Kolkata")
_MAX_FILE_BYTES = 20 * 1024 * 1024
_ISIN = re.compile(r"IN[A-Z0-9]{10}\Z")
_EXCHANGE_SEGMENTS = {"NSE": "nse_cm", "BSE": "bse_cm"}


class KotakScripMasterResponseError(Exception):
    def __init__(self, response: object, message: str) -> None:
        self.response = response
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class _Scrip:
    instrument: Instrument
    segment: str
    token: str


class KotakScripMaster:
    def __init__(self, cache_path: Path) -> None:
        self._cache_path = cache_path
        self._records: tuple[_Scrip, ...] = ()
        self._by_key: dict[str, _Scrip] = {}
        self._by_token: dict[tuple[str, str], Instrument] = {}
        self._loaded = False

    def load_cached(self) -> None:
        for segment in _EXCHANGE_SEGMENTS.values():
            candidates = sorted(self._cache_path.glob(f"{segment}-*.csv"), reverse=True)
            if not candidates:
                self._loaded = True
                return
            latest = candidates[0]
            if not latest.is_file():
                self._loaded = True
                return
        records: list[_Scrip] = []
        for segment in _EXCHANGE_SEGMENTS.values():
            candidates = sorted(self._cache_path.glob(f"{segment}-*.csv"), reverse=True)
            records.extend(self._parse(candidates[0].read_text(encoding="utf-8-sig"), segment))
        self._set_records(records)
        self._loaded = True

    def refresh_if_needed(self, client: object) -> None:
        date_key = datetime.now(_IST).date().isoformat()
        paths = {
            segment: self._cache_path / f"{segment}-{date_key}.csv"
            for segment in _EXCHANGE_SEGMENTS.values()
        }
        if all(path.is_file() for path in paths.values()):
            records = [
                scrip
                for segment, path in paths.items()
                for scrip in self._parse(path.read_text(encoding="utf-8-sig"), segment)
            ]
            self._set_records(records)
            self._loaded = True
            return

        response = client.scrip_master()  # type: ignore[attr-defined]
        data = response.get("data") if isinstance(response, dict) else None
        if not isinstance(data, dict):
            data = response
        file_paths = data.get("filesPaths") if isinstance(data, dict) else None
        if not isinstance(file_paths, list):
            raise KotakScripMasterResponseError(
                response, "Kotak scrip-master response did not contain a filesPaths list."
            )

        urls: dict[str, str] = {}
        for segment in paths:
            url = next(
                (
                    value
                    for value in file_paths
                    if isinstance(value, str) and segment in urlsplit(value).path.lower()
                ),
                None,
            )
            if url is None:
                raise KotakScripMasterResponseError(
                    response, "Kotak scrip-master response omitted a required exchange file."
                )
            urls[segment] = url

        self._cache_path.mkdir(parents=True, exist_ok=True)
        downloaded: dict[str, str] = {}
        try:
            for segment, url in urls.items():
                parsed = urlsplit(url)
                if (
                    parsed.scheme != "https"
                    or parsed.hostname is None
                    or not parsed.hostname.endswith(".kotaksecurities.com")
                ):
                    raise ExternalServiceUnavailableError()
                with httpx.stream("GET", url, timeout=30.0, follow_redirects=False) as response:
                    response.raise_for_status()
                    content = bytearray()
                    for chunk in response.iter_bytes():
                        if len(content) + len(chunk) > _MAX_FILE_BYTES:
                            raise ExternalServiceUnavailableError()
                        content.extend(chunk)
                text = bytes(content).decode("utf-8-sig")
                self._parse(text, segment)
                downloaded[segment] = text
        except (httpx.HTTPError, UnicodeError, csv.Error, ValueError) as exc:
            raise ExternalServiceUnavailableError() from exc

        records = [
            scrip for segment, text in downloaded.items() for scrip in self._parse(text, segment)
        ]
        for segment, text in downloaded.items():
            path = paths[segment]
            temporary = path.with_suffix(".tmp")
            temporary.write_text(text, encoding="utf-8")
            temporary.replace(path)
        self._set_records(records)
        self._loaded = True

    def search(self, query: str, limit: int) -> tuple[Instrument, ...]:
        self._ensure_loaded()
        if not self._records:
            raise ExternalServiceUnavailableError()
        normalized = query.strip().casefold()
        if not normalized or limit < 1:
            raise ValueError("A non-empty query and positive limit are required.")

        ranked: list[tuple[int, str, str, Instrument]] = []
        for record in self._records:
            symbol = record.instrument.symbol.casefold()
            name = (record.instrument.name or "").casefold()
            if symbol == normalized:
                rank = 0
            elif symbol.startswith(normalized):
                rank = 1
            elif normalized in name:
                rank = 2
            else:
                continue
            ranked.append(
                (
                    rank,
                    record.instrument.exchange.value,
                    record.instrument.symbol,
                    record.instrument,
                )
            )
        ranked.sort(key=lambda result: result[:3])
        return tuple(result[3] for result in ranked[:limit])

    def token_for(self, instrument: Instrument) -> tuple[str, str]:
        self._ensure_loaded()
        record = self._by_key.get(instrument.key)
        if record is None:
            raise ValueError("Instrument is not present in the Kotak scrip master.")
        return record.segment, record.token

    def instrument_for_token(self, segment: str, token: str) -> Instrument | None:
        self._ensure_loaded()
        return self._by_token.get((segment, token))

    def _ensure_loaded(self) -> None:
        if not self._loaded:
            self.load_cached()

    def _set_records(self, records: list[_Scrip]) -> None:
        by_key = {record.instrument.key: record for record in records}
        self._records = tuple(by_key.values())
        self._by_key = by_key
        self._by_token = {
            (record.segment, record.token): record.instrument for record in self._records
        }

    @staticmethod
    def _parse(text: str, segment: str) -> list[_Scrip]:
        rows = csv.DictReader(io.StringIO(text))
        if rows.fieldnames is None or not {"pSymbol", "pTrdSymbol"}.issubset(rows.fieldnames):
            raise ValueError("Kotak scrip master is missing required columns.")

        exchange = Exchange.NSE if segment == "nse_cm" else Exchange.BSE
        records: list[_Scrip] = []
        for row in rows:
            token = (row.get("pSymbol") or "").strip()
            trading_symbol = (row.get("pTrdSymbol") or "").strip()
            symbol = (row.get("pSymbolName") or "").strip()
            if not symbol:
                symbol = re.sub(r"-EQ$", "", trading_symbol, flags=re.IGNORECASE)
            if not token or not symbol or any(char.isspace() for char in symbol):
                continue
            company_name = (
                row.get("pCompanyName") or row.get("pSymbolName") or trading_symbol or symbol
            ).strip()
            isin_value = (row.get("pIsin") or "").strip().upper()
            instrument = Instrument(
                symbol=symbol,
                exchange=exchange,
                name=company_name or symbol,
                isin=isin_value if _ISIN.fullmatch(isin_value) else None,
            )
            records.append(_Scrip(instrument, segment, token))
        return records
