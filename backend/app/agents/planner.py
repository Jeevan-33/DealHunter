"""Agent 1: turn a natural-language request into structured requirements.

A rule-based parser does the work so results are reproducible and work
offline. The LLM, when available, may only fill gaps (category, use cases);
it never sets budgets or mandatory specifications, and a category it guesses
is only offered back to the user as a question.
"""
import re

from ..schemas.requirements import Requirements, ResearchPlan
from ..services.llm import LLMService

CATEGORY_PATTERNS = {
    "laptop": r"\blaptops?\b|\bnotebook\b|\bultrabook\b|\bmacbook\b",
    "smartphone": r"\bsmart ?phones?\b|\bphones?\b|\bmobiles?\b",
    "headphones": r"\bheadphones?\b|\bear ?buds?\b|\bear ?phones?\b|\bheadsets?\b",
    "monitor": r"\bmonitors?\b|\bexternal display\b",
}
KNOWN_BRANDS = [
    "Kestrel", "Novatek", "Aurelia", "Vertex", "Orbit", "Lumina", "Zenbyte", "Sonik",
    "Apple", "Samsung", "OnePlus", "Dell", "HP", "Lenovo", "Asus", "Acer", "MSI", "Sony", "Bose", "JBL",
    "boAt", "LG", "BenQ", "Xiaomi", "Redmi", "Realme", "Motorola", "Google", "Nothing", "Vivo", "Oppo",
]
USE_CASES = {
    "AI/ML": r"\bai\b|\bml\b|\bai/ml\b|machine learning|deep learning|data science",
    "coding": r"\bcod(e|ing)\b|programming|developer|development",
    "gaming": r"\bgam(e|es|ing)\b",
    "video editing": r"video edit|content creat|rendering",
    "office": r"\boffice\b|\bwork from home\b",
    "study": r"\bstud(y|ies|ent)\b|college|school",
    "travel": r"travel|commut|portable",
    "photography": r"photo|photography",
    "music": r"\bmusic\b",
    "calls": r"\bcalls?\b|meetings",
}
SOFT = re.compile(r"prefer|ideally|nice to have|if possible|would like|preferably|bonus|optional", re.I)
STRICT = re.compile(r"\bmust\b|\bneed(s|ed)?\b|\brequir|\bonly\b|mandatory|essential|has to", re.I)

_AMOUNT = r"(?:₹|rs\.?\s?|inr\s?|\$)?\s?(\d[\d,]*(?:\.\d+)?)\s?(k\b|thousand\b|lakhs?\b|lacs?\b)?(?!\s?(?:gb|tb|mah|hz|mp|w\b|wh|hours?|hrs?|inch|\"|kg|mm|nits|x\d))"


def _amount(number: str, suffix: str | None) -> float:
    value = float(number.replace(",", ""))
    if suffix:
        value *= 100_000 if suffix.lower().startswith(("lakh", "lac")) else 1_000
    return value


def parse_budget(text: str) -> tuple[float | None, float | None]:
    t = text.lower()
    between = re.search(rf"(?:between|from)\s+{_AMOUNT}\s*(?:and|to|-|–)\s*{_AMOUNT}", t)
    ranged = between or re.search(rf"(?:₹|rs\.?\s?|inr\s?|\$)\s?{_AMOUNT}\s*(?:to|-|–)\s*{_AMOUNT}", t)
    if ranged:
        a, a_suffix, b, b_suffix = ranged.groups()
        low, high = _amount(a, a_suffix or b_suffix), _amount(b, b_suffix)
        if high >= 500:
            return low, high
    minimum = maximum = None
    for match in re.finditer(
        rf"(under|below|less than|within|up ?to|max(?:imum)?(?: of)?|not more than|budget(?: is| of|:)?(?: around)?)\s*{_AMOUNT}", t
    ):
        value = _amount(match.group(2), match.group(3))
        if value >= 500:
            maximum = value
    for match in re.finditer(rf"(above|over|at least|min(?:imum)?(?: of)?|more than|starting)\s*{_AMOUNT}", t):
        value = _amount(match.group(2), match.group(3))
        if value >= 1000:
            minimum = value
    if maximum is None:
        if around := re.search(rf"(?:around|about|approximately|~)\s*{_AMOUNT}", t):
            value = _amount(around.group(1), around.group(2))
            if value >= 1000:
                maximum = round(value * 1.1)
        elif bare := re.search(rf"(?:₹|rs\.?\s|inr\s?|\$)\s?{_AMOUNT}", t):
            value = _amount(bare.group(1), bare.group(2))
            if value >= 500 and value != minimum:
                maximum = value
    return minimum, maximum


