"""Specification normalization and product deduplication.

Providers describe the same thing in many ways ("16 GB DDR5", "16384MB",
"RAM: 16GB"). Everything is converted to canonical keys here. A value that
cannot be determined is simply absent: it is never guessed.
"""
import hashlib
import re
from dataclasses import dataclass, field

from ..providers.base import RawListing

# canonical key -> (label, unit)
SPEC_SCHEMAS: dict[str, dict[str, tuple[str, str]]] = {
    "laptop": {
        "processor": ("Processor", ""),
        "ram_gb": ("RAM", "GB"),
        "storage_gb": ("Storage", "GB"),
        "gpu": ("GPU", ""),
        "dedicated_gpu": ("Dedicated GPU", ""),
        "gpu_vram_gb": ("GPU memory", "GB"),
        "display_inches": ("Display size", "in"),
        "refresh_hz": ("Refresh rate", "Hz"),
        "battery_hours": ("Battery (claimed)", "h"),
        "battery_wh": ("Battery capacity", "Wh"),
        "upgradeable_ram": ("Upgradeable RAM", ""),
        "weight_kg": ("Weight", "kg"),
        "warranty_months": ("Warranty", "months"),
    },
    "smartphone": {
        "processor": ("Processor", ""),
        "ram_gb": ("RAM", "GB"),
        "storage_gb": ("Storage", "GB"),
        "display_inches": ("Display size", "in"),
        "refresh_hz": ("Refresh rate", "Hz"),
        "camera_mp": ("Main camera", "MP"),
        "ois": ("Optical stabilisation", ""),
        "battery_mah": ("Battery", "mAh"),
        "charging_w": ("Charging", "W"),
        "five_g": ("5G", ""),
        "warranty_months": ("Warranty", "months"),
    },
    "headphones": {
        "form_factor": ("Type", ""),
        "wireless": ("Wireless", ""),
        "anc": ("Active noise cancelling", ""),
        "battery_hours": ("Battery (claimed)", "h"),
        "driver_mm": ("Driver", "mm"),
        "microphone": ("Microphone", ""),
        "multipoint": ("Multipoint", ""),
        "warranty_months": ("Warranty", "months"),
    },
    "monitor": {
        "display_inches": ("Size", "in"),
        "resolution": ("Resolution", ""),
        "refresh_hz": ("Refresh rate", "Hz"),
        "panel": ("Panel", ""),
        "response_ms": ("Response time", "ms"),
        "srgb_pct": ("sRGB coverage", "%"),
        "height_adjustable": ("Height adjustable", ""),
        "usb_c": ("USB-C input", ""),
        "warranty_months": ("Warranty", "months"),
    },
}

_BOOL_KEYS = {
    "dedicated_gpu", "upgradeable_ram", "ois", "five_g", "wireless", "anc",
    "microphone", "multipoint", "height_adjustable", "usb_c",
}
_NUMBER_KEYS = {
    "display_inches", "refresh_hz", "battery_hours", "battery_wh", "weight_kg",
    "camera_mp", "battery_mah", "charging_w", "driver_mm", "response_ms",
    "srgb_pct", "warranty_months", "gpu_vram_gb",
}
_ALIASES = {
    "ram": "ram_gb", "memory": "ram_gb", "storage": "storage_gb", "ssd": "storage_gb",
    "graphics": "gpu", "cpu": "processor", "chipset": "processor", "display": "display_inches",
    "screen_size": "display_inches", "size": "display_inches", "refresh_rate": "refresh_hz",
    "battery": "battery_mah", "camera": "camera_mp", "warranty": "warranty_months",
}

_DEDICATED_GPU = re.compile(r"\b(rtx\s?\d{3,4}|gtx\s?\d{3,4}|rx\s?\d{4}[ms]?|arc\s?a\d{3}m?)\b", re.I)
_INTEGRATED_GPU = re.compile(r"\b(integrated|iris|uhd graphics|radeon graphics|radeon \d{3}m|adreno)\b", re.I)


