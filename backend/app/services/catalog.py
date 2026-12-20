"""Persist normalised products, listings, reviews and observed prices."""
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from ..models import PriceHistory, Product, ProductListing, Review
from ..utils.time import as_utc, iso
from .normalize import NormalizedProduct

MIN_UNCHANGED_INTERVAL = timedelta(hours=6)
MANUAL_SOURCE = "demo (manual price simulation)"


def _observe(db: Session, listing: ProductListing, price: float, observed_at: datetime, source: str) -> None:
    """Record a real observation; unchanged prices are throttled."""
    last = db.scalar(
        select(PriceHistory).where(PriceHistory.product_listing_id == listing.id)
        .order_by(PriceHistory.observed_at.desc(), PriceHistory.id.desc()).limit(1)
    )
    if last:
        age = as_utc(observed_at) - as_utc(last.observed_at)
        if age <= timedelta(0) or (last.observed_price == price and age < MIN_UNCHANGED_INTERVAL):
            return
    db.add(PriceHistory(product_listing_id=listing.id, observed_price=price, currency=listing.currency,
                        observed_at=observed_at, source=source))
    db.flush()


def upsert_products(db: Session, products: list[NormalizedProduct]) -> list[int]:
    ids = []
    for item in products:
        product = db.scalar(select(Product).where(Product.external_product_id == item.external_id))
        if product is None:
            product = Product(external_product_id=item.external_id, title=item.title, brand=item.brand,
                              category=item.category)
            db.add(product)
        product.description = item.description or product.description
        product.image_url = item.image_url or product.image_url
        product.normalized_specs = item.specs
        db.flush()

        for raw in item.listings:
            listing = db.scalar(select(ProductListing).where(
                ProductListing.product_id == product.id, ProductListing.provider == raw.provider,
                ProductListing.seller == raw.seller))
            is_new = listing is None
            if is_new:
                listing = ProductListing(product_id=product.id, provider=raw.provider, seller=raw.seller,
                                         retrieved_at=raw.retrieved_at, data_mode=raw.data_mode)
                db.add(listing)
            # A manually simulated demo price must survive later demo searches.
            simulated = not is_new and raw.data_mode == "demo" and db.scalar(
                select(PriceHistory.source).where(PriceHistory.product_listing_id == listing.id)
                .order_by(PriceHistory.observed_at.desc(), PriceHistory.id.desc()).limit(1)
            ) == MANUAL_SOURCE
            if not simulated:
                listing.price = raw.price
                listing.retrieved_at = raw.retrieved_at
            listing.currency = raw.currency
            listing.product_url = raw.product_url
            listing.rating = raw.rating
            listing.review_count = raw.review_count
            listing.availability = raw.availability
            listing.warranty_months = raw.warranty_months
            db.flush()
            if is_new:
                for point in raw.history:
                    db.add(PriceHistory(product_listing_id=listing.id, observed_price=point.price,
                                        currency=raw.currency, observed_at=point.observed_at, source=point.source))
                db.flush()
            if raw.price is not None and not simulated and not (is_new and raw.history):
                source = f"{raw.provider} ({'simulated' if raw.data_mode == 'demo' else 'observed'})"
                _observe(db, listing, raw.price, raw.retrieved_at, source)

        known = set(db.scalars(select(Review.external_id).where(Review.product_id == product.id)))
        for review in item.reviews:
            if review.external_id not in known:
                db.add(Review(product_id=product.id, external_id=review.external_id, source=review.source,
                              rating=review.rating, text=review.text, data_mode=review.data_mode))
        db.flush()
        ids.append(product.id)
    db.commit()
    return ids


def listing_dict(x: ProductListing) -> dict:
    return {
        "id": x.id, "provider": x.provider, "seller": x.seller, "price": x.price, "currency": x.currency,
        "product_url": x.product_url, "rating": x.rating, "review_count": x.review_count,
        "availability": x.availability, "warranty_months": x.warranty_months,
        "retrieved_at": iso(x.retrieved_at), "data_mode": x.data_mode,
    }


def product_dict(p: Product) -> dict:
    return {
        "product_id": p.id, "title": p.title, "brand": p.brand, "category": p.category,
        "description": p.description, "image_url": p.image_url, "specs": p.normalized_specs or {},
        "listings": [listing_dict(x) for x in sorted(p.listings, key=lambda x: (x.price is None, x.price))],
    }


def review_dict(r: Review) -> dict:
    return {"source": r.source, "rating": r.rating, "text": r.text, "data_mode": r.data_mode}


def load_products(db: Session, ids: list[int]) -> list[Product]:
    if not ids:
        return []
    rows = db.scalars(
        select(Product).where(Product.id.in_(ids))
        .options(selectinload(Product.listings), selectinload(Product.reviews))
    )
    by_id = {p.id: p for p in rows}
    return [by_id[i] for i in ids if i in by_id]