def _clauses(text: str) -> list[str]:
    # Do not split inside numbers such as 75,000 or 1.5
    return [c.strip() for c in re.split(r"(?<!\d)[,.]|[,.](?!\d)|;|\bbut\b|\band\b", text) if c.strip()]


def parse_requirements(query: str) -> Requirements:
    text = re.sub(r"\s+", " ", query.strip())
    lower = text.lower()

    category = None
    positions = []
    for name, pattern in CATEGORY_PATTERNS.items():
        if match := re.search(pattern, lower):
            positions.append((match.start(), name))
    if positions:
        category = min(positions)[1]

    mandatory: dict = {}
    preferred: dict = {}
    excluded: list[str] = []
    excluded_brands: list[str] = []
    preferred_brands: list[str] = []

    for clause in _clauses(lower):
        soft = bool(SOFT.search(clause))
        strict = bool(STRICT.search(clause))
        hard = preferred if soft else mandatory

        for brand in KNOWN_BRANDS:
            if re.search(rf"\b{re.escape(brand.lower())}\b", clause):
                if re.search(rf"(no|not|avoid|except|without|exclude)\s+(\w+\s+)?{re.escape(brand.lower())}", clause):
                    excluded_brands.append(brand)
                else:
                    preferred_brands.append(brand)

        if ram := re.search(r"(\d{1,3})\s?gb\+?\s*(?:of\s+)?(?:(?:lp)?ddr\d\s+)?(?:ram|memory)", clause):
            hard["ram_gb_min"] = float(ram.group(1))
        if storage := re.search(r"(\d{1,4})\s?(gb|tb)\+?\s*(?:of\s+)?(?:ssd|storage|rom)", clause):
            size = float(storage.group(1)) * (1024 if storage.group(2) == "tb" else 1)
            hard["storage_gb_min"] = size
        if re.search(r"(no|without)\s+(a\s+)?(dedicated|discrete)\s?(gpu|graphics)", clause):
            excluded.append("dedicated_gpu")
        elif re.search(r"(dedicated|discrete)\s?(gpu|graphics)|\brtx\b|\bgraphics card\b", clause):
            if category in (None, "laptop"):
                hard["dedicated_gpu"] = True
        if re.search(r"upgrad", clause):
            (mandatory if strict and not soft else preferred)["upgradeable_ram"] = True
        if re.search(r"noise.?cancel|\banc\b", clause):
            hard["anc"] = True
        if category == "headphones":
            if re.search(r"\bwireless\b|bluetooth|true wireless", clause) and not re.search(r"(no|not)\s+wireless", clause):
                hard["wireless"] = True
            if re.search(r"over.?ear", clause):
                hard["form_factor"] = "over-ear"
            elif re.search(r"in.?ear|ear ?buds", clause):
                hard["form_factor"] = "in-ear"
        if re.search(r"\b5g\b", clause) and category == "smartphone":
            hard["five_g"] = True
        if hz := re.search(r"(\d{2,3})\s?hz", clause):
            hard["refresh_hz_min"] = float(hz.group(1))
        if re.search(r"\b4k\b", clause) and category == "monitor":
            hard["resolution"] = "3840x2160"
        elif re.search(r"\bqhd\b|1440p", clause) and category == "monitor":
            hard["resolution"] = "2560x1440"
        if mah := re.search(r"(\d{4,5})\s?mah", clause):
            hard["battery_mah_min"] = float(mah.group(1))
        if camera := re.search(r"(\d{2,3})\s?mp", clause):
            hard["camera_mp_min"] = float(camera.group(1))
        if size := re.search(r"(\d{2}(?:\.\d)?)\s?(?:inch|\")", clause):
            if category == "monitor":
                hard["display_inches_min"] = float(size.group(1))

        if re.search(r"(good|great|long|best|strong|excellent|all.day)\s+(?:\w+\s+){0,2}battery|battery life|and battery", clause):
            preferred["good_battery"] = True
        if re.search(r"camera", clause):
            preferred["good_camera"] = True
        if re.search(r"(good|great|bright|colou?r.accurate|excellent)\s+(display|screen|colou?rs)", clause):
            preferred["good_display"] = True
        if re.search(r"\blight(weight)?\b|\bportable\b|\bthin\b", clause):
            preferred["lightweight"] = True
        if re.search(r"(good|great|excellent)\s+(sound|audio)|sound quality", clause):
            preferred["good_sound"] = True
        if re.search(r"fast charg|quick charg", clause):
            preferred["fast_charging"] = True
        if re.search(r"refurbished|renewed|used", clause) and re.search(r"\b(no|not|avoid|without)\b", clause):
            excluded.append("refurbished")

    # "good camera and battery" splits on "and"; recover the trailing word.
    if re.search(r"(good|great)\b[^.]*\band\s+(a\s+)?battery\b", lower):
        preferred["good_battery"] = True

    use_cases = [name for name, pattern in USE_CASES.items() if re.search(pattern, lower)]
    priorities: list[str] = []
    if {"AI/ML", "gaming", "video editing"} & set(use_cases) or re.search(r"performance|powerful|fast\b", lower):
        priorities.append("performance")
    if "upgradeable_ram" in preferred or "upgradeable_ram" in mandatory:
        priorities.append("upgradeability")
    for flag, priority in (("good_battery", "battery"), ("good_camera", "camera"), ("good_display", "display"),
                           ("lightweight", "portability"), ("good_sound", "sound")):
        if flag in preferred:
            priorities.append(priority)
    if "anc" in mandatory or "anc" in preferred:
        priorities.append("noise cancellation")
    if re.search(r"cheap|affordable|value|budget.friendly|best deal", lower):
        priorities.append("value")

    minimum, maximum = parse_budget(text)
    if minimum and maximum and minimum > maximum:
        minimum, maximum = maximum, minimum
    return Requirements(
        category=category, budget_min=minimum, budget_max=maximum,
        currency="USD" if "$" in text else "INR",
        mandatory_specs=mandatory, preferred_specs={k: v for k, v in preferred.items() if k not in mandatory},
        excluded_features=list(dict.fromkeys(excluded)), excluded_brands=list(dict.fromkeys(excluded_brands)),
        preferred_brands=list(dict.fromkeys(preferred_brands)), use_cases=use_cases, priorities=priorities,
    )


