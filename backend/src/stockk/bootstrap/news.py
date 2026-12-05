from stockk.application.ports.news import NewsProvider
from stockk.core.config import Settings
from stockk.infrastructure.market_data.cache import SQLiteMarketDataCache
from stockk.infrastructure.news.cached_provider import CachedNewsProvider
from stockk.infrastructure.news.gdelt_provider import GDELTNewsProvider
from stockk.infrastructure.news.rss_provider import RSSNewsProvider


def build_news(settings: Settings) -> NewsProvider:
    cache = SQLiteMarketDataCache(settings.market_data_cache_path)
    if settings.news_source == "gdelt":
        provider: NewsProvider = GDELTNewsProvider(
            timeout_seconds=settings.news_http_timeout_seconds,
            max_items=settings.news_max_items,
            user_agent=settings.news_user_agent,
        )
    else:
        feed_urls = settings.news_feed_urls if settings.news_source == "rss" else ()
        provider = RSSNewsProvider(
            feed_urls,
            timeout_seconds=settings.news_http_timeout_seconds,
            max_items=settings.news_max_items,
            user_agent=settings.news_user_agent,
        )
    return CachedNewsProvider(
        provider,
        cache,
        ttl_seconds=settings.news_ttl_seconds,
    )
