"""Preferences, watchlist, alerts and notifications. Everything is user-scoped."""
from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..agents.preference_agent import load_preferences, record_feedback, save_preferences
from ..config import Settings
from ..database import get_db
from ..models import Notification, Product, User, UserPreference, Watchlist
from ..schemas.api import AlertIn, FeedbackIn, Page, PreferencesIn, WatchlistIn
from ..services.pricing import current_listing, evaluate_watch, mode_of
from ..utils.security import get_current_user, limiter
from ..utils.time import iso
from .deps import settings_dep

router = APIRouter(prefix="/api")


def _preferences(db: Session, prefs: dict) -> dict:
    ids = prefs["liked_products"] + prefs["disliked_products"]
    titles = {p.id: p.title for p in db.scalars(select(Product).where(Product.id.in_(ids)))} if ids else {}
    return {**prefs, "product_titles": {str(k): v for k, v in titles.items()}}


@router.get("/preferences", tags=["preferences"])
def get_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _preferences(db, load_preferences(db, user.id))


@router.put("/preferences", tags=["preferences"])
def put_preferences(body: PreferencesIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    updates = body.model_dump(exclude_unset=True)
    nullable = {"budget_min", "budget_max"}
    updates = {k: v for k, v in updates.items() if v is not None or k in nullable}
    current = {**load_preferences(db, user.id), **updates}
    if current["budget_min"] and current["budget_max"] and current["budget_min"] > current["budget_max"]:
        raise HTTPException(422, "Minimum budget cannot exceed maximum budget")
    return _preferences(db, save_preferences(db, user.id, updates))


@router.delete("/preferences", status_code=204, tags=["preferences"])
def delete_preferences(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.execute(delete(UserPreference).where(UserPreference.user_id == user.id))
    db.commit()
    return Response(status_code=204)


@router.post("/preferences/feedback", tags=["preferences"])
def feedback(body: FeedbackIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if db.get(Product, body.product_id) is None:
        raise HTTPException(404, "Product not found")
    return _preferences(db, record_feedback(db, user.id, body.product_id, body.sentiment))


def _watch_dict(watch: Watchlist, settings: Settings) -> dict:
    listing = current_listing(watch.product, mode_of(settings))
    price = listing["price"] if listing else None
    change = None
    if price is not None and watch.baseline_price:
        change = round((price - watch.baseline_price) / watch.baseline_price * 100, 1)
    return {
        "id": watch.id, "product_id": watch.product_id, "title": watch.product.title,
        "brand": watch.product.brand, "category": watch.product.category,
        "target_price": watch.target_price, "percent_drop": watch.percent_drop,
        "baseline_price": watch.baseline_price, "current_price": price, "change_pct": change,
        "seller": listing["seller"] if listing else None,
        "observed_at": listing["retrieved_at"] if listing else None,
        "data_mode": listing["data_mode"] if listing else mode_of(settings),
        "alert_enabled": watch.alert_enabled, "last_checked_at": iso(watch.last_checked_at),
        "target_met": price is not None and watch.target_price is not None and price <= watch.target_price,
        "created_at": iso(watch.created_at),
    }


def _monitoring(settings: Settings) -> dict:
    if settings.demo_mode:
        note = ("Demo mode: no live price source is connected. Alerts are evaluated against recorded sample "
                "prices; use 'Simulate price drop' to demonstrate them.")
    elif settings.serpapi_api_key or settings.marketplace_feed_url:
        note = (f"Live providers are checked every {settings.price_check_interval_minutes} minutes while the "
                "API server is running.")
    else:
        note = "No live price provider is configured, so prices are not being monitored."
    return {"scheduler_enabled": settings.scheduler_enabled,
            "interval_minutes": settings.price_check_interval_minutes, "note": note}


def _owned_watch(db: Session, watchlist_id: int, user: User) -> Watchlist:
    watch = db.get(Watchlist, watchlist_id)
    if watch is None or watch.user_id != user.id:
        raise HTTPException(404, "Watchlist entry not found")
    return watch


@router.get("/watchlist", tags=["watchlist"])
def list_watchlist(user: User = Depends(get_current_user), db: Session = Depends(get_db),
                   settings: Settings = Depends(settings_dep)):
    rows = db.scalars(select(Watchlist).where(Watchlist.user_id == user.id).order_by(Watchlist.id.desc()))
    return {"items": [_watch_dict(w, settings) for w in rows], "monitoring": _monitoring(settings)}


@router.post("/watchlist", status_code=201, tags=["watchlist"])
def add_watch(body: WatchlistIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
              settings: Settings = Depends(settings_dep)):
    if db.get(Product, body.product_id) is None:
        raise HTTPException(404, "Product not found")
    watch = Watchlist(user_id=user.id, **body.model_dump())
    db.add(watch)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "This product is already on your watchlist") from None
    evaluate_watch(db, watch, settings)
    db.commit()
    return _watch_dict(watch, settings)


@router.delete("/watchlist/{watchlist_id}", status_code=204, tags=["watchlist"])
def remove_watch(watchlist_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(_owned_watch(db, watchlist_id, user))
    db.commit()
    return Response(status_code=204)


@router.put("/watchlist/{watchlist_id}/alert", tags=["watchlist"])
def set_alert(watchlist_id: int, body: AlertIn, user: User = Depends(get_current_user),
              db: Session = Depends(get_db), settings: Settings = Depends(settings_dep)):
    watch = _owned_watch(db, watchlist_id, user)
    watch.target_price, watch.percent_drop = body.target_price, body.percent_drop
    watch.alert_enabled, watch.last_notified_price = body.alert_enabled, None
    evaluate_watch(db, watch, settings)
    db.commit()
    return _watch_dict(watch, settings)


@router.post("/watchlist/check", tags=["watchlist"])
def check_now(user: User = Depends(get_current_user), db: Session = Depends(get_db),
              settings: Settings = Depends(settings_dep)):
    # Evaluate only this user's watches; no provider calls are made on demand.
    limiter.check(f"check:{user.id}", 6)
    rows = list(db.scalars(select(Watchlist).where(Watchlist.user_id == user.id)))
    sent = sum(evaluate_watch(db, w, settings) is not None for w in rows)
    db.commit()
    return {"watches_checked": len(rows), "notifications_created": sent}


@router.get("/notifications", response_model=Page, tags=["notifications"])
def notifications(limit: int = Query(30, ge=1, le=100), offset: int = Query(0, ge=0),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    where = Notification.user_id == user.id
    total = db.scalar(select(func.count()).select_from(Notification).where(where))
    rows = db.scalars(select(Notification).where(where).order_by(Notification.id.desc()).limit(limit).offset(offset))
    items = [{"id": n.id, "type": n.type, "message": n.message, "is_read": n.is_read,
              "created_at": iso(n.created_at)} for n in rows]
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.patch("/notifications/{notification_id}/read", tags=["notifications"])
def mark_read(notification_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = db.execute(update(Notification).where(
        Notification.id == notification_id, Notification.user_id == user.id).values(is_read=True))
    if not result.rowcount:
        raise HTTPException(404, "Notification not found")
    db.commit()
    return {"id": notification_id, "is_read": True}
