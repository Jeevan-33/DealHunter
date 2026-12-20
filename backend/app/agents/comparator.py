"""Agent 3: constraint checks, category-aware comparison, pros and cons."""
from ..schemas.requirements import Requirements
from ..scoring.engine import attribute_scores, check_constraints, is_eligible, performance_index, preferred_matches
from ..services.normalize import SPEC_SCHEMAS

_ATTR_TEXT = {
    "gpu": ("Strong graphics", "Weak graphics"),
    "processor": ("Fast processor", "Modest processor"),
    "ram": ("Plenty of RAM", "Limited RAM"),
    "storage": ("Generous storage", "Limited storage"),
    "battery_hours": ("Long claimed battery life", "Short claimed battery life"),
    "battery_mah": ("Large battery", "Small battery"),
    "upgradeability": ("RAM is upgradeable", "RAM is not upgradeable"),
    "display": ("High refresh rate", "Basic refresh rate"),
    "portability": ("Light to carry", "Heavy"),
    "camera": ("High-resolution camera", "Basic camera resolution"),
    "stabilisation": ("Optical image stabilisation", "No optical stabilisation"),
    "charging": ("Fast charging", "Slow charging"),
    "anc": ("Active noise cancelling", "No active noise cancelling"),
    "sound": ("Large drivers", "Small drivers"),
    "wireless": ("Wireless", "Wired only"),
    "microphone": ("Built-in microphone", "No microphone"),
    "multipoint": ("Multipoint pairing", "No multipoint"),
    "resolution": ("Sharp resolution", "Lower resolution"),
    "refresh": ("High refresh rate", "Basic refresh rate"),
    "panel": ("Good panel type", "Weaker panel type"),
    "color": ("Wide sRGB coverage", "Limited colour coverage"),
    "response": ("Quick response time", "Slow response time"),
    "size": ("Large screen", "Smaller screen"),
    "ergonomics": ("Height-adjustable stand", "No height adjustment"),
    "usb_c": ("USB-C input", "No USB-C input"),
}


def best_listing(listings: list[dict]) -> dict | None:
    """Cheapest priced listing that is not out of stock."""
    usable = [x for x in listings if x["price"] is not None and x["availability"] != "out_of_stock"]
    return min(usable, key=lambda x: x["price"]) if usable else None


def evaluate_candidate(candidate: dict, req: Requirements) -> dict:
    category, specs = candidate["category"], candidate["specs"]
    chosen = best_listing(candidate["listings"])
    price = chosen["price"] if chosen else None
    performance, coverage = performance_index(category, specs, req.priorities + req.use_cases)
    checks = check_constraints(category, specs, price, candidate["brand"], candidate["title"], req)
    if chosen is None:
        checks.append({"name": "Availability", "required": "a priced, in-stock listing", "actual": "none",
                       "status": "fail"})
    missing = [label for key, (label, _) in SPEC_SCHEMAS.get(category, {}).items()
               if key not in specs and key not in ("gpu_vram_gb", "battery_wh", "battery_hours")]
    if chosen and chosen.get("warranty_months"):
        missing = [m for m in missing if m != "Warranty"]
    if category == "laptop" and "battery_hours" not in specs:
        missing.append("Battery life")
    return {
        **candidate,
        "best_listing": chosen,
        "price": price,
        "performance_index": performance,
        "spec_coverage": coverage,
        "checks": checks,
        "eligible": is_eligible(checks, req.allow_unverified),
        "preferred": preferred_matches(category, specs, req.preferred_specs),
        "missing_specs": missing,
        "attributes": attribute_scores(category, specs),
    }


