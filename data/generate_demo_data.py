"""Regenerates demo_products.json. All brands, prices and reviews are invented
for demonstration. Run: python data/generate_demo_data.py
"""
import json
import random
from pathlib import Path

rng = random.Random(42)
products: list[dict] = []

SELLERS = ["DemoMart", "SampleBazaar", "TestKart", "MockElectronics"]


def history(price: float, trend: str) -> list[list[float]]:
    """Simulated observations, newest last, ending at the current sample price."""
    days = [90, 75, 60, 45, 30, 21, 14, 7, 0]
    start = {"falling": 1.14, "rising": 0.93, "flat": 1.0}[trend]
    points = []
    for i, day in enumerate(days):
        factor = start + (1 - start) * (i / (len(days) - 1))
        noise = rng.uniform(-0.018, 0.018) if i < len(days) - 1 else 0
        points.append([day, int(round(price * (factor + noise) / 10) * 10)])
    return points


def add(pid, category, brand, title, specs, prices, rating=None, count=None, reviews=(), description="", **extra):
    listings = []
    trend = rng.choice(["falling", "falling", "flat", "rising"])
    for index, price in enumerate(prices):
        listing = {
            "seller": SELLERS[(len(products) + index) % len(SELLERS)],
            "price": price,
            "rating": rating,
            "review_count": count,
            "availability": "in_stock",
            "warranty_months": 12,
            "age_days": 0,
            "history": history(price, trend),
        }
        listings.append(listing)
    for index, override in extra.get("overrides", {}).items():
        listings[index].update(override)
    products.append({
        "id": pid, "category": category, "brand": brand, "title": title, "specs": specs,
        "description": f"[Demo record] {description}".strip(), "listings": listings,
        "reviews": [{"rating": r, "text": t} for r, t in reviews],
    })


def laptop(cpu, ram, storage, gpu, wh, hours, upgradeable, inches=15.6, hz=144, kg=2.2):
    specs = {"processor": cpu, "ram": ram, "storage": storage, "gpu": gpu, "battery_wh": wh,
             "battery_hours": hours, "display": f"{inches} inch", "refresh_rate": f"{hz} Hz", "weight_kg": kg}
    if upgradeable is not None:
        specs["upgradeable_ram"] = upgradeable
    return specs


# ---------------------------------------------------------------- laptops
add("L01", "laptop", "Kestrel", "Kestrel Forge 15",
    laptop("AMD Ryzen 7 7840HS", "16 GB DDR5", "512GB SSD", "NVIDIA RTX 4060 8GB", 76, 7.5, True),
    [73990, 74990], 4.4, 812, [
        (5, "Great performance for training small models, and upgrading RAM to 32GB was easy."),
        (4, "Gaming performance is excellent but the fans get loud under load."),
        (4, "Solid build quality and a bright display. Battery life is average."),
        (5, "Excellent value. Runs CUDA workloads smoothly and stays reasonably cool."),
        (3, "Fan noise is noticeable and the charger is heavy."),
    ], "Performance gaming laptop with two SODIMM slots.",
    overrides={1: {"title": "KESTREL Forge 15 Gaming Laptop 16 GB 512 GB SSD", "warranty_months": 24}})
add("L02", "laptop", "Novatek", "Novatek Blade Pro 16",
    laptop("Intel Core i7-13650HX", "16GB", "1TB SSD", "RTX 4050 6GB", 80, 8, True, 16, 165, 2.4),
    [71490], 4.2, 430, [
        (4, "Fast for coding and compiling, and the 1TB storage is handy."),
        (4, "Keyboard is comfortable and the display is bright."),
        (3, "Gets hot while gaming and the fans are loud."),
        (5, "Easy to upgrade, great performance for the price."),
    ], "High core-count CPU with 1 TB storage.")
