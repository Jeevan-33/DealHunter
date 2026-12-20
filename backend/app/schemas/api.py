from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .requirements import Importance, Requirements


class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)

    @field_validator("password")
    @classmethod
    def _strength(cls, value: str) -> str:
        if len(value.encode()) > 72:
            raise ValueError("Password is too long (max 72 bytes)")
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain letters and numbers")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ParseIn(BaseModel):
    query: str = Field(min_length=3, max_length=1000)


class SearchIn(ParseIn):
    requirements: Requirements | None = None
    importance: Importance | None = None


class SearchCreated(BaseModel):
    search_id: int
    status: str


class SearchOut(BaseModel):
    id: int
    query: str
    status: str
    parsed_requirements: dict | None
    results: dict | None
    error: str | None
    created_at: str


class SearchSummary(BaseModel):
    id: int
    query: str
    status: str
    created_at: str
    top_title: str | None = None
    top_score: float | None = None


class Page(BaseModel):
    items: list[Any]
    total: int
    limit: int
    offset: int


class PreferencesIn(BaseModel):
    preferred_brands: list[str] | None = Field(default=None, max_length=30)
    excluded_brands: list[str] | None = Field(default=None, max_length=30)
    preferred_sellers: list[str] | None = Field(default=None, max_length=30)
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    preferred_specs: dict[str, float | bool | str] | None = None
    preferred_features: list[str] | None = Field(default=None, max_length=30)
    importance: Importance | None = None
    personalization_enabled: bool | None = None
    notifications_enabled: bool | None = None


class FeedbackIn(BaseModel):
    product_id: int
    sentiment: Literal["like", "dislike", "clear"]


class WatchlistIn(BaseModel):
    product_id: int
    target_price: float | None = Field(default=None, gt=0)
    percent_drop: float | None = Field(default=None, gt=0, lt=100)
    alert_enabled: bool = True


class AlertIn(BaseModel):
    target_price: float | None = Field(default=None, gt=0)
    percent_drop: float | None = Field(default=None, gt=0, lt=100)
    alert_enabled: bool = True


class SimulateDropIn(BaseModel):
    percent: float = Field(default=10, gt=0, le=50)
