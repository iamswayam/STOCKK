from stockk.core.config import Settings
from stockk.infrastructure.kotak.feed import KotakLiveFeed
from stockk.infrastructure.kotak.scrip_master import KotakScripMaster


def build_kotak(
    settings: Settings,
) -> tuple[KotakScripMaster, KotakLiveFeed | None]:
    directory = KotakScripMaster(settings.kotak_scrip_cache_path)
    feed = KotakLiveFeed(settings, directory) if settings.broker_enabled else None
    return directory, feed