add("L03", "laptop", "Aurelia", "Aurelia Zen Air 14",
    laptop("AMD Ryzen 7 8840U", "16 GB LPDDR5", "512 GB", "Integrated Radeon Graphics", 70, 14, False, 14, 90, 1.3),
    [68990, 69490], 4.5, 640, [
        (5, "Battery lasts all day and it is very light."),
        (4, "Quiet and cool, but RAM is soldered."),
        (5, "Excellent display and great battery life for coding."),
    ], "Thin and light ultrabook without a dedicated GPU.")
add("L04", "laptop", "Vertex", "Vertex Titan 15",
    laptop("AMD Ryzen 7 7735HS", "16GB DDR5", "512GB SSD", "RTX 4060 8GB", 57, 5, True),
    [69990, 70990], 4.0, 255, [
        (4, "Great gaming performance for the money."),
        (2, "Battery drains very quickly, barely lasts four hours."),
        (4, "RAM upgrade was simple. Display colours are dull."),
        (3, "Battery life is poor and the fans are loud."),
    ], "Budget-friendly RTX 4060 machine with a small battery.")
add("L05", "laptop", "Kestrel", "Kestrel Forge 15 Max",
    laptop("AMD Ryzen 9 7940HS", "16 GB DDR5", "1TB SSD", "RTX 4070 8GB", 90, 8, True, 16, 240, 2.5),
    [82990], 4.6, 190, [
        (5, "Outstanding performance for AI development and gaming."),
        (5, "Excellent display and the build quality is superb."),
        (4, "Powerful but expensive and heavy."),
    ], "Step-up model slightly above mid-range budgets.")
add("L06", "laptop", "Novatek", "Novatek Lite 15",
    laptop("Intel Core i5-1335U", "8GB", "512GB SSD", "Intel Iris Xe", 45, 7, True, 15.6, 60, 1.7),
    [45990, 46490], 3.9, 1200, [
        (4, "Good for office work and light coding."),
        (3, "Struggles with games and the display is dim."),
        (4, "Good value for students."),
    ], "Everyday productivity laptop.")
add("L07", "laptop", "Orbit", "Orbit Strike G15",
    laptop("Intel Core i5-12450H", "16GB", "512GB SSD", "RTX 3050 4GB", 52, 5, True),
    [58990], 4.1, 980, [
        (4, "Good value for entry-level gaming."),
        (3, "Battery drains fast and the screen colours are dull."),
        (4, "Handles programming well and RAM is upgradeable."),
    ], "Entry-level gaming laptop.")
add("L08", "laptop", "Orbit", "Orbit Creator 14",
    laptop("Intel Core i7-13700H", "16GB", "1TB SSD", "RTX 4050 6GB", 73, 9, None, 14, 120, 1.6),
    [74500], None, None, [], "Compact creator laptop. The sample source omits RAM upgradeability.",
    overrides={0: {"warranty_months": None}})
add("L09", "laptop", "Lumina", "Lumina Edge 15",
    laptop("AMD Ryzen 5 7535HS", "16 GB", "512 GB SSD", "AMD Radeon RX 7600S 8GB", 70, 9, True),
    [64990, 65990], 4.1, 86, [
        (4, "Quiet fans and good battery for a gaming laptop."),
        (4, "Good performance but limited CUDA support for AI work."),
    ], "All-AMD gaming laptop.", overrides={1: {"age_days": 12}})
add("L10", "laptop", "Vertex", "Vertex Titan 16",
    laptop("Intel Core i7-14650HX", "32GB DDR5", "1TB SSD", "RTX 4060 8GB", 83, 6.5, True, 16, 165, 2.6),
    [89990], 4.3, 145, [
        (5, "32GB out of the box is excellent for ML work."),
        (4, "Very fast but heavy."),
        (3, "Fans are loud under load."),
    ], "High-memory configuration.")
add("L11", "laptop", "Aurelia", "Aurelia Zen 15 Studio",
    laptop("AMD Ryzen 7 8845HS", "16GB", "1TB SSD", "RTX 4060 8GB", 84, 11, False, 15.6, 120, 1.9),
    [74990], 4.4, 98, [
        (5, "Battery life is great for a laptop with a dedicated GPU."),
        (4, "RAM is soldered, which is disappointing."),
        (5, "Beautiful display and quiet fans."),
    ], "Long battery life, soldered memory.")

