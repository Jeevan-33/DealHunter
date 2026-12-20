"""Structured shopping requirements produced by the Planner agent."""
from typing import Literal

from pydantic import BaseModel, Field, model_validator

Category = Literal["laptop", "smartphone", "headphones", "monitor"]


class Requirements(BaseModel):
    category: Category | None = None
    budget_min: float | None = Field(default=None, ge=0)
    budget_max: float | None = Field(default=None, ge=0)
    currency: str = "INR"
    allow_over_budget: bool = False
    # Live shop titles rarely state every spec; keep such products but flag them.
    allow_unverified: bool = False
    mandatory_specs: dict[str, float | bool | str] = Field(default_factory=dict)
    preferred_specs: dict[str, float | bool | str] = Field(default_factory=dict)
    excluded_features: list[str] = Field(default_factory=list)
    excluded_brands: list[str] = Field(default_factory=list)
    preferred_brands: list[str] = Field(default_factory=list)
    use_cases: list[str] = Field(default_factory=list)
    priorities: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def _budget_order(self):
        if self.budget_min and self.budget_max and self.budget_min > self.budget_max:
            raise ValueError("budget_min cannot be greater than budget_max")
        return self


class Importance(BaseModel):
    """User-adjustable multipliers applied to the scoring weights."""

    price: float = Field(default=1.0, ge=0, le=3)
    performance: float = Field(default=1.0, ge=0, le=3)
    reliability: float = Field(default=1.0, ge=0, le=3)


class ResearchPlan(BaseModel):
    requirements: Requirements
    steps: list[str] = Field(default_factory=list)
    needs_clarification: bool = False
    clarification_questions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    parser: str = "rules"  # "rules" or "rules+llm"