def _first_number(value: object) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    match = re.search(r"\d+(?:\.\d+)?", str(value).replace(",", ""))
    return float(match.group()) if match else None


def parse_capacity_gb(value: object) -> float | None:
    """'16 GB DDR5' -> 16, '1TB SSD' -> 1024, '16384 MB' -> 16."""
    number = _first_number(value)
    if number is None:
        return None
    text = str(value).lower()
    if re.search(r"\d\s*tb", text):
        return number * 1024
    if re.search(r"\d\s*mb\b", text):
        return number / 1024
    return number


def _parse_warranty_months(value: object) -> float | None:
    number = _first_number(value)
    if number is None:
        return None
    return number * 12 if re.search(r"year|yr", str(value), re.I) else number


def _parse_bool(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    text = str(value).strip().lower()
    if text in {"yes", "true", "y", "1", "supported"}:
        return True
    if text in {"no", "false", "n", "0", "none", "not supported"}:
        return False
    return None


def _specs_from_title(category: str, title: str) -> dict:
    """Conservative extraction used when a source only provides a title."""
    found: dict = {}
    if category in ("laptop", "smartphone"):
        ram = re.search(r"(\d{1,3})\s*gb\s*(?:ram|ddr\d|lpddr\d)", title, re.I)
        pair = re.search(r"\(?(\d{1,2})\s*gb\s*[/+,]\s*(\d{3,4}\s*gb|\d\s*tb|\d{2,3}\s*gb)", title, re.I)
        if ram:
            found["ram_gb"] = ram.group(1)
        elif pair:
            found["ram_gb"] = pair.group(1)
        storage = re.search(r"(\d+\s*tb|\d{3,4}\s*gb)\s*(?:ssd|storage|rom)?", title, re.I)
        if pair:
            found["storage_gb"] = pair.group(2)
        elif storage:
            found["storage_gb"] = storage.group(1)
    if category == "laptop":
        gpu = _DEDICATED_GPU.search(title)
        if gpu:
            found["gpu"] = gpu.group(1).upper()
        cpu = re.search(r"\b(ryzen\s?[3579](?:\s\d{4}[a-z]*)?|(?:core\s)?i[3579][- ]?\d*[a-z]*)\b", title, re.I)
        if cpu:
            found["processor"] = cpu.group(1)
    if category in ("laptop", "smartphone", "monitor"):
        inches = re.search(r"(\d{1,2}(?:\.\d)?)\s*(?:inch|\"|-in\b)", title, re.I)
        if inches:
            found["display_inches"] = inches.group(1)
    if category in ("laptop", "monitor", "smartphone"):
        hz = re.search(r"(\d{2,3})\s*hz", title, re.I)
        if hz:
            found["refresh_hz"] = hz.group(1)
    if category == "headphones":
        if re.search(r"wireless|bluetooth|tws", title, re.I):
            found["wireless"] = True
        if re.search(r"\banc\b|noise[- ]cancel", title, re.I):
            found["anc"] = True
    if category == "monitor":
        res = re.search(r"\b(4k|uhd|qhd|1440p|fhd|1080p|full hd)\b", title, re.I)
        if res:
            found["resolution"] = res.group(1)
    return found


_RESOLUTIONS = {
    "4k": "3840x2160", "uhd": "3840x2160", "qhd": "2560x1440", "1440p": "2560x1440",
    "fhd": "1920x1080", "1080p": "1920x1080", "full hd": "1920x1080",
}


def normalize_specs(category: str, raw: dict, title: str = "") -> dict:
    schema = SPEC_SCHEMAS.get(category, {})
    merged = _specs_from_title(category, title)
    for key, value in (raw or {}).items():
        key = str(key).strip().lower().replace(" ", "_")
        if key == "battery" and "hours" in str(value).lower():
            key = "battery_hours"
        key = _ALIASES.get(key, key) if key not in schema else key
        if value not in (None, "", "unknown", "N/A"):
            merged[key] = value

    specs: dict = {}
    for key, value in merged.items():
        if key not in schema:
            continue
        parsed: object
        if key in ("ram_gb", "storage_gb"):
            parsed = parse_capacity_gb(value)
        elif key == "warranty_months":
            parsed = _parse_warranty_months(value)
        elif key in _BOOL_KEYS:
            parsed = _parse_bool(value)
        elif key in _NUMBER_KEYS:
            parsed = _first_number(value)
        elif key == "resolution":
            text = str(value).lower().replace(" x ", "x").replace("×", "x")
            parsed = _RESOLUTIONS.get(text, text)
        else:
            parsed = re.sub(r"\s+", " ", str(value)).strip()
        if parsed is None:
            continue
        if isinstance(parsed, float) and parsed.is_integer():
            parsed = int(parsed)
        specs[key] = parsed

    if category == "laptop" and "dedicated_gpu" not in specs and "gpu" in specs:
        if _DEDICATED_GPU.search(specs["gpu"]):
            specs["dedicated_gpu"] = True
        elif _INTEGRATED_GPU.search(specs["gpu"]):
            specs["dedicated_gpu"] = False
    return specs


_NOISE = {
    "laptop", "gaming", "thin", "and", "light", "smartphone", "mobile", "phone", "5g", "4g",
    "monitor", "headphones", "headphone", "earbuds", "wireless", "bluetooth", "with", "the",
    "ssd", "ram", "storage", "inch", "display", "new", "edition", "anc", "led",
}


def model_key(title: str, brand: str | None) -> str:
    text = title.lower()
    if brand:
        text = text.replace(brand.lower(), " ")
    text = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text)
    text = re.split(r"\s[|–]\s|,", text)[0]
    text = re.sub(r"\b\d+(\.\d+)?\s*(gb|tb|hz|inch|mm|ms)\b|\b\d+(\.\d+)?\"", " ", text)
    return "".join(t for t in re.findall(r"[a-z0-9]+", text) if t not in _NOISE)


