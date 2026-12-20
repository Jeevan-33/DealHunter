"""Keep real product listings and drop accessories, used items and unrelated hits."""
import re

ACCESSORY = re.compile(
    r"\b(bag|backpack|sleeve|cover|case|skin|stand|cooling pad|charger|adapter|cable|keyboard guard|"
    r"screen guard|tempered glass|protector|sticker|dock|replacement|spare|battery for|compatible with|"
    r"remote control only|mount|holder|ear ?tips|cushions?)\b", re.I)
USED = re.compile(r"\b(refurbished|renewed|used|pre[- ]?owned|open box|second hand)\b", re.I)
# A listing cheaper than this (INR) is almost certainly not the product itself.
PRICE_FLOOR_INR = {"laptop": 15000, "smartphone": 4000, "monitor": 4000, "headphones": 200}


# B2B directories and import resellers: prices are quotes or heavily marked up.
UNRELIABLE_SELLER = re.compile(r"aajjo|tradeindia|indiamart|ubuy|desertcart|tanotis|likenew|refurb|renewed|cashify", re.I)


def is_relevant(title: str, price: float | None, category: str | None, query: str = "",
                seller: str = "") -> bool:
    asked = query.lower()
    if UNRELIABLE_SELLER.search(seller):
        return False
    # "laptop" or "Laptops" alone does not identify a product.
    if category and len(title.split()) < 3:
        return False
    if category == "laptop" and "chromebook" in title.lower() and "chromebook" not in asked:
        return False
    if any(m.group(0).lower() not in asked for m in ACCESSORY.finditer(title)):
        # "case" etc. is fine when a headphone listing says "with charging case".
        if not (category == "headphones" and re.search(r"with .{0,20}case", title, re.I)):
            return False
    if USED.search(title) and not USED.search(asked):
        return False
    return not (price is not None and price < PRICE_FLOOR_INR.get(category or "", 0))


def _tokens(text: str) -> list[str]:
    # "16 GB" and "16GB" must compare equal.
    text = re.sub(r"(\d)\s+(gb|tb|inch|hz|mah|mp)\b", r"\1\2", text.lower())
    text = re.sub(r"\bremote[- ]control(led)?\b", "rc", text)
    return re.findall(r"[a-z0-9]+", text)


def match_score(query: str, title: str) -> tuple[float, bool]:
    """(share of query words in the title, whether every model/size token is present)."""
    wanted = list(dict.fromkeys(_tokens(query)))
    if not wanted:
        return 0.0, False
    have = set(_tokens(title))
    squashed = "".join(_tokens(title))
    found = [t for t in wanted if t in have or (len(t) > 2 and t in squashed)]
    numbered = all(t in found for t in wanted if any(c.isdigit() for c in t))
    return len(found) / len(wanted), numbered
