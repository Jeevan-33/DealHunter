"""Price comparison across online stores for one product, by name or photo."""
import base64
import binascii

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from ..config import Settings
from ..models import User
from ..providers import ProviderError, all_providers
from ..providers.relevance import is_relevant, match_score
from ..utils.security import get_current_user, limiter
from ..utils.time import iso, utcnow
from ..workflows.shopping_graph import ShoppingWorkflow
from .deps import settings_dep, workflow_dep

router = APIRouter(prefix="/api/compare", tags=["price compare"])
MAX_IMAGE_BYTES = 5 * 1024 * 1024
CLOSE_MATCH = 0.7


class ImageIn(BaseModel):
    image: str = Field(min_length=100, max_length=MAX_IMAGE_BYTES * 4 // 3 + 4)


class PriceQueryIn(BaseModel):
    query: str = Field(min_length=2, max_length=200)


def _shops(settings: Settings) -> list:
    return [p for p in all_providers(settings) if hasattr(p, "shop") and p.is_configured()]


@router.get("/status")
def status(user: User = Depends(get_current_user), settings: Settings = Depends(settings_dep),
           workflow: ShoppingWorkflow = Depends(workflow_dep)):
    return {"search_ready": bool(_shops(settings)), "vision_ready": workflow.llm.vision_available(),
            "vision_model": settings.ollama_vision_model}


@router.post("/identify")
def identify(body: ImageIn, user: User = Depends(get_current_user), settings: Settings = Depends(settings_dep),
             workflow: ShoppingWorkflow = Depends(workflow_dep)):
    """The photo goes only to the local Ollama server and is not stored."""
    limiter.check(f"search:{user.id}", settings.search_rate_limit_per_minute)
    try:
        raw = base64.b64decode(body.image, validate=True)
    except binascii.Error:
        raise HTTPException(422, "The image could not be read") from None
    if not raw.startswith((b"\xff\xd8\xff", b"\x89PNG", b"RIFF")):
        raise HTTPException(422, "Upload a JPEG, PNG or WebP image")
    if not workflow.llm.vision_available():
        raise HTTPException(503, f"Photo search needs a local vision model. Run: ollama pull {settings.ollama_vision_model}")
    query = workflow.llm.identify_product(body.image)
    if not query:
        raise HTTPException(502, "Could not identify the product. Type its name instead.")
    return {"query": query}


@router.post("/prices")
def prices(body: PriceQueryIn, user: User = Depends(get_current_user), settings: Settings = Depends(settings_dep)):
    limiter.check(f"search:{user.id}", settings.search_rate_limit_per_minute)
    shops = _shops(settings)
    if not shops:
        raise HTTPException(503, "Live price search needs an API key: set SERPER_API_KEY or SERPAPI_API_KEY in backend/.env")
    found, errors = [], []
    for shop in shops:
        try:
            found.extend(shop.shop(body.query))
        except ProviderError as exc:
            errors.append(f"{shop.name}: {exc}")
    if errors and not found:
        raise HTTPException(502, "; ".join(errors))

    close, similar, seen = [], [], set()
    for offer in found:
        title, seller, price = offer["title"], offer["seller"], offer["price"]
        if not title or not seller or not price or not is_relevant(title, price, None, body.query, seller):
            continue
        key = (seller.lower(), title.lower(), price)
        if key in seen:
            continue
        seen.add(key)
        url = offer["url"] if str(offer["url"]).startswith(("https://", "http://")) else None
        share, numbered = match_score(body.query, title)
        (close if numbered and share >= CLOSE_MATCH else similar).append({**offer, "url": url, "match": round(share, 2)})
    close.sort(key=lambda o: o["price"])
    similar.sort(key=lambda o: (-o["match"], o["price"]))
    return {"query": body.query, "close": close[:40], "similar": similar[:20], "errors": errors,
            "currency": "INR", "retrieved_at": iso(utcnow())}
