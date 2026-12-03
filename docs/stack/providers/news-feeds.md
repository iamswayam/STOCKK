# News Feed Verification

Each candidate was fetched once on 2026-12-03. The check recorded HTTP status, XML root, and entry
count only; it did not print or retain article text. No candidate is enabled by default because
automated-use permission was not confirmed for any source.

| Candidate | Feed URL | Result | Terms/feed page checked | Status |
|---|---|---|---|---|
| Mint markets | `https://www.livemint.com/rss/markets` | HTTP 200; RSS; 35 entries | [Terms of Use](https://www.livemint.com/terms-of-use) prohibit automated crawlers/scrapers and say feeds may have separate terms | Excluded |
| Moneycontrol latest news | `https://www.moneycontrol.com/rss/latestnews.xml` | HTTP 200; RSS; 15 entries | [Terms page](https://www.moneycontrol.com/terms-of-use.html) returned HTTP 503; separate terms could not be verified | Excluded |
| The Hindu markets | `https://www.thehindu.com/business/markets/feeder/default.rss` | HTTP 200; RSS; 60 entries | [Terms of Use](https://www.thehindu.com/terms-of-use/) and the alternate terms page returned HTTP 404; permission could not be verified | Excluded |
| Economic Times markets | `https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms` | HTTP 200; RSS; 50 entries | [Terms of Use](https://economictimes.indiatimes.com/terms-of-use) and the alternate terms page returned HTTP 404; permission could not be verified | Excluded |
| Google News RELIANCE search | `https://news.google.com/rss/search?q=RELIANCE+NSE&hl=en-IN&gl=IN&ceid=IN:en` | HTTP 200; RSS; 25 entries | [Google Terms](https://policies.google.com/terms?hl=en) prohibit automated access that violates machine-readable instructions; [robots.txt](https://news.google.com/robots.txt) disallows `/rss` for `User-agent: *` | Excluded |

`STOCKK_NEWS_FEED_URLS` therefore defaults to an empty JSON list. Configure a source only after its
current terms explicitly allow automated retrieval; the adapter does not provide legal permission.