# ---------------------------------------------------------------- smartphones
def phone(chip, ram, storage, camera, ois, mah, watts, hz=120, inches=6.67):
    return {"chipset": chip, "ram": ram, "storage": storage, "camera": f"{camera} MP", "ois": ois,
            "battery_mah": mah, "charging_w": watts, "refresh_rate": f"{hz}Hz", "display": inches, "five_g": True}


add("S01", "smartphone", "Zenbyte", "Zenbyte Nova 5G",
    phone("Dimensity 8300", "8GB", "256GB", 50, True, 5500, 80), [27999, 28499], 4.3, 2100, [
        (5, "Camera is excellent in daylight and battery lasts two days."),
        (4, "Fast charging is great. Night photos are a bit soft."),
        (4, "Smooth performance and bright display."),
    ], "Balanced camera and battery phone.")
add("S02", "smartphone", "Lumina", "Lumina Pixelate 8",
    phone("Snapdragon 7 Gen 3", "8 GB", "128 GB", 64, True, 5000, 67), [29499], 4.5, 1500, [
        (5, "Camera quality is outstanding, especially portraits."),
        (4, "Battery is good for a full day."),
        (3, "Heats up while recording video."),
    ], "Camera-focused phone.")
add("S03", "smartphone", "Orbit", "Orbit Max Power 6",
    phone("Snapdragon 6 Gen 1", "8GB", "128GB", 50, False, 6000, 33, 120, 6.78), [18999, 19499], 4.1, 5400, [
        (5, "Battery is amazing, easily two days."),
        (3, "Camera is average in low light."),
        (4, "Good value phone."),
    ], "Big-battery budget phone.")
add("S04", "smartphone", "Zenbyte", "Zenbyte Nova Pro 5G",
    phone("Snapdragon 8 Gen 2", "12GB", "256GB", 50, True, 5400, 100), [34999], 4.6, 760, [
        (5, "Flagship performance and excellent camera."),
        (5, "Charges incredibly fast and the display is superb."),
        (4, "A bit expensive but worth it."),
    ], "Near-flagship model.")
add("S05", "smartphone", "Aurelia", "Aurelia One Lite",
    phone("Dimensity 6080", "6GB", "128GB", 48, False, 5000, 18, 90), [12999], 3.8, 3300, [
        (4, "Good value for basic use."), (2, "Slow charging and laggy sometimes."), (4, "Battery is good."),
    ], "Entry-level phone.")
add("S06", "smartphone", "Vertex", "Vertex Snap X",
    phone("Dimensity 7200", "8GB", "256GB", 108, False, 5000, 45), [23999, 24999], 3.9, 640, [
        (4, "Daylight photos are detailed."),
        (2, "Camera struggles at night despite the megapixels."),
        (3, "Software has bloatware and occasional bugs."),
    ], "High-resolution sensor without stabilisation.")
add("S07", "smartphone", "Kestrel", "Kestrel Swift 5",
    phone("Snapdragon 7s Gen 2", "8GB", "256GB", 50, True, 5100, 67), [25999], None, None, [],
    "New listing with no reviews yet in the sample set.", overrides={0: {"warranty_months": None}})

# ---------------------------------------------------------------- headphones
def cans(kind, wireless, anc, hours, driver, mic=True, multipoint=False):
    return {"form_factor": kind, "wireless": wireless, "anc": anc, "battery_hours": hours,
            "driver_mm": driver, "microphone": mic, "multipoint": multipoint}


add("H01", "headphones", "Sonik", "Sonik Hush 700",
    cans("over-ear", True, True, 40, 40, True, True), [7999, 8499], 4.4, 3200, [
        (5, "Noise cancellation is excellent for the price."),
        (4, "Comfortable for long sessions and battery lasts a week."),
        (4, "Sound is balanced. Mic quality is average on calls."),
    ], "ANC over-ear with multipoint.")
