from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..agents.comparator import add_pros_cons, comparison_table, evaluate_candidate
from ..agents.review_agent import analyze_reviews
from ..agents.trust_agent import assess
from ..config import Settings
from ..database import get_db
from ..models import Product, ProductListing, Recommendation, ShoppingSearch, User, Watchlist
from ..schemas.api import Page, SimulateDropIn
from ..schemas.requirements import Requirements
from ..services.catalog import load_products, product_dict, review_dict
from ..services.pricing import current_listing, mode_of, price_history, simulate_price_drop
from ..utils.security import get_current_user
from ..utils.time import iso
from .deps import settings_dep

router = APIRouter(prefix="/api/products", tags=["products"])


def _get(db: Session, product_id: int, mode: str) -> Product:
    found = load_products(db, [product_id])
    if not found or not any(x.data_mode == mode for x in found[0].listings):
        raise HTTPException(404, "Product not found")
    return found[0]


def _analyse(product: Product, mode: str) -> dict:
    data = product_dict(product)
    data["listings"] = [x for x in data["listings"] if x["data_mode"] == mode]
    data["reviews"] = [review_dict(r) for r in product.reviews if r.data_mode == mode]
    candidate = evaluate_candidate(data, Requirements(category=product.category))
    candidate["review"] = analyze_reviews(candidate["reviews"], candidate["listings"])
    candidate["trust"] = assess(candidate)
    return candidate


def _latest_recommendation(db: Session, user: User, product_id: int, search_id: int | None = None):
    query = select(Recommendation).where(Recommendation.user_id == user.id, Recommendation.product_id == product_id)
    if search_id:
        query = query.where(Recommendation.shopping_search_id == search_id)
    return db.scalar(query.order_by(Recommendation.id.desc()).limit(1))


@router.get("", response_model=Page)
def list_products(category: str | None = None, q: str | None = Query(None, max_length=100),
                  limit: int = Query(24, ge=1, le=100), offset: int = Query(0, ge=0),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db),
                  settings: Settings = Depends(settings_dep)):
    mode = mode_of(settings)
    where = [Product.listings.any(ProductListing.data_mode == mode)]
    if category:
        where.append(Product.category == category)
    if q:
        where.append(Product.title.icontains(q, autoescape=True))
    total = db.scalar(select(func.count()).select_from(Product).where(*where))
    ids = list(db.scalars(select(Product.id).where(*where).order_by(Product.title).limit(limit).offset(offset)))
    items = []
    for p in load_products(db, ids):
        listing = current_listing(p, mode)
        items.append({"product_id": p.id, "title": p.title, "brand": p.brand, "category": p.category,
                      "specs": p.normalized_specs, "image_url": p.image_url, "best_listing": listing})
    return Page(items=items, total=total, limit=limit, offset=offset)


@router.get("/compare")
def compare(ids: str = Query(..., pattern=r"^\d+(,\d+){0,3}$"), search_id: int | None = None,
            user: User = Depends(get_current_user), db: Session = Depends(get_db),
            settings: Settings = Depends(settings_dep)):
    """Compare 2-4 products. Scores come from the given search when supplied."""
    wanted = list(dict.fromkeys(int(i) for i in ids.split(",")))
    if len(wanted) < 2:
        raise HTTPException(422, "Choose between 2 and 4 different products")
    mode = mode_of(settings)
    candidates = [_analyse(_get(db, i, mode), mode) for i in wanted]
    if len({c["category"] for c in candidates}) == 1:
        add_pros_cons(candidates, Requirements(category=candidates[0]["category"]))
    table = comparison_table(candidates)

    scores = {}
    if search_id:
        search = db.get(ShoppingSearch, search_id)
        if search and search.user_id == user.id:
            scores = {c["product_id"]: c["score"]["total"] for c in (search.results or {}).get("ranked", [])}
    products = []
    for c in candidates:
        score = scores.get(c["product_id"])
        if score is None and not search_id:
            rec = _latest_recommendation(db, user, c["product_id"])
            score = rec.score if rec else None
        products.append({"product_id": c["product_id"], "title": c["title"], "brand": c["brand"],
                         "category": c["category"], "score": score, "pros": c.get("pros", []),
                         "cons": c.get("cons", []), "price": c["price"]})
    if table["comparable"] and any(p["score"] is not None for p in products):
        values = [p["score"] for p in products]
        best = [i for i, v in enumerate(values) if v == max(values)] if None not in values else []
        table["rows"].append({"label": "Deal score", "values": values, "best": best})
    return {"products": products, **table}


@router.get("/{product_id}")
def detail(product_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db),
           settings: Settings = Depends(settings_dep)):
    mode = mode_of(settings)
    candidate = _analyse(_get(db, product_id, mode), mode)
    add_pros_cons([candidate], Requirements(category=candidate["category"]))
    candidate.pop("attributes", None)
    rec = _latest_recommendation(db, user, product_id)
    watch = db.scalar(select(Watchlist).where(Watchlist.user_id == user.id, Watchlist.product_id == product_id))
    recommendation = None
    if rec:
        search = db.get(ShoppingSearch, rec.shopping_search_id)
        recommendation = {"search_id": rec.shopping_search_id, "query": search.query, "score": rec.score,
                          "score_breakdown": rec.score_breakdown, "explanation": rec.explanation,
                          "created_at": iso(rec.created_at)}
    return {**candidate, "data_mode": mode, "recommendation": recommendation,
            "watchlist_id": watch.id if watch else None,
            "can_simulate": settings.demo_mode and settings.allow_demo_simulation}


@router.get("/{product_id}/price-history")
def history(product_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db),
            settings: Settings = Depends(settings_dep)):
    mode = mode_of(settings)
    return price_history(db, _get(db, product_id, mode), mode)


@router.post("/{product_id}/simulate-price-drop")
def simulate(product_id: int, body: SimulateDropIn, user: User = Depends(get_current_user),
             db: Session = Depends(get_db), settings: Settings = Depends(settings_dep)):
    if not (settings.demo_mode and settings.allow_demo_simulation):
        raise HTTPException(403, "Price simulation is only available in demo mode")
    new_price = simulate_price_drop(db, _get(db, product_id, "demo"), body.percent, settings)
    if new_price is None:
        raise HTTPException(409, "No in-stock demo listing to update")
    return {"product_id": product_id, "new_price": new_price, "simulated": True}
