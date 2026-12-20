"""Agent 5: heuristic evidence-quality assessment of a listing."""
from datetime import datetime

from ..utils.time import as_utc, utcnow

DISCLAIMER = "Heuristic evidence score. It is not a verification of authenticity or seller legitimacy."


def assess(candidate: dict) -> dict:
    listing = candidate.get("best_listing")
    indicators, evidence, missing, warnings = [], [], [], []
    score = 0.0

    def indicator(name: str, status: str, detail: str):
        indicators.append({"name": name, "status": status, "detail": detail})

    if listing and listing["seller"]:
        score += 20
        indicator("Seller identity", "ok", f"Listed by {listing['seller']}")
        evidence.append(f"Seller name from {listing['provider']}")
    else:
        indicator("Seller identity", "missing", "No usable seller listing")
        missing.append("Seller")

    if listing and listing["warranty_months"]:
        score += 20
        indicator("Warranty", "ok", f"{listing['warranty_months']} months stated")
        evidence.append("Warranty term stated in the listing")
    else:
        indicator("Warranty", "missing", "No warranty information")
        missing.append("Warranty")
        warnings.append("Confirm warranty terms with the seller before buying.")

    if listing:
        age = max(0, (utcnow() - as_utc(datetime.fromisoformat(listing["retrieved_at"]))).days)
        score += 25 if age <= 2 else 15 if age <= 7 else 5
        indicator("Price freshness", "ok" if age <= 2 else "warn", f"Price observed {age} day(s) ago")
        evidence.append(f"Price timestamp {listing['retrieved_at'][:10]}")
        if age > 7:
            warnings.append("The price may be out of date.")

    coverage = candidate.get("spec_coverage") or 0
    score += 20 * coverage
    indicator("Specification completeness", "ok" if coverage >= 0.95 else "warn",
              f"{coverage:.0%} of scored attributes are stated")
    missing.extend(candidate.get("missing_specs", []))

    review = candidate.get("review") or {}
    if review.get("sufficient"):
        score += 15
        indicator("Review evidence", "ok", f"{review['source_data']['reviews_analyzed']} review texts analysed")
    elif (review.get("source_data") or {}).get("rating") is not None:
        score += 7
        indicator("Review evidence", "warn", "Aggregate rating only")
    else:
        indicator("Review evidence", "missing", "Insufficient review evidence")
        missing.append("Reviews")

    for note in candidate.get("inconsistencies", []):
        score -= 10
        warnings.append(note)
    prices = [x["price"] for x in candidate["listings"] if x["price"]]
    if len(prices) > 1 and (max(prices) - min(prices)) / min(prices) > 0.15:
        score -= 10
        warnings.append("Large price spread between sellers; check that the configurations match.")
    if listing and listing["data_mode"] == "demo":
        warnings.append("Demo data: this product, price and seller are fictional samples.")

    return {
        "score": round(max(0.0, min(100.0, score)), 1),
        "indicators": indicators,
        "evidence": evidence,
        "missing": list(dict.fromkeys(missing)),
        "warnings": warnings,
        "disclaimer": DISCLAIMER,
    }
