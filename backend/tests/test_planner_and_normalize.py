import pytest

from app.agents.planner import make_plan, parse_budget, parse_requirements
from app.providers.base import RawListing
from app.services.normalize import normalize_and_deduplicate, normalize_specs, parse_capacity_gb
from app.utils.time import utcnow

from .conftest import LAPTOP_QUERY


def test_planner_extracts_example_request():
    req = parse_requirements(LAPTOP_QUERY)
    assert req.category == "laptop"
    assert req.budget_max == 75000
    assert req.mandatory_specs == {"ram_gb_min": 16, "dedicated_gpu": True}
    assert req.preferred_specs == {"good_battery": True, "upgradeable_ram": True}
    assert req.use_cases == ["AI/ML", "coding", "gaming"]
    assert {"performance", "upgradeability", "battery"} <= set(req.priorities)


@pytest.mark.parametrize("text,expected", [
    ("phone under 30k", (None, 30000)),
    ("laptop between ₹40,000 and ₹75,000", (40000, 75000)),
    ("budget of 1.5 lakh", (None, 150000)),
    ("headphones below Rs. 5000", (None, 5000)),
    ("laptop with at least 16GB RAM", (None, None)),
    ("phone with 5000mAh battery under 20000", (None, 20000)),
])
def test_budget_parsing(text, expected):
    assert parse_budget(text) == expected


def test_brands_and_exclusions():
    req = parse_requirements("laptop under 80000, prefer Novatek, avoid Vertex, no dedicated graphics")
    assert req.preferred_brands == ["Novatek"]
    assert req.excluded_brands == ["Vertex"]
    assert "dedicated_gpu" in req.excluded_features and "dedicated_gpu" not in req.mandatory_specs


def test_missing_category_asks_for_clarification():
    plan = make_plan("I want something nice under 20000")
    assert plan.needs_clarification and plan.clarification_questions


@pytest.mark.parametrize("value,gb", [("16 GB DDR5", 16), ("1TB SSD", 1024), ("16384 MB", 16), (512, 512)])
def test_capacity_normalization(value, gb):
    assert parse_capacity_gb(value) == gb


def test_spec_normalization_never_guesses():
    specs = normalize_specs("laptop", {"memory": "16GB", "gpu": "NVIDIA RTX 4060 8GB", "warranty": "2 years",
                                       "upgradeable_ram": "unknown"})
    assert specs == {"ram_gb": 16, "gpu": "NVIDIA RTX 4060 8GB", "warranty_months": 24, "dedicated_gpu": True}
    assert "dedicated_gpu" not in normalize_specs("laptop", {"ram": "8GB"})


def _listing(title, seller, price, ram="16GB", provider="demo"):
    return RawListing(provider=provider, title=title, brand="Kestrel", category="laptop", seller=seller,
                      price=price, specs={"ram": ram, "storage": "512GB"}, retrieved_at=utcnow(), data_mode="demo")


def test_deduplication_merges_same_configuration_only():
    products = normalize_and_deduplicate([
        _listing("Kestrel Forge 15", "A", 74000),
        _listing("KESTREL Forge 15 Gaming Laptop 16 GB 512 GB SSD", "B", 73000),
        _listing("Kestrel Forge 15", "A", 72000),            # same seller again: keep the cheaper
        _listing("Kestrel Forge 15", "A", 60000, ram="8GB"),  # different configuration
        _listing("Kestrel Forge 15 Max", "A", 90000),         # different model
    ])
    assert len(products) == 3
    merged = products[0]
    assert sorted((x.seller, x.price) for x in merged.listings) == [("A", 72000), ("B", 73000)]