add("H02", "headphones", "Sonik", "Sonik Buds Air",
    cans("in-ear", True, True, 28, 11), [3499], 4.0, 8700, [
        (4, "Good sound and compact case."),
        (3, "Left bud sometimes disconnects."),
        (3, "Connection drops now and then."),
    ], "True wireless earbuds.")
add("H03", "headphones", "Lumina", "Lumina Studio 50",
    cans("over-ear", False, False, 0, 50, False), [5999], 4.6, 410, [
        (5, "Superb sound quality and very comfortable."),
        (5, "Detailed audio, great for editing."),
        (4, "No microphone, wired only."),
    ], "Wired reference headphones.")
add("H04", "headphones", "Orbit", "Orbit Bass 450",
    cans("on-ear", True, False, 35, 32), [1999, 2199], 3.9, 12000, [
        (4, "Strong bass and good battery."), (2, "Build feels cheap and the hinge cracked."),
        (4, "Good value."),
    ], "Budget wireless on-ear.")
add("H05", "headphones", "Aurelia", "Aurelia Quiet Pro",
    cans("over-ear", True, True, 55, 40, True, True), [14999], 4.7, 560, [
        (5, "Outstanding noise cancellation and comfort."),
        (5, "Battery life is incredible and calls are clear."),
        (4, "Expensive but excellent."),
    ], "Premium ANC headphones.")
add("H06", "headphones", "Vertex", "Vertex Game Pulse",
    cans("over-ear", False, False, 0, 53, True), [2799], None, None, [],
    "Wired gaming headset; no review data in the sample set.")

# ---------------------------------------------------------------- monitors
def screen(size, res, hz, panel, ms, srgb, height, usbc):
    specs = {"size": size, "resolution": res, "refresh_rate": f"{hz}Hz", "panel": panel,
             "response_ms": ms, "height_adjustable": height, "usb_c": usbc}
    if srgb:
        specs["srgb_pct"] = srgb
    return specs


add("M01", "monitor", "Lumina", "Lumina View 27Q",
    screen(27, "QHD", 165, "IPS", 1, 99, True, True), [22999, 23999], 4.5, 720, [
        (5, "Sharp display and accurate colours, great for coding."),
        (4, "Smooth refresh rate for gaming. Speakers are weak."),
        (5, "Excellent value QHD monitor."),
    ], "27-inch QHD all-rounder.")
add("M02", "monitor", "Novatek", "Novatek Frame 24F",
    screen(24, "FHD", 100, "IPS", 4, 95, False, False), [8499, 8999], 4.2, 4100, [
        (4, "Good value for office work."), (3, "Stand is flimsy."), (4, "Colours are good for the price."),
    ], "Budget office monitor.")
add("M03", "monitor", "Kestrel", "Kestrel Rapid 27G",
    screen(27, "FHD", 240, "VA", 1, None, False, False), [16999], 4.0, 380, [
        (4, "Very smooth for gaming."), (2, "Noticeable smearing in dark scenes."), (3, "Stand is flimsy."),
    ], "High refresh gaming panel; sRGB coverage not stated.")
add("M04", "monitor", "Aurelia", "Aurelia Canvas 32U",
    screen(32, "4K", 60, "IPS", 5, 99, True, True), [31999], 4.6, 210, [
        (5, "Superb text clarity and colour accuracy."), (5, "USB-C single cable setup is great."),
        (4, "Only 60Hz."),
    ], "4K productivity display.")
add("M05", "monitor", "Vertex", "Vertex Arc 34W",
    screen(34, "3440x1440", 144, "VA", 1, 90, True, False), [35999], 4.3, 150, [
        (5, "Immersive ultrawide for multitasking."), (3, "Some smearing in dark scenes."),
    ], "34-inch curved ultrawide.", overrides={0: {"availability": "out_of_stock"}})

payload = {
    "data_mode": "demo",
    "notice": "Fictional sample data. Not real products, prices, sellers or reviews.",
    "products": products,
}
Path(__file__).with_name("demo_products.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
print(f"Wrote {len(products)} demo products")
