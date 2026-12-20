"""Deterministic scoring and hard-constraint checks. No LLM is involved here."""
from statistics import median

from ..schemas.requirements import Importance, Requirements
from ..services.normalize import SPEC_SCHEMAS
from .config import (
    BASE_WEIGHTS,
    CATEGORY_WEIGHTS,
    EMPHASIS,
    MISSING_EVIDENCE_SCORE,
    PROFILES,
    SOFT_PREFERENCES,
)

OVER_BUDGET_TOLERANCE = 0.10


def _clamp(value: float) -> float:
    return round(max(0.0, min(100.0, value)), 1)


def attribute_scores(category: str, specs: dict) -> dict[str, float | None]:
    return {name: scorer(specs.get(key)) for name, (key, _, scorer) in PROFILES.get(category, {}).items()}


def performance_index(
    category: str, specs: dict, emphasis: list[str] | None = None
) -> tuple[float | None, float]:
    """Return (0-100 index or None, fraction of weighted attributes that are known).

    Unknown attributes contribute zero but stay in the denominator, so a sparse
    listing can never outrank a fully documented equivalent.
    """
    scores = attribute_scores(category, specs)
    total = known = achieved = 0.0
    for name, (_, weight, _) in PROFILES.get(category, {}).items():
        for tag in emphasis or []:
            weight *= EMPHASIS.get(tag, {}).get(name, 1.0)
        total += weight
        if scores[name] is not None:
            known += weight
            achieved += weight * scores[name]
    if not total or not known:
        return None, 0.0
    return _clamp(achieved / total), round(known / total, 3)


def _label(category: str, key: str) -> str:
    return SPEC_SCHEMAS.get(category, {}).get(key, (key.replace("_", " ").capitalize(), ""))[0]


def _check(name: str, required: str, actual: object, passed: bool | None) -> dict:
    status = "unverified" if passed is None else ("pass" if passed else "fail")
    return {"name": name, "required": required, "actual": "not stated" if actual is None else actual,
            "status": status}


def check_constraints(
    category: str, specs: dict, price: float | None, brand: str | None, title: str, req: Requirements
) -> list[dict]:
    """Hard requirements. 'unverified' is never treated as a pass."""
    checks: list[dict] = []
    if req.budget_max is not None:
        limit = req.budget_max * (1 + OVER_BUDGET_TOLERANCE) if req.allow_over_budget else req.budget_max
        checks.append(_check("Maximum budget", f"<= {limit:,.0f}", price, None if price is None else price <= limit))
    if req.budget_min is not None:
        checks.append(_check("Minimum budget", f">= {req.budget_min:,.0f}", price,
                             None if price is None else price >= req.budget_min))

    for key, wanted in req.mandatory_specs.items():
        if key.endswith(("_min", "_max")):
            base, bound = key[:-4], key[-3:]
            actual = specs.get(base)
            passed = None
            if isinstance(actual, (int, float)):
                passed = actual >= float(wanted) if bound == "min" else actual <= float(wanted)
            symbol = ">=" if bound == "min" else "<="
            checks.append(_check(_label(category, base), f"{symbol} {wanted:g}", actual, passed))
        elif isinstance(wanted, bool):
            actual = specs.get(key)
            shown = None if actual is None else ("yes" if actual else "no")
            checks.append(_check(_label(category, key), "yes" if wanted else "no", shown,
                                 None if actual is None else bool(actual) == wanted))
        else:
            actual = specs.get(key)
            passed = None if actual is None else str(wanted).lower() in str(actual).lower()
            checks.append(_check(_label(category, key), str(wanted), actual, passed))

    if req.excluded_brands:
        excluded = {b.lower() for b in req.excluded_brands}
        passed = None if brand is None else brand.lower() not in excluded
        checks.append(_check("Excluded brands", "not " + ", ".join(req.excluded_brands), brand, passed))
    for feature in req.excluded_features:
        if feature in specs and isinstance(specs[feature], bool):
            passed = not specs[feature]
        else:
            passed = feature.replace("_", " ").lower() not in title.lower()
        checks.append(_check(f"Excluded: {feature.replace('_', ' ')}", "absent", "absent" if passed else "present", passed))
    return checks