def add_pros_cons(candidates: list[dict], req: Requirements) -> None:
    pool = [c for c in candidates if c["eligible"]] or candidates
    prices = [c["price"] for c in pool if c["price"]]
    averages = {}
    for name in {a for c in pool for a in c["attributes"]}:
        values = [c["attributes"][name] for c in pool if c["attributes"].get(name) is not None]
        averages[name] = sum(values) / len(values) if values else None

    for c in candidates:
        pros, cons = [], []
        for name, score in c["attributes"].items():
            if score is None or name not in _ATTR_TEXT:
                continue
            good, bad = _ATTR_TEXT[name]
            average = averages.get(name) or 0
            if score >= 75 and score >= average:
                pros.append(good)
            elif score <= 35 or score < average - 20:
                cons.append(bad)
        if c["price"] and len(prices) > 1:
            if c["price"] <= min(prices):
                pros.insert(0, "Lowest price among the options")
            elif c["price"] >= max(prices):
                cons.append("Most expensive of the options")
        if req.budget_max and c["price"] and c["price"] > req.budget_max:
            cons.insert(0, f"Over budget by {c['price'] - req.budget_max:,.0f}")
        if req.allow_unverified:
            cons[:0] = [f"Confirm on store page: {x['name']}" for x in c["checks"] if x["status"] == "unverified"]
        cons.extend(f"Not met: {p['name']}" for p in c["preferred"] if p["met"] is False)
        cons.extend(f"Unverified: {p['name']}" for p in c["preferred"] if p["met"] is None)
        c["pros"], c["cons"] = pros[:5], list(dict.fromkeys(cons))[:5]


def stretch_options(candidates: list[dict], top: dict | None, req: Requirements) -> list[dict]:
    """Products costing up to 15% more than the top pick that are clearly stronger."""
    if not top or not top["price"] or top["performance_index"] is None:
        return []
    found = []
    for c in candidates:
        if c is top or not c["price"] or c["performance_index"] is None:
            continue
        non_budget_ok = all(x["status"] == "pass" for x in c["checks"] if x["name"] != "Maximum budget")
        extra = c["price"] - top["price"]
        gain = c["performance_index"] - top["performance_index"]
        if non_budget_ok and 0 < extra <= top["price"] * 0.15 and gain >= 4:
            over = bool(req.budget_max and c["price"] > req.budget_max)
            found.append({
                "product_id": c["product_id"], "title": c["title"], "price": c["price"],
                "extra_cost": extra, "performance_gain": round(gain, 1), "over_budget": over,
                "note": f"{extra:,.0f} more for +{gain:.0f} performance points"
                        + (" (over your budget, not recommended unless you can stretch)" if over else ""),
            })
    return sorted(found, key=lambda x: -x["performance_gain"])[:2]


def comparison_table(candidates: list[dict]) -> dict:
    """Rows for one category only; unrelated schemas are never merged."""
    categories = {c["category"] for c in candidates}
    if len(categories) != 1:
        return {"comparable": False, "reason": "Products from different categories cannot be compared.", "rows": []}
    category = categories.pop()
    rows = []

    def row(label: str, values: list, ranking: list | None = None, lower_is_better: bool = False):
        best: list[int] = []
        known = [v for v in (ranking or []) if v is not None]
        # Highlight only when every column is known and they actually differ.
        if ranking and len(known) == len(ranking) and len(set(known)) > 1:
            target = min(known) if lower_is_better else max(known)
            best = [i for i, v in enumerate(ranking) if v == target]
        rows.append({"label": label, "values": values, "best": best})

    row("Price", [c["price"] for c in candidates], [c["price"] for c in candidates], lower_is_better=True)
    numeric_keys = {"ram_gb", "storage_gb", "gpu_vram_gb", "refresh_hz", "battery_hours", "battery_wh", "battery_mah",
                    "camera_mp", "charging_w", "srgb_pct", "warranty_months", "response_ms", "weight_kg"}
    tier_keys = {key: name for name, key in {"gpu": "gpu", "processor": "processor", "resolution": "resolution",
                                             "panel": "panel"}.items()}
    for key, (label, unit) in SPEC_SCHEMAS[category].items():
        values = [c["specs"].get(key) for c in candidates]
        if key == "warranty_months":
            values = [(c["best_listing"] or {}).get("warranty_months", v) for c, v in zip(candidates, values)]
        if all(v is None for v in values):
            continue
        ranking = None
        if key in numeric_keys:
            ranking = values
        elif key in tier_keys:
            ranking = [c["attributes"].get(tier_keys[key]) for c in candidates]
        elif all(isinstance(v, bool) for v in values) and key != "dedicated_gpu":
            ranking = [int(v) for v in values]
        shown = [None if v is None else ("Yes" if v is True else "No" if v is False else f"{v} {unit}".strip())
                 for v in values]
        row(label, shown, ranking, lower_is_better=key in {"response_ms", "weight_kg"})
    ratings = [(c["best_listing"] or {}).get("rating") for c in candidates]
    row("Rating", ratings, ratings)
    row("Seller", [(c["best_listing"] or {}).get("seller") for c in candidates])
    return {"comparable": True, "category": category, "rows": rows}
