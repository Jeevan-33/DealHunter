"""Typed shared state passed between LangGraph nodes."""
from typing import TypedDict

from ..providers.base import RawListing
from ..schemas.requirements import Importance, Requirements, ResearchPlan
from ..services.normalize import NormalizedProduct


class ShoppingState(TypedDict, total=False):
    search_id: int
    user_id: int
    query: str
    override: Requirements | None
    importance: Importance | None

    plan: ResearchPlan
    raw_listings: list[RawListing]
    normalized: list[NormalizedProduct]
    inconsistencies: dict[int, list[str]]
    product_ids: list[int]
    candidates: list[dict]
    preferences: dict
    decision: dict

    errors: list[str]
    status: str  # running | completed | needs_clarification | no_results | failed
    result: dict
