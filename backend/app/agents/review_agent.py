"""Agent 4: review intelligence. Themes are extracted only from review text we hold."""
import re

MIN_TEXT_REVIEWS = 3
INSUFFICIENT = "Insufficient review evidence."

_ASPECTS = {
    "performance": r"performance|runs |fast for|smooth performance|cuda|training|laggy|struggles",
    "battery life": r"battery",
    "display": r"display|screen|colou?rs?\b|refresh|smearing",
    "fan noise": r"fans?\b|noisy",
    "heat": r"\bhot\b|heats?\b|cool\b",
    "camera": r"camera|photos?|portraits?|night",
    "build quality": r"build|hinge|stand|cracked|flimsy",
    "sound": r"sound|audio|bass|noise cancell?ation|calls|\bmic",
    "comfort": r"comfort",
    "upgradeability": r"upgrad|soldered|\bram\b",
    "connectivity": r"connect|usb",
    "charging": r"charg(ing|es|er)",
    "weight": r"\bheavy\b|\blight\b",
    "software": r"software|bloatware|bugs",
    "value": r"value|worth|price",
}
_NEGATIVE = (
    r"loud|poor|drains|\bhot\b|heats|dim\b|dull|flimsy|cheap|cracked|disconnect|drops|soldered|slow|laggy|heavy|"
    r"weak|struggles|soft\b|smearing|bugs|bloatware|average|expensive|noisy|noticeable|barely|limited|only|no microphone"
)
_POSITIVE = (
    r"great|excellent|outstanding|good|superb|amazing|easy|comfortable|bright|smooth|fast|quiet|clear|solid|value|"
    r"sharp|incredib|beautiful|balanced|strong|handy|detailed|light|long|lasts|simple|worth|accurate"
)
_RELIABILITY_ASPECTS = {"build quality", "connectivity", "heat", "battery life", "software"}


def _themes(reviews: list[dict]) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    positives: dict[str, list[str]] = {}
    negatives: dict[str, list[str]] = {}
    for review in reviews:
        for clause in re.split(r"[.;!]|,| but | and (?=the )", review["text"]):
            clause = clause.strip()
            if not clause:
                continue
            if re.search(_NEGATIVE, clause, re.I):
                bucket = negatives
            elif re.search(_POSITIVE, clause, re.I):
                bucket = positives
            else:
                continue
            for aspect, pattern in _ASPECTS.items():
                if re.search(pattern, clause, re.I):
                    bucket.setdefault(aspect, []).append(clause)
    return positives, negatives


def analyze_reviews(reviews: list[dict], listings: list[dict]) -> dict:
    rated = [(x["rating"], x["review_count"]) for x in listings if x["rating"] is not None and x["review_count"]]
    rating = count = None
    if rated:
        # The same ratings are often syndicated across sellers: do not add counts together.
        rating, count = max(rated, key=lambda pair: pair[1])

    sufficient = len(reviews) >= MIN_TEXT_REVIEWS
    positives, negatives = _themes(reviews)

    def summarise(bucket: dict) -> list[dict]:
        ordered = sorted(bucket.items(), key=lambda kv: -len(kv[1]))
        return [{"aspect": a, "mentions": len(c), "example": c[0]} for a, c in ordered[:5]]

    concerns = [
        f"{aspect.capitalize()} complaints appear {len(clauses)} times"
        for aspect, clauses in negatives.items()
        if aspect in _RELIABILITY_ASPECTS and len(clauses) >= 2
    ]

    score = None
    if rating is not None:
        adjusted = (rating * count + 3.5 * 25) / (count + 25)
        score = (adjusted - 2.5) / 2.5 * 100
    elif sufficient and (stars := [r["rating"] for r in reviews if r.get("rating") is not None]):
        score = (sum(stars) / len(stars) - 2.5) / 2.5 * 100 * 0.8
    if score is not None and sufficient:
        score -= min(10, 4 * len(concerns))
    elif score is not None:
        score *= 0.85  # an aggregate rating with little review text is weaker evidence

    return {
        "sufficient": sufficient,
        "message": None if sufficient else INSUFFICIENT,
        "score": None if score is None else round(max(0.0, min(100.0, score)), 1),
        "source_data": {
            "rating": rating,
            "review_count": count,
            "reviews_analyzed": len(reviews),
            "is_demo": any(r["data_mode"] == "demo" for r in reviews),
        },
        "interpretation": {
            "method": "keyword analysis of the review text (automated interpretation, not a quote of consensus)",
            "positives": summarise(positives) if sufficient else [],
            "complaints": summarise(negatives) if sufficient else [],
            "reliability_concerns": concerns if sufficient else [],
        },
    }