def _llm_fill(requirements: Requirements, query: str, llm: LLMService) -> str | None:
    """Fill use cases and return a suggested category, if any."""
    data = llm.json(
        "You classify shopping requests. Reply with JSON only: "
        '{"category": "laptop"|"smartphone"|"headphones"|"monitor"|null, "use_cases": [strings]}. '
        "Use null if the request is not clearly about one of those four product types.",
        query,
    )
    if not data:
        return None
    if not requirements.use_cases and isinstance(data.get("use_cases"), list):
        allowed = {u.lower(): u for u in USE_CASES}
        requirements.use_cases = [allowed[str(u).lower()] for u in data["use_cases"] if str(u).lower() in allowed]
    return data.get("category") if data.get("category") in CATEGORY_PATTERNS else None


def make_plan(query: str, llm: LLMService | None = None, override: Requirements | None = None) -> ResearchPlan:
    parser, suggestion = "rules", None
    if override is not None:
        requirements, parser = override, "user-edited"
    else:
        requirements = parse_requirements(query)
        if requirements.category is None and llm and (suggestion := _llm_fill(requirements, query, llm)):
            parser = "rules+llm"

    questions, assumptions = [], []
    if requirements.category is None:
        hint = f" The local model guesses '{suggestion}'; confirm if that is right." if suggestion else ""
        questions.append("Which product type do you want: laptop, smartphone, headphones or monitor?" + hint)
    if requirements.budget_max is None:
        assumptions.append("No maximum budget given, so all price levels are considered.")
    if requirements.currency != "INR":
        questions.append("Product data is priced in INR. Please state your budget in rupees.")

    category = requirements.category or "product"
    steps = [
        f"Search configured providers for {category} listings",
        "Normalise specifications and merge duplicate listings",
        "Check mandatory requirements and compare the options",
        "Analyse available review evidence and listing reliability",
        "Apply your saved preferences, score, rank and verify",
    ]
    return ResearchPlan(
        requirements=requirements, steps=steps, parser=parser, assumptions=assumptions,
        needs_clarification=bool(questions), clarification_questions=questions,
    )
