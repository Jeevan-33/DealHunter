# Product data providers

All providers implement `ProductProvider` (`backend/app/providers/base.py`):

```python
class ProductProvider(ABC):
    name: str
    data_mode: str            # "demo" or "live"
    def is_configured(self) -> bool: ...
    def search(self, requirements: Requirements) -> list[RawListing]: ...
```

`DEMO_MODE=true` activates only demo providers. `DEMO_MODE=false` activates only configured live providers, so sample and live data are never mixed in a result.

| Class | Source | Configure with | Verification status |
|---|---|---|---|
| `DemoProductProvider` | `data/demo_products.json` (fictional) | nothing | Tested end to end |
| `SearchAPIProductProvider` | [SerpApi Google Shopping](https://serpapi.com/google-shopping-api) | `SERPAPI_API_KEY` | Tested against **mocked** HTTP responses only. **Not run against the real service.** |
| `OfficialMarketplaceAPIProvider` | An authorised JSON feed you supply | `MARKETPLACE_FEED_URL`, `MARKETPLACE_FEED_API_KEY` | Tested against **mocked** HTTP responses only |

There is no built-in Amazon, Flipkart or other marketplace integration. No HTML is scraped.

## What live search can and cannot provide

SerpApi shopping results give title, seller, price, link, thumbnail, rating and review count. They do **not** give warranty, review text or structured specifications. Specifications are extracted conservatively from the title, so:

- a mandatory requirement the title does not state is **unverified**, and the product is excluded;
- review analysis shows "Insufficient review evidence";
- scores carry lower confidence.

Expect far fewer eligible results than in demo mode when requirements are strict.

## Marketplace feed format

`GET <MARKETPLACE_FEED_URL>?category=laptop&q=<text>` with `Authorization: Bearer <key>`:

```json
{
  "products": [
    {
      "title": "Example Laptop 15",
      "brand": "Example",
      "category": "laptop",
      "seller": "Example Store",
      "price": 64990,
      "currency": "INR",
      "product_url": "https://store.example/item/1",
      "image_url": null,
      "rating": 4.3,
      "review_count": 120,
      "availability": "in_stock",
      "warranty_months": 12,
      "specs": {"ram": "16GB", "storage": "512GB", "gpu": "RTX 4050", "upgradeable_ram": true},
      "reviews": [{"external_id": "r1", "text": "Fast and quiet.", "rating": 5}]
    }
  ]
}
```

Only `title`, `category` and `seller` are required. Omit anything you do not know; do not send placeholders. Invalid records are skipped.

## Adding a provider

1. Subclass `ProductProvider`; raise `ProviderError(..., transient=True)` only for retryable failures.
2. Never put API keys in error messages or logs.
3. Respect the service's terms and rate limits.
4. Add it to `all_providers()` in `backend/app/providers/__init__.py`.
5. Add a mocked-transport test in `backend/tests/test_providers_and_workflow.py`.
