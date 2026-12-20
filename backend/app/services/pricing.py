"""Price intelligence: observations, alert conditions and notifications."""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..agents.comparator import best_listing
from ..agents.preference_agent import load_preferences
from ..config import Settings
from ..models import Notification, PriceHistory, Product, ProductListing, Watchlist
from ..providers import ProductProvider, ProviderError, active_providers
from ..schemas.requirements import Requirements
from ..utils.time import iso, utcnow
from .catalog import MANUAL_SOURCE, listing_dict, upsert_products
from .normalize import normalize_and_deduplicate

log = logging.getLogger(__name__)


def mode_of(settings: Settings) -> str:
    return "demo" if settings.demo_mode else "live"


def current_listing(product: Product, mode: str) -> dict | None:
    return best_listing([listing_dict(x) for x in product.listings if x.data_mode == mode])


def alert_reasons(price: float, target: float | None, percent_drop: float | None,
                  baseline: float | None) -> list[str]:
    """Pure alert-condition check."""
    reasons = []
    if target is not None and price <= target:
        reasons.append(f"reached your target of {target:,.0f}")
    if percent_drop and baseline and price <= baseline * (1 - percent_drop / 100) + 1e-9:
        reasons.append(f"dropped {(baseline - price) / baseline:.1%} since you started watching")
    return reasons


def evaluate_watch(db: Session, watch: Watchlist, settings: Settings) -> Notification | None:
    listing = current_listing(watch.product, mode_of(settings))
    watch.last_checked_at = utcnow()
    if listing is None:
        return None
    price = listing["price"]
    if watch.baseline_price is None:
        watch.baseline_price = price
    reasons = alert_reasons(price, watch.target_price, watch.percent_drop, watch.baseline_price)
    if not reasons:
        watch.last_notified_price = None  # re-arm for the next drop
        return None
    if not watch.alert_enabled or not load_preferences(db, watch.user_id)["notifications_enabled"]:
        return None
    if watch.last_notified_price is not None and price >= watch.last_notified_price:
        return None
    label = "[DEMO] " if listing["data_mode"] == "demo" else ""
    note = Notification(
        user_id=watch.user_id, type="price_alert",
        message=f"{label}{watch.product.title} is {price:,.0f} {listing['currency']} at {listing['seller']}: "
                + " and ".join(reasons) + ".",
    )
    db.add(note)
    watch.last_notified_price = price
    return note


def refresh_live_prices(db: Session, settings: Settings, providers: list[ProductProvider]) -> int:
    """Query live providers once per watched category; store only watched products."""
    watched = list(db.scalars(select(Product).join(Watchlist, Watchlist.product_id == Product.id).distinct()))
    updated = 0
    for category in {p.category for p in watched}:
        wanted = {p.external_product_id for p in watched if p.category == category}
        listings = []
        for provider in providers:
            try:
                listings.extend(provider.search(Requirements(category=category)))
            except ProviderError as exc:
                log.warning("Price refresh: %s failed: %s", provider.name, exc)
        matches = [n for n in normalize_and_deduplicate(listings) if n.external_id in wanted]
        updated += len(upsert_products(db, matches))
    return updated


def run_price_check(db: Session, settings: Settings, providers: list[ProductProvider] | None = None) -> dict:
    if providers is None:
        providers = active_providers(settings)
    refreshed = 0
    if not settings.demo_mode and providers:
        refreshed = refresh_live_prices(db, settings, providers)
    watches = list(db.scalars(select(Watchlist)))
    sent = sum(evaluate_watch(db, w, settings) is not None for w in watches)
    db.commit()
    return {"watches_checked": len(watches), "products_refreshed": refreshed, "notifications_created": sent}


def simulate_price_drop(db: Session, product: Product, percent: float, settings: Settings) -> float | None:
    """Demo-only: lower the cheapest sample listing so alerts can be demonstrated."""
    chosen = current_listing(product, "demo")
    if chosen is None:
        return None
    listing = db.get(ProductListing, chosen["id"])
    new_price = float(round(listing.price * (1 - percent / 100) / 10) * 10)
    listing.price, listing.retrieved_at = new_price, utcnow()
    db.add(PriceHistory(product_listing_id=listing.id, observed_price=new_price, currency=listing.currency,
                        observed_at=utcnow(), source=MANUAL_SOURCE))
    db.flush()
    for watch in db.scalars(select(Watchlist).where(Watchlist.product_id == product.id)):
        evaluate_watch(db, watch, settings)
    db.commit()
    return new_price


def price_history(db: Session, product: Product, mode: str) -> dict:
    listings = {x.id: x for x in product.listings if x.data_mode == mode}
    rows = db.scalars(
        select(PriceHistory).where(PriceHistory.product_listing_id.in_(listings))
        .order_by(PriceHistory.observed_at, PriceHistory.id)
    ) if listings else []
    points = [{"listing_id": r.product_listing_id, "seller": listings[r.product_listing_id].seller,
               "price": r.observed_price, "currency": r.currency, "observed_at": iso(r.observed_at),
               "source": r.source} for r in rows]
    current = current_listing(product, mode)
    prices = [p["price"] for p in points]
    stats = None
    if points and current:
        stats = {
            "current": current["price"], "lowest_recorded": min(prices), "highest_recorded": max(prices),
            "change_from_first_pct": round(
                (current["price"] - points[0]["price"]) / points[0]["price"] * 100, 1),
            "observations": len(points),
        }
    return {"product_id": product.id, "data_mode": mode, "points": points, "stats": stats,
            "last_updated": points[-1]["observed_at"] if points else None,
            "simulated": mode == "demo"}
