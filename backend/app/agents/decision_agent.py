"""Agent 7: enforce constraints, score, rank, verify and explain."""
import json
import re

from ..schemas.requirements import Importance, Requirements
from ..scoring.engine import combine, is_eligible, spec_match_score, value_score
from ..services.llm import LLMService
from .comparator import comparison_table, stretch_options


def score_candidates(candidates: list[dict], req: Requirements, importance: Importance) -> None:
    pool = [(c["performance_index"], c["price"]) for c in candidates if c["performance_index"] and c["price"]]
    # With no applicable preference anywhere, the component is dropped for everyone.
    use_preference = any(c["preference_score"] is not None for c in candidates)
    for c in candidates:
        components = {
            "spec_match": spec_match_score(c["performance_index"], c["preferred"]),
            "value": value_score(c["performance_index"], c["price"], pool, req.budget_max),
            "preference": c["preference_score"],
            "review": c["review"]["score"],
            "reliability": c["trust"]["score"],
        }
        c["score"] = combine(c["category"], components, importance, c["spec_coverage"], use_preference)
        mandatory = [x for x in c["checks"] if x["name"] != "Excluded brands"]
        met = sum(x["status"] == "pass" for x in mandatory)
        total = len(mandatory) + len(c["preferred"])
        met += sum(bool(p["met"]) for p in c["preferred"])
        c["match_percent"] = round(100 * met / total) if total else None


def rank(candidates: list[dict]) -> list[dict]:
    eligible = [c for c in candidates if c["eligible"]]
    return sorted(eligible, key=lambda c: (
        sum(x["status"] == "unverified" for x in c["checks"]), -c["score"]["total"], c["price"], c["title"]))


def assign_badges(ranked: list[dict]) -> None:
    for c in ranked:
        c["badges"] = []
    if not ranked:
        return
    ranked[0]["badges"].append("Best Overall")
    if len(ranked) < 2:
        return

    def unique_best(key, label, reverse=True):
        values = [(key(c), c) for c in ranked if key(c) is not None]
        if len(values) < 2:
            return
        values.sort(key=lambda pair: pair[0], reverse=reverse)
        if values[0][0] != values[1][0]:
            values[0][1]["badges"].append(label)

    unique_best(lambda c: c["price"], "Best Budget", reverse=False)
    unique_best(lambda c: c["performance_index"], "Best Performance")
    value = lambda c: c["score"]["components"]["value"]  # noqa: E731
    unique_best(lambda c: value(c)["score"] if value(c)["available"] else None, "Best Value")


def verify(ranked: list[dict], req: Requirements) -> dict:
    """Independent re-check before anything is presented as a recommendation."""
    problems = []
    for c in ranked:
        if not is_eligible(c["checks"], req.allow_unverified):
            problems.append(f"{c['title']}: failed or unverified requirement")
        for key in [] if req.allow_unverified else req.mandatory_specs:
            base = key[:-4] if key.endswith(("_min", "_max")) else key
            if base not in c["specs"]:
                problems.append(f"{c['title']}: mandatory '{base}' is not stated")
        limit = req.budget_max and req.budget_max * (1.1 if req.allow_over_budget else 1)
        if limit and (c["price"] is None or c["price"] > limit):
            problems.append(f"{c['title']}: outside budget")
    return {"passed": not problems, "problems": problems, "checked": len(ranked)}


_COMPONENT_NAMES = {"spec_match": "specification match", "value": "value for money",
                    "preference": "preference match", "review": "review evidence",
                    "reliability": "source reliability"}


def head_to_head(a: dict, b: dict) -> dict:
    """Why A ranks above B, using only computed numbers and stated specs."""
    reasons, trade_offs = [], []
    deltas = []
    for key, part in a["score"]["components"].items():
        delta = part["contribution"] - b["score"]["components"][key]["contribution"]
        deltas.append((delta, key, part["score"], b["score"]["components"][key]["score"]))
    for delta, key, mine, theirs in sorted(deltas, reverse=True):
        if delta >= 0.3:
            reasons.append(f"Better {_COMPONENT_NAMES[key]}: {mine:.0f} vs {theirs:.0f} (+{delta:.1f} points)")
        elif delta <= -0.3:
            trade_offs.append(f"Weaker {_COMPONENT_NAMES[key]}: {mine:.0f} vs {theirs:.0f} ({delta:.1f} points)")
    price_gap = a["price"] - b["price"]
    if price_gap < 0:
        reasons.append(f"Costs {-price_gap:,.0f} less")
    elif price_gap > 0:
        trade_offs.append(f"Costs {price_gap:,.0f} more")
    differences = []
    for key in sorted(set(a["specs"]) | set(b["specs"])):
        x, y = a["specs"].get(key), b["specs"].get(key)
        if str(x).lower() != str(y).lower():
            differences.append({"spec": key.replace("_", " "), "winner": x, "other": y})
    return {
        "winner": {"product_id": a["product_id"], "title": a["title"], "score": a["score"]["total"]},
        "other": {"product_id": b["product_id"], "title": b["title"], "score": b["score"]["total"]},
        "reasons": reasons[:5], "trade_offs": trade_offs[:4], "spec_differences": differences,
    }


