from __future__ import annotations

import asyncio
import json
import re
import time
import unicodedata
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from urllib.parse import urlsplit, urlunsplit

import httpx
import structlog

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.market_data import Sourced
from stockk.application.ports.news import NewsProvider
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem

_API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_REQUEST_INTERVAL_SECONDS = 6.0
_SEENDATE_PATTERN = re.compile(r"\d{8}T\d{6}Z\Z")
_logger = structlog.get_logger(__name__)


async def _async_sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


class GDELTRequestThrottle:
    def __init__(
        self,
        *,
        interval_seconds: float = _REQUEST_INTERVAL_SECONDS,
        clock: Callable[[], float] = time.monotonic,
        sleep: Callable[[float], Awaitable[None]] = _async_sleep,
    ) -> None:
        self._interval_seconds = interval_seconds
        self._clock = clock
        self._sleep = sleep
        self._lock = asyncio.Lock()
        self._last_started: float | None = None

    async def wait(self) -> None:
        async with self._lock:
            now = self._clock()
            if self._last_started is not None:
                delay = self._interval_seconds - (now - self._last_started)
                if delay > 0:
                    await self._sleep(delay)
            self._last_started = self._clock()


_PROCESS_THROTTLE = GDELTRequestThrottle()


class GDELTNewsProvider(NewsProvider):
    name = "gdelt-doc-2-0"

    def __init__(
        self,
        *,
        timeout_seconds: float = 10,
        max_items: int = 50,
        user_agent: str = "STOCKK/0.1.0 (+https://github.com/iamswayam/STOCKK)",
        transport: httpx.AsyncBaseTransport | None = None,
        throttle: GDELTRequestThrottle | None = None,
    ) -> None:
        self._timeout_seconds = timeout_seconds
        self._max_items = max_items
        self._user_agent = user_agent
        self._transport = transport
        self._throttle = throttle if throttle is not None else _PROCESS_THROTTLE

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        requested_limit = min(limit, self._max_items)
        if requested_limit < 1:
            raise ValueError("limit must be positive.")
        params = {
            "query": build_gdelt_query(instrument),
            "mode": "ArtList",
            "format": "json",
            "sort": "DateDesc",
            "timespan": "3d",
            "maxrecords": str(requested_limit),
        }
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout_seconds),
            follow_redirects=True,
            max_redirects=3,
            headers={
                "Accept": "application/json",
                "User-Agent": self._user_agent,
            },
            transport=self._transport,
        ) as client:
            await self._throttle.wait()
            try:
                async with asyncio.timeout(self._timeout_seconds):
                    payload = await self._fetch(client, params)
            except TimeoutError as exc:
                _logger.warning("GDELT DOC request timed out")
                raise ExternalServiceUnavailableError() from exc

        items = _parse_articles(payload, instrument)
        ordered = sorted(
            items,
            key=lambda item: (item.published_at, _normalize_url(item.url)),
            reverse=True,
        )
        return Sourced(
            value=tuple(ordered[:requested_limit]),
            source=SourceRef(provider=self.name, url=_API_URL),
            retrieved_at=datetime.now(UTC),
            from_cache=False,
        )

    async def _fetch(self, client: httpx.AsyncClient, params: dict[str, str]) -> object:
        content = bytearray()
        try:
            async with client.stream("GET", _API_URL, params=params) as response:
                response.raise_for_status()
                content_type = response.headers.get("content-type", "").split(";", 1)[0].strip()
                if content_type != "application/json" and not content_type.endswith("+json"):
                    raise ExternalServiceUnavailableError()
                async for chunk in response.aiter_bytes():
                    if len(content) + len(chunk) > _MAX_RESPONSE_BYTES:
                        raise ExternalServiceUnavailableError()
                    content.extend(chunk)
        except httpx.HTTPStatusError as exc:
            _logger.warning(
                "GDELT DOC request failed",
                status_code=exc.response.status_code,
            )
            raise ExternalServiceUnavailableError() from exc
        except httpx.HTTPError as exc:
            _logger.warning("GDELT DOC request failed", error_type=type(exc).__name__)
            raise ExternalServiceUnavailableError() from exc

        if not content:
            raise ExternalServiceUnavailableError()
        try:
            return json.loads(content)
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ExternalServiceUnavailableError() from exc


def build_gdelt_query(instrument: Instrument | None) -> str:
    if instrument is None:
        expression = '(Sensex OR Nifty OR "Indian stock market")'
    elif instrument.name and instrument.name.strip():
        name = " ".join(instrument.name.replace('"', "").split())
        expression = (
            f'("{name}" OR {instrument.symbol})'
            if name.casefold() != instrument.symbol.casefold()
            else instrument.symbol
        )
    else:
        expression = instrument.symbol
    return f"{expression} sourcecountry:IN sourcelang:english"


def _parse_articles(payload: object, instrument: Instrument | None) -> list[NewsItem]:
    articles = payload.get("articles") if isinstance(payload, dict) else None
    if not isinstance(articles, list):
        raise ExternalServiceUnavailableError()

    collected: list[NewsItem] = []
    seen_urls: set[str] = set()
    seen_titles: set[str] = set()
    for article in articles:
        if not isinstance(article, dict):
            continue
        title = article.get("title")
        url = article.get("url")
        publisher = article.get("domain")
        seendate = article.get("seendate")
        if (
            not isinstance(title, str)
            or not title.strip()
            or not isinstance(url, str)
            or not url.strip()
            or not isinstance(publisher, str)
            or not publisher.strip()
        ):
            continue
        clean_title, clean_url, clean_publisher = title.strip(), url.strip(), publisher.strip()
        try:
            published_at = parse_seendate(seendate)
        except ValueError:
            continue
        normalized_url = _normalize_url(clean_url)
        if not normalized_url:
            continue
        normalized_title = _normalize_title(clean_title)
        if not normalized_title or normalized_url in seen_urls or normalized_title in seen_titles:
            continue
        seen_urls.add(normalized_url)
        seen_titles.add(normalized_title)
        collected.append(
            NewsItem(
                title=clean_title,
                url=clean_url,
                publisher=clean_publisher,
                published_at=published_at,
                instrument=instrument,
            )
        )
    return collected


def parse_seendate(value: object) -> datetime:
    if not isinstance(value, str) or _SEENDATE_PATTERN.fullmatch(value) is None:
        raise ValueError("GDELT seendate must use YYYYMMDDTHHMMSSZ.")
    return datetime.strptime(value, "%Y%m%dT%H%M%SZ").replace(tzinfo=UTC)


def _normalize_title(title: str) -> str:
    return " ".join(unicodedata.normalize("NFKC", title).split()).casefold()


def _normalize_url(url: str) -> str:
    try:
        parsed = urlsplit(url)
        port = parsed.port
    except ValueError:
        return ""
    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()
    if (
        scheme not in {"http", "https"}
        or not hostname
        or parsed.username is not None
        or parsed.password is not None
    ):
        return ""
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    if port is not None and not (
        (scheme == "http" and port == 80) or (scheme == "https" and port == 443)
    ):
        hostname = f"{hostname}:{port}"
    return urlunsplit((scheme, hostname, parsed.path or "/", parsed.query, ""))
