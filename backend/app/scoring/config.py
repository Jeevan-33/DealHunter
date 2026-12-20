"""Category-specific scoring configuration. Tune here, not in the engine."""
import re

BASE_WEIGHTS = {"spec_match": 0.35, "value": 0.25, "preference": 0.15, "review": 0.15, "reliability": 0.10}

# Per-category overrides of BASE_WEIGHTS (kept equal by default).
CATEGORY_WEIGHTS: dict[str, dict[str, float]] = {}

# Used when a component has no evidence. Deliberately below average so that
# unknown never beats known-good.
MISSING_EVIDENCE_SCORE = 35.0


def _tier(table: list[tuple[str, float]], name: object) -> float | None:
    if not name:
        return None
    for pattern, score in table:
        if re.search(pattern, str(name), re.I):
            return score
    return None


# Rough relative tiers, an estimate and not a benchmark. Unknown names score None.
GPU_TIERS = [
    (r"4090", 100), (r"4080", 93), (r"4070|5060", 85), (r"4060", 76), (r"7700s|6700", 72),
    (r"4050|7600[sm]", 64), (r"3050|2050", 46), (r"gtx", 35),
    (r"integrated|iris|uhd|radeon graphics|\d{3}m\b", 18),
]
CPU_TIERS = [
    (r"ryzen\s?9|\bi9\b|i9-|ultra\s?9", 92), (r"i7-?1[34]\d{3}hx", 86), (r"ryzen\s?7\s?[78]\d{3}h", 82),
    (r"ryzen\s?7|\bi7\b|i7-|ultra\s?7", 76), (r"ryzen\s?5|\bi5\b|i5-|ultra\s?5", 62), (r"ryzen\s?3|\bi3\b|i3-", 40),
]
PHONE_CHIP_TIERS = [
    (r"snapdragon\s?8 elite|dimensity\s?9", 96), (r"snapdragon\s?8", 90), (r"dimensity\s?8|tensor", 76),
    (r"snapdragon\s?7\s?gen", 70), (r"snapdragon\s?7s|dimensity\s?7", 58),
    (r"snapdragon\s?6|dimensity\s?6", 44), (r"snapdragon\s?4|helio", 30),
]
PANEL_TIERS = [(r"oled", 100), (r"ips", 80), (r"\bva\b", 65), (r"\btn\b", 40)]
RESOLUTION_TIERS = [(r"3840x2160", 100), (r"3440x1440", 90), (r"2560x1440", 75), (r"1920x1080", 45)]


def _linear(low: float, high: float):
    def score(value):
        if value is None:
            return None
        return max(0.0, min(100.0, (float(value) - low) / (high - low) * 100))

    return score


def _flag(value):
    return None if value is None else (100.0 if value else 0.0)


def _tiered(table):
    return lambda value: _tier(table, value)


def _step(points: list[tuple[float, float]]):
    def score(value):
        if value is None:
            return None
        result = points[0][1]
        for threshold, points_score in points:
            if value >= threshold:
                result = points_score
        return float(result)

    return score


# category -> attribute -> (spec key, weight, scorer)
PROFILES = {
    "laptop": {
        "gpu": ("gpu", 25, _tiered(GPU_TIERS)),
        "processor": ("processor", 22, _tiered(CPU_TIERS)),
        "ram": ("ram_gb", 18, _step([(0, 15), (8, 35), (16, 75), (32, 100)])),
        "storage": ("storage_gb", 9, _step([(0, 20), (256, 35), (512, 70), (1024, 100)])),
        "battery_hours": ("battery_hours", 10, _linear(3, 14)),
        "upgradeability": ("upgradeable_ram", 6, _flag),
        "display": ("refresh_hz", 6, _linear(45, 180)),
        "portability": ("weight_kg", 4, lambda v: None if v is None else _linear(0, 1.6)(2.8 - v)),
    },
    "smartphone": {
        "processor": ("processor", 28, _tiered(PHONE_CHIP_TIERS)),
        "camera": ("camera_mp", 14, _linear(8, 80)),
        "stabilisation": ("ois", 10, _flag),
        "battery_mah": ("battery_mah", 18, _linear(3500, 6000)),
        "ram": ("ram_gb", 12, _step([(0, 20), (6, 40), (8, 70), (12, 100)])),
        "storage": ("storage_gb", 8, _step([(0, 20), (128, 55), (256, 85), (512, 100)])),
        "display": ("refresh_hz", 5, _linear(45, 120)),
        "charging": ("charging_w", 5, _linear(10, 100)),
    },
    "headphones": {
        "anc": ("anc", 30, _flag),
        "battery_hours": ("battery_hours", 25, _linear(0, 50)),
        "sound": ("driver_mm", 15, _linear(6, 50)),
        "wireless": ("wireless", 15, _flag),
        "microphone": ("microphone", 8, _flag),
        "multipoint": ("multipoint", 7, _flag),
    },
    "monitor": {
        "resolution": ("resolution", 28, _tiered(RESOLUTION_TIERS)),
        "refresh": ("refresh_hz", 20, _linear(45, 200)),
        "panel": ("panel", 14, _tiered(PANEL_TIERS)),
        "color": ("srgb_pct", 14, _linear(60, 100)),
        "response": ("response_ms", 8, lambda v: None if v is None else _linear(0, 7)(8 - v)),
        "size": ("display_inches", 8, _linear(20, 32)),
        "ergonomics": ("height_adjustable", 5, _flag),
        "usb_c": ("usb_c", 3, _flag),
    },
}

# priority / use case -> attributes whose weight is multiplied
EMPHASIS = {
    "performance": {"gpu": 1.5, "processor": 1.5, "ram": 1.3},
    "AI/ML": {"gpu": 1.5, "ram": 1.4},
    "gaming": {"gpu": 1.4, "display": 1.5, "refresh": 1.8},
    "coding": {"processor": 1.3, "ram": 1.3},
    "video editing": {"gpu": 1.3, "processor": 1.3, "color": 1.8},
    "battery": {"battery_hours": 2.2, "battery_mah": 2.0},
    "upgradeability": {"upgradeability": 2.5},
    "portability": {"portability": 3.0},
    "camera": {"camera": 2.0, "stabilisation": 2.0},
    "display": {"display": 2.0, "resolution": 1.5, "panel": 1.5, "color": 1.5},
    "sound": {"sound": 2.0},
    "noise cancellation": {"anc": 1.8},
}

# preferred-spec flag -> (attribute, minimum attribute score that counts as met)
SOFT_PREFERENCES = {
    "good_battery": (("battery_hours", "battery_mah"), 55),
    "upgradeable_ram": (("upgradeability",), 100),
    "good_camera": (("camera", "stabilisation"), 55),
    "good_display": (("display", "resolution", "panel", "color"), 60),
    "lightweight": (("portability",), 60),
    "good_sound": (("sound",), 70),
    "anc": (("anc",), 100),
    "dedicated_gpu": (("gpu",), 40),
    "high_refresh": (("refresh", "display"), 65),
    "fast_charging": (("charging",), 55),
}