def is_eligible(checks: list[dict], allow_unverified: bool = False) -> bool:
    accepted = ("pass", "unverified") if allow_unverified else ("pass",)
    return all(c["status"] in accepted for c in checks)


def preferred_matches(category: str, specs: dict, preferred: dict) -> list[dict]:
    attrs = attribute_scores(category, specs)
    results = []
    for key, wanted in preferred.items():
        if wanted is False:
            continue
        met: bool | None = None
        if key in SOFT_PREFERENCES:
            names, threshold = SOFT_PREFERENCES[key]
            values = [attrs[n] for n in names if attrs.get(n) is not None]
            if values:
                met = sum(values) / len(values) >= threshold
        elif key.endswith("_min") and isinstance(specs.get(key[:-4]), (int, float)):
            met = specs[key[:-4]] >= float(wanted)
        elif key in specs:
            met = bool(specs[key]) if wanted is True else str(wanted).lower() in str(specs[key]).lower()
        results.append({"name": key.replace("_", " "), "met": met})
    return results


def spec_match_score(performance: float | None, preferred: list[dict]) -> float | None:
    if performance is None:
        return None
    if not preferred:
        return performance
    met = sum(1 for p in preferred if p["met"]) / len(preferred)
    return _clamp(0.65 * performance + 0.35 * met * 100)


def value_score(
    performance: float | None, price: float | None, pool: list[tuple[float, float]], budget_max: float | None
) -> float | None:
    """Performance per currency unit relative to the median of the category pool."""
    ratios = [perf / cost for perf, cost in pool if perf and cost]
    if performance is None or not price or not ratios:
        return None
    ratio_score = min(100.0, 65.0 * (performance / price) / median(ratios))
    if not budget_max:
        return _clamp(ratio_score)
    headroom = min(100.0, max(0.0, 50.0 + 125.0 * (budget_max - price) / budget_max))
    return _clamp(0.7 * ratio_score + 0.3 * headroom)


def effective_weights(category: str, importance: Importance, use_preference: bool = True) -> dict[str, float]:
    weights = {**BASE_WEIGHTS, **CATEGORY_WEIGHTS.get(category, {})}
    if not use_preference:
        weights["preference"] = 0.0  # redistributed across the evidence-based components
    weights["spec_match"] *= importance.performance
    weights["value"] *= importance.price
    weights["reliability"] *= importance.reliability
    weights["review"] *= (1 + importance.reliability) / 2
    total = sum(weights.values())
    return {k: v / total for k, v in weights.items()}


def combine(
    category: str, components: dict[str, float | None], importance: Importance, spec_coverage: float,
    use_preference: bool = True,
) -> dict:
    weights = effective_weights(category, importance, use_preference)
    breakdown, total, evidenced = {}, 0.0, 0.0
    for name, weight in weights.items():
        score = components.get(name)
        available = score is not None
        # A product no preference speaks about is neutral, not penalised.
        used = score if available else (50.0 if name == "preference" else MISSING_EVIDENCE_SCORE)
        total += weight * used
        # Having no saved preferences is not a gap in evidence about the product.
        evidenced += weight if (available or name == "preference") else 0
        breakdown[name] = {"score": round(used, 1), "weight": round(weight, 4), "available": available,
                           "contribution": round(weight * used, 2)}
    certainty = evidenced * (0.5 + 0.5 * spec_coverage)
    confidence = "high" if certainty >= 0.88 else "medium" if certainty >= 0.68 else "low"
    return {"total": round(total, 1), "components": breakdown, "confidence": confidence,
            "confidence_value": round(certainty, 2)}
