from app.agents.comparator import add_pros_cons, comparison_table, evaluate_candidate
from app.agents.decision_agent import _numbers, decide
from app.agents.review_agent import INSUFFICIENT, analyze_reviews
from app.agents.trust_agent import assess
from app.schemas.requirements import Importance, Requirements
from app.scoring.engine import check_constraints, combine, performance_index
from app.utils.time import utcnow

REQ = Requirements(category="laptop", budget_max=75000, mandatory_specs={"ram_gb_min": 16, "dedicated_gpu": True})
FULL = {"processor": "Ryzen 7 7840HS", "ram_gb": 16, "storage_gb": 512, "gpu": "RTX 4060", "dedicated_gpu": True,
        "upgradeable_ram": True, "battery_hours": 7, "refresh_hz": 144, "weight_kg": 2.2}


def candidate(pid=1, price=70000, specs=FULL, brand="Kestrel", rating=4.4, count=500, req=REQ):
    listing = {"id": pid, "provider": "demo", "seller": "DemoMart", "price": price, "currency": "INR",
               "rating": rating, "review_count": count, "availability": "in_stock", "warranty_months": 12,
               "retrieved_at": utcnow().isoformat(), "data_mode": "demo", "product_url": None}
    c = evaluate_candidate({"product_id": pid, "title": f"P{pid}", "brand": brand, "category": "laptop",
                            "specs": specs, "listings": [listing], "reviews": []}, req)
    c["review"] = analyze_reviews([], c["listings"])
    c["trust"] = assess(c)
    c["preference_score"] = None
    return c


def run(*cands, req=REQ):
    cands = list(cands)
    add_pros_cons(cands, req)
    return decide(cands, req, Importance(), None)


def test_budget_filtering_and_exception_flag():
    result = run(candidate(1, 70000), candidate(2, 80000))
    assert [c["product_id"] for c in result["ranked"]] == [1]
    assert result["rejected"][0]["product_id"] == 2
    allowed = REQ.model_copy(update={"allow_over_budget": True})
    assert len(run(candidate(1, 70000, req=allowed), candidate(2, 80000, req=allowed), req=allowed)["ranked"]) == 2


def test_missing_mandatory_spec_is_never_treated_as_satisfied():
    specs = {k: v for k, v in FULL.items() if k != "dedicated_gpu"}
    checks = check_constraints("laptop", specs, 70000, "Kestrel", "x", REQ)
    assert next(c for c in checks if c["name"] == "Dedicated GPU")["status"] == "unverified"
    result = run(candidate(1, specs=specs))
    assert result["ranked"] == [] and "unverified" in result["rejected"][0]["reasons"][0]


def test_missing_price_is_ineligible():
    assert run(candidate(1, price=None))["ranked"] == []


def test_weighted_total_is_deterministic():
    components = {"spec_match": 92, "value": 88, "preference": 85, "review": 80, "reliability": 90}
    result = combine("laptop", components, Importance(), 1.0)
    assert abs(result["total"] - 87.95) <= 0.051  # 92*.35 + 88*.25 + 85*.15 + 80*.15 + 90*.10
    assert result["confidence"] == "high"
    assert combine("laptop", components, Importance(), 1.0) == result


def test_importance_changes_weights():
    components = {"spec_match": 90, "value": 40, "preference": None, "review": 70, "reliability": 70}
    price = combine("laptop", components, Importance(price=3), 1.0, use_preference=False)
    performance = combine("laptop", components, Importance(performance=3), 1.0, use_preference=False)
    assert performance["total"] > price["total"]
    assert abs(sum(p["weight"] for p in price["components"].values()) - 1) < 1e-3


def test_missing_evidence_is_penalised_and_lowers_confidence():
    known = combine("laptop", {"spec_match": 80, "value": 70, "review": 80, "reliability": 80}, Importance(), 1.0)
    unknown = combine("laptop", {"spec_match": 80, "value": 70, "review": None, "reliability": None}, Importance(), 0.5)
    assert unknown["total"] < known["total"]
    assert unknown["confidence"] == "low"
    assert unknown["components"]["review"] == {**unknown["components"]["review"], "available": False, "score": 35.0}


def test_sparse_listing_cannot_outscore_documented_one():
    assert performance_index("laptop", {"gpu": "RTX 4060"})[0] < performance_index("laptop", FULL)[0]


def test_ranking_and_badges():
    better = {**FULL, "gpu": "RTX 4070", "ram_gb": 32}
    result = run(candidate(1, 74000, better), candidate(2, 60000, {**FULL, "gpu": "RTX 3050"}))
    ranked = {c["product_id"]: c for c in result["ranked"]}
    assert "Best Performance" in ranked[1]["badges"] and "Best Budget" in ranked[2]["badges"]
    assert result["ranked"][0]["badges"][0] == "Best Overall"
    totals = [c["score"]["total"] for c in result["ranked"]]
    assert totals == sorted(totals, reverse=True)
    assert result["head_to_head"]["reasons"] and result["verification"]["passed"]


def test_stretch_option_is_reported_but_not_recommended():
    better = {**FULL, "gpu": "RTX 4070", "ram_gb": 32}
    result = run(candidate(1, 72000), candidate(2, 80000, better))
    assert [c["product_id"] for c in result["ranked"]] == [1]
    assert result["stretch_options"][0]["over_budget"] is True


def test_review_evidence():
    none = analyze_reviews([], [])
    assert none["message"] == INSUFFICIENT and none["score"] is None and none["source_data"]["review_count"] is None
    texts = ["Battery drains quickly.", "Poor battery life.", "Great performance."]
    result = analyze_reviews([{"text": t, "rating": 3, "data_mode": "demo"} for t in texts], [])
    assert result["sufficient"]
    assert result["interpretation"]["reliability_concerns"] == ["Battery life complaints appear 2 times"]


def test_comparison_highlights_only_valid_comparisons():
    a, b = candidate(1, 70000), candidate(2, 72000, {k: v for k, v in FULL.items() if k != "storage_gb"})
    rows = {r["label"]: r for r in comparison_table([a, b])["rows"]}
    assert rows["Price"]["best"] == [0]
    assert rows["Storage"]["values"][1] is None and rows["Storage"]["best"] == []
    other = {**a, "category": "monitor"}
    assert comparison_table([a, other])["comparable"] is False


def test_llm_number_guard():
    assert _numbers("costs 73,990 with 16 GB") == {"73990", "16"}
    assert not _numbers("lasts 12 hours") <= _numbers('{"price": 73990}')
