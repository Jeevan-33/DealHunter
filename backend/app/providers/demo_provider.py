"""Offline sample data. Fictional brands, sample prices, simulated history."""
import json
from datetime import timedelta
from pathlib import Path

from ..schemas.requirements import Requirements
from ..utils.time import utcnow
from .base import HistoryPoint, ProductProvider, ProviderError, RawListing, RawReview

DEMO_SOURCE = "demo-dataset (simulated)"


class DemoProductProvider(ProductProvider):
    name = "demo"
    data_mode = "demo"

    def __init__(self, data_path: str):
        self.data_path = Path(data_path)

    def is_configured(self) -> bool:
        return self.data_path.exists()

    def search(self, requirements: Requirements) -> list[RawListing]:
        try:
            payload = json.loads(self.data_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProviderError(f"Demo dataset unreadable: {exc}") from exc

        now = utcnow()
        results: list[RawListing] = []
        for product in payload["products"]:
            if requirements.category and product["category"] != requirements.category:
                continue
            reviews = [
                RawReview(
                    external_id=f"{product['id']}-r{i}", source="Demonstration review", data_mode="demo", **review
                )
                for i, review in enumerate(product.get("reviews", []))
            ]
            for listing in product["listings"]:
                retrieved = now - timedelta(days=listing.get("age_days", 0))
                history = [
                    HistoryPoint(price=price, observed_at=retrieved - timedelta(days=days), source=DEMO_SOURCE)
                    for days, price in listing.get("history", [])
                ]
                results.append(
                    RawListing(
                        provider=self.name,
                        title=listing.get("title") or product["title"],
                        brand=product["brand"],
                        category=product["category"],
                        description=product.get("description"),
                        specs=listing.get("specs") or product["specs"],
                        seller=listing["seller"],
                        price=listing.get("price"),
                        rating=listing.get("rating"),
                        review_count=listing.get("review_count"),
                        availability=listing.get("availability", "in_stock"),
                        warranty_months=listing.get("warranty_months"),
                        retrieved_at=retrieved,
                        data_mode="demo",
                        reviews=reviews,
                        history=history,
                    )
                )
        return results