def dedup_key(listing: RawListing, specs: dict) -> str:
    """Same model *and* same configuration means same product."""
    brand = (listing.brand or "").lower()
    config = f"{specs.get('ram_gb', '')}-{specs.get('storage_gb', '')}"
    raw = f"{listing.category}|{brand}|{model_key(listing.title, listing.brand)}|{config}"
    return hashlib.sha1(raw.encode()).hexdigest()[:24]


@dataclass
class NormalizedProduct:
    external_id: str
    title: str
    brand: str | None
    category: str
    description: str | None
    image_url: str | None
    specs: dict
    listings: list[RawListing] = field(default_factory=list)
    reviews: list = field(default_factory=list)
    inconsistencies: list[str] = field(default_factory=list)


def normalize_and_deduplicate(raw_listings: list[RawListing]) -> list[NormalizedProduct]:
    products: dict[str, NormalizedProduct] = {}
    for listing in raw_listings:
        specs = normalize_specs(listing.category, listing.specs, listing.title)
        key = dedup_key(listing, specs)
        product = products.get(key)
        if product is None:
            product = products[key] = NormalizedProduct(
                external_id=key, title=listing.title, brand=listing.brand, category=listing.category,
                description=listing.description, image_url=listing.image_url, specs={},
            )
        for name, value in specs.items():
            known = product.specs.get(name)
            if known is None:
                product.specs[name] = value
            elif str(known).lower() != str(value).lower() and name not in ("processor", "gpu", "warranty_months"):
                note = f"Sources disagree on {name}: '{known}' vs '{value}' ({listing.seller})"
                if note not in product.inconsistencies:
                    product.inconsistencies.append(note)
        product.description = product.description or listing.description
        product.image_url = product.image_url or listing.image_url

        duplicate = next(
            (x for x in product.listings if (x.provider, x.seller.lower()) == (listing.provider, listing.seller.lower())),
            None,
        )
        if duplicate is None:
            product.listings.append(listing)
        elif listing.price is not None and (duplicate.price is None or listing.price < duplicate.price):
            product.listings[product.listings.index(duplicate)] = listing

        seen = {r.external_id for r in product.reviews}
        product.reviews.extend(r for r in listing.reviews if r.external_id not in seen)
    return list(products.values())