def explain(c: dict, position: int, count: int, req: Requirements) -> str:
    price = f"{c['price']:,.0f}"
    parts = [
        f"Ranked #{position} of {count} eligible options with a score of {c['score']['total']:.1f}/100 "
        f"({c['score']['confidence']} confidence)."
    ]
    passed = [x["name"] if x["name"] in ("RAM", "Dedicated GPU") else x["name"].lower()
              for x in c["checks"] if x["status"] == "pass"]
    if passed:
        if any(x["status"] == "unverified" for x in c["checks"]):
            parts.append(f"At {price} {req.currency} it passes: {', '.join(passed)}. Other requirements are not "
                         "stated in the listing, so confirm them on the store page.")
        else:
            parts.append(f"At {price} {req.currency} it passes every hard requirement checked: {', '.join(passed)}.")
    if c["pros"]:
        parts.append("Strengths: " + ", ".join(p.lower() for p in c["pros"][:3]) + ".")
    if c["cons"]:
        parts.append("Watch out for: " + ", ".join(x.lower() for x in c["cons"][:3]) + ".")
    gaps = [_COMPONENT_NAMES[k] for k, v in c["score"]["components"].items()
            if not v["available"] and k != "preference"]
    if gaps:
        parts.append(f"No evidence was available for {', '.join(gaps)}, so a below-average value was used.")
    if c["review"]["message"]:
        parts.append(c["review"]["message"])
    return " ".join(parts)


def _numbers(text: str) -> set[str]:
    return {n.replace(",", "").rstrip("0").rstrip(".") if "." in n else n.replace(",", "")
            for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def llm_summary(top: dict, runner_up: dict | None, llm: LLMService) -> str | None:
    """Optional plain-language rewrite, rejected if it introduces new numbers or products."""
    facts = {
        "recommended": top["title"], "price": top["price"], "score": top["score"]["total"],
        "specs": top["specs"], "strengths": top["pros"], "weaknesses": top["cons"],
    }
    if runner_up:
        comparison = head_to_head(top, runner_up)
        facts["runner_up"] = runner_up["title"]
        facts["why_better"] = comparison["reasons"]
        facts["trade_offs"] = comparison["trade_offs"]
    payload = json.dumps(facts, ensure_ascii=False)
    data = llm.json(
        "You explain a shopping recommendation in at most 3 short sentences using ONLY the facts given. "
        "Do not add specifications, prices, opinions or numbers that are not in the facts. "
        'Reply with JSON: {"summary": "..."}',
        payload,
    )
    summary = (data or {}).get("summary")
    if not isinstance(summary, str) or not 20 <= len(summary) <= 800:
        return None
    if not _numbers(summary) <= _numbers(payload):
        return None
    return summary.strip()


def decide(candidates: list[dict], req: Requirements, importance: Importance, llm: LLMService | None) -> dict:
    score_candidates(candidates, req, importance)
    ranked = rank(candidates)
    verification = verify(ranked, req)
    if not verification["passed"]:
        ranked = [c for c in ranked if verify([c], req)["passed"]]
    assign_badges(ranked)
    for position, c in enumerate(ranked, 1):
        c["rank"] = position
        c["explanation"] = explain(c, position, len(ranked), req)
    rejected = [
        {
            "product_id": c["product_id"], "title": c["title"], "price": c["price"],
            "reasons": [f"{x['name']}: needs {x['required']}, found {x['actual']} ({x['status']})"
                        for x in c["checks"] if x["status"] != "pass"],
        }
        for c in candidates if not c["eligible"]
    ]
    top = ranked[0] if ranked else None
    runner_up = ranked[1] if len(ranked) > 1 else None
    return {
        "ranked": ranked,
        "rejected": sorted(rejected, key=lambda r: (len(r["reasons"]), r["price"] or 0)),
        "verification": verification,
        "head_to_head": head_to_head(top, runner_up) if runner_up else None,
        "stretch_options": stretch_options(candidates, top, req),
        "comparison": comparison_table(ranked[:4]) if len(ranked) > 1 else None,
        "ai_summary": llm_summary(top, runner_up, llm) if top and llm else None,
    }
