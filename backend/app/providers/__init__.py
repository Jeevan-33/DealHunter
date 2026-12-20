from ..config import Settings
from .base import HistoryPoint, ProductProvider, ProviderError, RawListing, RawReview
from .demo_provider import DemoProductProvider
from .search_provider import OfficialMarketplaceAPIProvider, SearchAPIProductProvider, SerperProductProvider


def all_providers(settings: Settings) -> list[ProductProvider]:
    return [
        DemoProductProvider(settings.demo_data_path),
        SearchAPIProductProvider(
            settings.serpapi_api_key, settings.serpapi_base_url, settings.serpapi_country,
            settings.provider_timeout_seconds,
        ),
        SerperProductProvider(
            settings.serper_api_key, settings.serpapi_country, settings.provider_timeout_seconds,
        ),
        OfficialMarketplaceAPIProvider(
            settings.marketplace_feed_url, settings.marketplace_feed_api_key,
            settings.marketplace_feed_name, settings.provider_timeout_seconds,
        ),
    ]


def active_providers(settings: Settings) -> list[ProductProvider]:
    """Demo mode uses only sample data, so it is never mixed with live data."""
    wanted = [p for p in all_providers(settings) if (p.data_mode == "demo") == settings.demo_mode]
    return [p for p in wanted if p.is_configured()]
