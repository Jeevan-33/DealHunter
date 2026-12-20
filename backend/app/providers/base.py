"""Provider adapter interface. Providers report only what the source returned."""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from ..schemas.requirements import Requirements


class RawReview(BaseModel):
    external_id: str
    source: str
    text: str
    rating: float | None = Field(default=None, ge=0, le=5)
    data_mode: Literal["demo", "live"]


class HistoryPoint(BaseModel):
    price: float
    observed_at: datetime
    source: str


class RawListing(BaseModel):
    provider: str
    title: str
    category: str
    seller: str
    brand: str | None = None
    description: str | None = None
    specs: dict = Field(default_factory=dict)
    price: float | None = Field(default=None, ge=0)
    currency: str = "INR"
    product_url: str | None = None
    image_url: str | None = None
    rating: float | None = Field(default=None, ge=0, le=5)
    review_count: int | None = Field(default=None, ge=0)
    availability: str = "unknown"
    warranty_months: int | None = Field(default=None, ge=0)
    retrieved_at: datetime
    data_mode: Literal["demo", "live"]
    reviews: list[RawReview] = Field(default_factory=list)
    history: list[HistoryPoint] = Field(default_factory=list)


class ProviderError(Exception):
    def __init__(self, message: str, *, transient: bool = False):
        super().__init__(message)
        self.transient = transient


class ProductProvider(ABC):
    name: str = "base"
    data_mode: str = "live"

    @abstractmethod
    def is_configured(self) -> bool: ...

    @abstractmethod
    def search(self, requirements: Requirements) -> list[RawListing]:
        """Return listings for requirements.category. Raise ProviderError on failure."""
