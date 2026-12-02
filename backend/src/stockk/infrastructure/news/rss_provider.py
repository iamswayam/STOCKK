from __future__ import annotations

import re
from dataclasses import replace
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit, urlunsplit
from xml.etree.ElementTree import Element

import httpx
import structlog
from defusedxml import ElementTree
from defusedxml.common import DefusedXmlException

from stockk.application.errors import ExternalServiceUnavailableError
from stockk.application.ports.market_data import Sourced
from stockk.application.ports.news import NewsProvider
from stockk.domain.evidence.source import SourceRef
from stockk.domain.market.instrument import Instrument
from stockk.domain.news.news_item import NewsItem

_MAX_RESPONSE_BYTES = 2 * 1024 * 1024
_MAX_REDIRECTS = 3
_logger = structlog.get_logger(__name__)


class _ResponseTooLargeError(Exception):
    pass


class RSSNewsProvider(NewsProvider):
    name = "public-rss"

    def __init__(
        self,
        feed_urls: tuple[str, ...],
        *,
        timeout_seconds: int,
        max_items: int,
        user_agent: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._feed_urls = feed_urls
        self._timeout_seconds = timeout_seconds
        self._max_items = max_items
        self._user_agent = user_agent
        self._transport = transport

    async def get_news(
        self, instrument: Instrument | None, limit: int
    ) -> Sourced[tuple[NewsItem, ...]]:
        if not self._feed_urls:
            raise ExternalServiceUnavailableError()

        collected: dict[str, NewsItem] = {}
        successful_feeds = 0
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(self._timeout_seconds),
            follow_redirects=True,
            max_redirects=_MAX_REDIRECTS,
            headers={"User-Agent": self._user_agent},
            transport=self._transport,
        ) as client:
            for feed_url in self._feed_urls:
                try:
                    items = await self._fetch_feed(client, feed_url)
                except (
                    httpx.HTTPError,
                    DefusedXmlException,
                    ElementTree.ParseError,
                    UnicodeError,
                    ValueError,
                    _ResponseTooLargeError,
                ):
                    _logger.warning(
                        "RSS news feed failed",
                        feed_host=urlsplit(feed_url).hostname,
                    )
                    continue
                successful_feeds += 1
                for item in items:
                    if instrument is not None and not _matches_instrument(item, instrument):
                        continue
                    normalized_url = _normalize_url(item.url)
                    collected.setdefault(
                        normalized_url,
                        replace(item, instrument=instrument) if instrument is not None else item,
                    )

        if successful_feeds == 0:
            raise ExternalServiceUnavailableError()

        ordered = sorted(
            collected.values(),
            key=lambda item: (item.published_at, _normalize_url(item.url)),
            reverse=True,
        )
        return Sourced(
            value=tuple(ordered[: min(limit, self._max_items)]),
            source=SourceRef(provider=self.name),
            retrieved_at=datetime.now(UTC),
            from_cache=False,
        )

    async def _fetch_feed(self, client: httpx.AsyncClient, feed_url: str) -> tuple[NewsItem, ...]:
        content = bytearray()
        async with client.stream("GET", feed_url) as response:
            response.raise_for_status()
            if response.url.scheme not in {"http", "https"}:
                raise ValueError("RSS feed redirected to a non-HTTP URL")
            async for chunk in response.aiter_bytes():
                if len(content) + len(chunk) > _MAX_RESPONSE_BYTES:
                    raise _ResponseTooLargeError()
                content.extend(chunk)
        root = ElementTree.fromstring(bytes(content))
        return _parse_feed(root)


def _parse_feed(root: Element) -> tuple[NewsItem, ...]:
    feed_type = _local_name(root.tag)
    if feed_type == "rss":
        channel = next(
            (element for element in root if _local_name(element.tag) == "channel"),
            None,
        )
        if channel is None:
            raise ValueError("RSS channel is missing")
        publisher = _child_text(channel, "title")
        return tuple(
            item
            for element in channel
            if _local_name(element.tag) == "item"
            if (item := _rss_item(element, publisher)) is not None
        )
    if feed_type == "feed":
        publisher = _child_text(root, "title")
        return tuple(
            item
            for element in root
            if _local_name(element.tag) == "entry"
            if (item := _atom_item(element, publisher)) is not None
        )
    raise ValueError("unsupported feed root")


def _rss_item(element: Element, publisher: str | None) -> NewsItem | None:
    title = _child_text(element, "title")
    link = _child_text(element, "link")
    date_text = _child_text(element, "pubdate")
    source = _child_text(element, "source")
    return _make_news_item(title, link, source or publisher, date_text, atom=False)


def _atom_item(element: Element, publisher: str | None) -> NewsItem | None:
    title = _child_text(element, "title")
    link = next(
        (
            child.attrib.get("href")
            for child in element
            if _local_name(child.tag) == "link"
            and child.attrib.get("rel", "alternate") == "alternate"
        ),
        None,
    )
    date_text = _child_text(element, "published") or _child_text(element, "updated")
    source = next(
        (_child_text(child, "name") for child in element if _local_name(child.tag) == "author"),
        None,
    )
    return _make_news_item(title, link, source or publisher, date_text, atom=True)


def _make_news_item(
    title: str | None,
    url: str | None,
    publisher: str | None,
    date_text: str | None,
    *,
    atom: bool,
) -> NewsItem | None:
    published_at = _parse_date(date_text, atom=atom)
    if not title or not url or not publisher or published_at is None:
        return None
    clean_title, clean_publisher = title.strip(), publisher.strip()
    if not clean_title or not clean_publisher:
        return None
    try:
        parsed_url = urlsplit(url)
        port = parsed_url.port
    except ValueError:
        return None
    if (
        parsed_url.scheme.lower() not in {"http", "https"}
        or not parsed_url.hostname
        or parsed_url.username is not None
        or parsed_url.password is not None
        or (port is not None and not 0 < port < 65536)
    ):
        return None
    return NewsItem(
        title=clean_title,
        url=url,
        publisher=clean_publisher,
        published_at=published_at,
    )


def _parse_date(value: str | None, *, atom: bool) -> datetime | None:
    if not value:
        return None
    try:
        if atom:
            parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        else:
            parsed = parsedate_to_datetime(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _child_text(element: Element, name: str) -> str | None:
    child = next((child for child in element if _local_name(child.tag) == name), None)
    if child is None or child.text is None:
        return None
    return child.text.strip() or None


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _normalize_url(url: str) -> str:
    parsed = urlsplit(url)
    scheme = parsed.scheme.lower()
    hostname = (parsed.hostname or "").lower()
    if parsed.port is not None and not (
        (scheme == "http" and parsed.port == 80) or (scheme == "https" and parsed.port == 443)
    ):
        hostname = f"{hostname}:{parsed.port}"
    if parsed.username is not None or parsed.password is not None:
        user_info = f"{parsed.username or ''}:{parsed.password or ''}@"
    else:
        user_info = ""
    netloc = f"{user_info}{hostname}"
    return urlunsplit((scheme, netloc, parsed.path or "/", parsed.query, ""))


def _matches_instrument(item: NewsItem, instrument: Instrument) -> bool:
    terms = [instrument.symbol]
    if instrument.name:
        terms.append(instrument.name)
    return any(
        re.search(rf"(?<!\w){re.escape(term)}(?!\w)", item.title, re.IGNORECASE) is not None
        for term in terms
    )
