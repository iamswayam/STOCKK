from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API_URL = "https://api.gdeltproject.org/api/v2/doc/doc"
PARAMS = {
    "mode": "ArtList",
    "format": "json",
    "sort": "DateDesc",
    "timespan": "3d",
    "maxrecords": "10",
}
QUERIES: tuple[tuple[str, str, Callable[[str], bool]], ...] = (
    (
        "RELIANCE",
        '("Reliance Industries" OR RELIANCE) sourcecountry:IN sourcelang:english',
        lambda title: "reliance" in title.casefold(),
    ),
    (
        "TCS",
        '("Tata Consultancy Services" OR TCS) sourcecountry:IN sourcelang:english',
        lambda title: re.search(r"\bTCS\b|Tata Consultancy", title, re.IGNORECASE) is not None,
    ),
    (
        "HDFCBANK",
        '("HDFC Bank" OR HDFCBANK) sourcecountry:IN sourcelang:english',
        lambda title: re.search(r"\bHDFC Bank\b|\bHDFCBANK\b", title, re.IGNORECASE) is not None,
    ),
    (
        "MARKET",
        '(Sensex OR Nifty OR "Indian stock market") sourcecountry:IN sourcelang:english',
        lambda title: (
            re.search(r"\bSensex\b|\bNifty\b|Indian stock market", title, re.IGNORECASE) is not None
        ),
    ),
)


def main() -> None:
    last_request_started: float | None = None
    for label, query, relevant in QUERIES:
        if last_request_started is not None:
            time.sleep(max(0.0, 6.0 - (time.monotonic() - last_request_started)))
        params = urlencode({**PARAMS, "query": query})
        request = Request(f"{API_URL}?{params}", headers={"User-Agent": "STOCKK/0.1.0"})
        last_request_started = time.monotonic()
        try:
            with urlopen(request, timeout=10) as response:
                body = response.read(2 * 1024 * 1024 + 1)
                content_type = response.headers.get("Content-Type", "")
                status = response.status
        except (HTTPError, URLError, TimeoutError, OSError) as error:
            print(f"{label}: request failed: {type(error).__name__}: {error}")
            continue
        if len(body) > 2 * 1024 * 1024:
            print(f"{label}: response exceeded 2 MiB")
            continue
        if not body:
            print(f"{label}: empty response (HTTP {status}, {content_type})")
            continue
        try:
            payload = json.loads(body)
        except (UnicodeDecodeError, json.JSONDecodeError):
            print(
                f"{label}: non-JSON response (HTTP {status}, {content_type}): "
                f"{body[:300].decode('utf-8', errors='replace')}"
            )
            continue
        articles = payload.get("articles") if isinstance(payload, dict) else None
        if not isinstance(articles, list):
            print(f"{label}: JSON response did not contain an articles list")
            continue
        titles = [
            item["title"]
            for item in articles[:10]
            if isinstance(item, dict) and isinstance(item.get("title"), str)
        ]
        relevant_count = sum(relevant(title) for title in titles)
        print(f"{label}: {relevant_count}/{len(titles)} relevant; query={query}")
        for title in titles:
            print(f"  {title}")


if __name__ == "__main__":
    main()
