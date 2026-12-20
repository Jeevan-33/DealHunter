"""Agent 6: explicit user preferences only. Nothing is inferred silently."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import UserPreference
from ..scoring.engine import preferred_matches
from ..schemas.requirements import Importance, Requirements

LIST_KEYS = ("preferred_brands", "excluded_brands", "preferred_sellers", "preferred_features")
DEFAULTS: dict = {
    **{k: [] for k in LIST_KEYS},
    "budget_min": None,
    "budget_max": None,
    "preferred_specs": {},
    "importance": Importance().model_dump(),
    "personalization_enabled": True,
    "notifications_enabled": True,
    "liked_products": [],
    "disliked_products": [],
}


def load_preferences(db: Session, user_id: int) -> dict:
    prefs = {k: (v.copy() if isinstance(v, (list, dict)) else v) for k, v in DEFAULTS.items()}
    rows = db.scalars(select(UserPreference).where(UserPreference.user_id == user_id))
    prefs.update({r.preference_key: r.preference_value for r in rows if r.preference_key in DEFAULTS})
    return prefs


def save_preferences(db: Session, user_id: int, updates: dict) -> dict:
    existing = {
        r.preference_key: r for r in db.scalars(select(UserPreference).where(UserPreference.user_id == user_id))
    }
    for key, value in updates.items():
        if key not in DEFAULTS:
            continue
        if key in existing:
            existing[key].preference_value = value
        else:
            db.add(UserPreference(user_id=user_id, preference_key=key, preference_value=value))
    db.commit()
    return load_preferences(db, user_id)


def record_feedback(db: Session, user_id: int, product_id: int, sentiment: str) -> dict:
    prefs = load_preferences(db, user_id)
    liked = [i for i in prefs["liked_products"] if i != product_id]
    disliked = [i for i in prefs["disliked_products"] if i != product_id]
    if sentiment == "like":
        liked.append(product_id)
    elif sentiment == "dislike":
        disliked.append(product_id)
    return save_preferences(db, user_id, {"liked_products": liked, "disliked_products": disliked})


def preference_score(candidate: dict, prefs: dict, req: Requirements) -> tuple[float | None, list[str]]:
    """Score against saved preferences and brands named in the query. None if nothing applies."""
    personal = prefs.get("personalization_enabled", True)
    saved = prefs if personal else {}
    signals: list[tuple[float, float, str]] = []  # (weight, 0..1, explanation)
    brand = (candidate["brand"] or "").lower()
    listing = candidate.get("best_listing") or {}

    brands = [b.lower() for b in [*req.preferred_brands, *saved.get("preferred_brands", [])]]
    if brands:
        hit = brand in brands
        signals.append((3, float(hit), "Preferred brand" if hit else "Not one of your preferred brands"))
    if brand and brand in [b.lower() for b in saved.get("excluded_brands", [])]:
        signals.append((5, 0.0, "Brand you chose to avoid"))
    if sellers := [s.lower() for s in saved.get("preferred_sellers", [])]:
        hit = (listing.get("seller") or "").lower() in sellers
        signals.append((1, float(hit), "Preferred seller" if hit else "Not a preferred seller"))
    wanted = dict(saved.get("preferred_specs") or {})
    wanted.update({f: True for f in saved.get("preferred_features", [])})
    for match in preferred_matches(candidate["category"], candidate["specs"], wanted):
        signals.append((2, float(bool(match["met"])), f"{'Has' if match['met'] else 'Lacks'} {match['name']}"))
    low, high = saved.get("budget_min"), saved.get("budget_max")
    if candidate["price"] and (low or high):
        inside = (not low or candidate["price"] >= low) and (not high or candidate["price"] <= high)
        signals.append((1, float(inside), "Within your usual price range" if inside else "Outside your usual price range"))
    if candidate["product_id"] in saved.get("liked_products", []):
        signals.append((4, 1.0, "You liked this product"))
    if candidate["product_id"] in saved.get("disliked_products", []):
        signals.append((8, 0.0, "You disliked this product"))

    if not signals:
        return None, []
    total = sum(w for w, _, _ in signals)
    return round(sum(w * v for w, v, _ in signals) / total * 100, 1), [text for _, _, text in signals]
