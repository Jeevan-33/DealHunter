"""Live providers that use sanctioned APIs only. No HTML scraping.

- SearchAPIProductProvider: SerpApi's Google Shopping API.
- SerperProductProvider: Serper.dev's Google Shopping API.
- OfficialMarketplaceAPIProvider: a JSON feed/API that you are authorised to
  use (affiliate feed, partner API behind your own adapter). The expected
  response format is documented in docs/PROVIDERS.md.
"""
import re

import httpx
from pydantic import ValidationError

from ..schemas.requirements import Requirements
from ..utils.time import utcnow
from .base import ProductProvider, ProviderError, RawListing
from .relevance import is_relevant

_QUERY_NOUN = {"laptop": "laptop", "smartphone": "smartphone", "headphones": "headphones", "monitor": "monitor"}
_KNOWN_BRANDS = (
    "Acer", "Apple", "Asus", "BenQ", "boAt", "Bose", "Dell", "Gigabyte", "Google", "HP", "iQOO", "JBL",
    "Lenovo", "LG", "Motorola", "MSI", "Nothing", "OnePlus", "Oppo", "Poco", "Realme", "Redmi", "Samsung",
    "Sennheiser", "Sony", "ViewSonic", "Vivo", "Xiaomi", "Zebronics",
)


def build_query(req: Requirements) -> str:
    parts = [_QUERY_NOUN.get(req.category or "", req.category or "product")]
    if ram := req.mandatory_specs.get("ram_gb_min"):
        parts.append(f"{int(ram)}GB RAM")
    if req.mandatory_specs.get("dedicated_gpu"):
        parts.append("dedicated graphics")
    if "gaming" in req.use_cases:
        parts.append("gaming")
    if req.budget_max:
        parts.append(f"under {int(req.budget_max)}")
    return " ".join(parts)


def _get_json(url: str, *, params: dict, headers: dict | None, timeout: float, client: httpx.Client | None,
              body: dict | None = None):
    """GET, or POST when a JSON body is given."""
    method = "GET" if body is None else "POST"
    send = client.request if client is not None else httpx.request
    try:
        response = send(method, url, params=params, json=body, headers=headers, timeout=timeout)
    except httpx.TransportError as exc:
        # Never include the URL: it may carry an API key.
        raise ProviderError(f"Network error: {type(exc).__name__}", transient=True) from None
    if response.status_code == 429:
        raise ProviderError("Provider rate limit reached; not retrying", transient=False)
    if response.status_code >= 500:
        raise ProviderError(f"Provider returned HTTP {response.status_code}", transient=True)
    if response.status_code >= 400:
        raise ProviderError(f"Provider rejected the request (HTTP {response.status_code})")
    try:
        return response.json()
    except ValueError:
        raise ProviderError("Provider returned a non-JSON response") from None


class SearchAPIProductProvider(ProductProvider):
    name = "serpapi"

    def __init__(self, api_key: str, base_url: str, country: str, timeout: float, client: httpx.Client | None = None):
        self.api_key, self.base_url, self.country = api_key, base_url, country
        self.timeout, self.client = timeout, client

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def shop(self, query: str) -> list[dict]:
        """Raw offers for a free-text query, from every store Google Shopping returns."""
        params = {"engine": "google_shopping", "q": query, "gl": self.country, "hl": "en", "api_key": self.api_key}
        data = _get_json(self.base_url, params=params, headers=None, timeout=self.timeout, client=self.client)
        if data.get("error") and not data.get("shopping_results"):
            raise ProviderError(f"SerpApi error: {data['error']}")
        return [
            {"title": x.get("title"), "seller": x.get("source"), "price": x.get("extracted_price"),
             "url": x.get("product_link") or x.get("link"), "image_url": x.get("thumbnail"),
             "rating": x.get("rating"), "review_count": x.get("reviews")}
            for x in data.get("shopping_results", [])
        ]

    def search(self, requirements: Requirements) -> list[RawListing]:
        return _to_listings(self.name, self.shop(build_query(requirements)), requirements, self.country)


def _rupees(text: object) -> float | None:
    """'\u20b954,990.00' -> 54990.0"""
    match = re.search(r"\d[\d,]*(?:\.\d+)?", str(text or ""))
    return float(match.group().replace(",", "")) if match else None


class SerperProductProvider(ProductProvider):
    name = "serper"

    def __init__(self, api_key: str, country: str, timeout: float, client: httpx.Client | None = None):
        self.api_key, self.country = api_key, country
        self.timeout, self.client = timeout, client

    def is_configured(self) -> bool:
        return bool(self.api_key)

    def shop(self, query: str) -> list[dict]:
        data = _get_json(
            "https://google.serper.dev/shopping", params={}, body={"q": query, "gl": self.country},
            headers={"X-API-KEY": self.api_key}, timeout=self.timeout, client=self.client,
        )
        return [
            {"title": x.get("title"), "seller": x.get("source"), "price": _rupees(x.get("price")),
             "url": x.get("link"), "image_url": x.get("imageUrl"), "rating": x.get("rating"),
             "review_count": x.get("ratingCount")}
            for x in data.get("shopping", [])
        ]

    def search(self, requirements: Requirements) -> list[RawListing]:
        return _to_listings(self.name, self.shop(build_query(requirements)), requirements, self.country)


def _to_listings(provider: str, offers: list[dict], req: Requirements, country: str) -> list[RawListing]:
    currency = "INR" if country == "in" else req.currency
    query = build_query(req)
    listings = []
    for item in offers[:60]:
        title, seller = item["title"], item["seller"]
        if not title or not seller or not is_relevant(title, item["price"], req.category, query, seller):
            continue
        brand = next((b for b in _KNOWN_BRANDS if re.search(rf"^{re.escape(b)}\b", title, re.I)), None)
        try:
            listings.append(RawListing(
                provider=provider, title=title, brand=brand, category=req.category, seller=seller,
                price=item["price"], currency=currency, product_url=item["url"], image_url=item["image_url"],
                rating=item["rating"], review_count=item["review_count"], retrieved_at=utcnow(),
                data_mode="live",
            ))
        except ValidationError:
            continue
    return listings


class OfficialMarketplaceAPIProvider(ProductProvider):
    def __init__(self, url: str, api_key: str, feed_name: str, timeout: float, client: httpx.Client | None = None):
        self.url, self.api_key, self.name = url, api_key, feed_name
        self.timeout, self.client = timeout, client

    def is_configured(self) -> bool:
        return bool(self.url)

    def search(self, requirements: Requirements) -> list[RawListing]:
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else None
        data = _get_json(
            self.url, params={"category": requirements.category, "q": build_query(requirements)},
            headers=headers, timeout=self.timeout, client=self.client,
        )
        listings = []
        for item in data.get("products", []):
            try:
                item = {**item, "provider": self.name, "data_mode": "live", "history": []}
                item.setdefault("retrieved_at", utcnow().isoformat())
                item["reviews"] = [{**r, "source": self.name, "data_mode": "live"} for r in item.get("reviews", [])]
                listing = RawListing.model_validate(item)
            except (ValidationError, TypeError):
                continue
            if listing.category == requirements.category:
                listings.append(listing)
        return listings
