"""Fetch freely-licensed dish photos from Wikimedia Commons.

Run once (needs Pillow):  python scripts/fetch_dish_photos.py
Writes app/static/img/dishes/<slug>.jpg (800x600, JPEG q80) and app/static/img/dishes/CREDITS.md.
Photos are only downloaded when the file is missing, so re-runs are cheap.
"""

from __future__ import annotations

import html
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image

API = "https://commons.wikimedia.org/w/api.php"
UA = "rupp-practicum-i/1.0 (student coursework; contact: group06)"
OUT = Path(__file__).resolve().parent.parent / "app" / "static" / "img" / "dishes"
SIZE = (800, 600)

# dish name as seeded -> (slug, Wikimedia Commons file title)
PHOTOS = {
    "Lok Lak Chicken": ("lok-lak-chicken", "File:Cambodian Lok Lak.jpg"),
    "Lok Lak Beef": ("lok-lak-beef", "File:Beef Lok Lak.jpg"),
    "Fish Amok": ("fish-amok", "File:Fish Amok with Rice.jpg"),
    "Khmer Red Curry": ("khmer-red-curry", "File:Cambodian chicken curry.jpg"),
    "Kuy Teav": ("kuy-teav", "File:Kuyteav.jpg"),
    "Vegetable Fried Rice": ("vegetable-fried-rice", "File:Vegetable Fried Rice.jpg"),
    "Grilled Chicken Rice": ("grilled-chicken-rice", "File:Grilled chicken with rice.jpg"),
    "Beef Skewers": ("beef-skewers", "File:Beef Kebab.jpg"),
    "Fresh Spring Rolls": ("fresh-spring-rolls", "File:Cambodian Fresh Spring Rolls.jpg"),
    "Fried Spring Rolls": ("fried-spring-rolls", "File:Fried Spring Rolls (54538849838).jpg"),
    "Papaya Salad": ("papaya-salad", "File:Khmer-style green papaya salad.jpg"),
    "Mango Sticky Rice": ("mango-sticky-rice", "File:Mango sticky rice served in Thailand.jpg"),
    "Coconut Ice Cream": ("coconut-ice-cream", "File:Coconut ice cream - Bangkok - 2017-05-23 (002).jpg"),
    "Cambodian Iced Coffee": ("cambodian-iced-coffee", "File:Iced Ipoh White Coffee.jpg"),
    "Iced Green Tea": ("iced-green-tea", "File:Glass of iced tea - Evan Swigart.jpg"),
    "Coconut Water": ("coconut-water", "File:Coconut Drink, Ubud, Bali, 20220822 1345 0126.jpg"),
}


def _get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for attempt in range(5):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return resp.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(5 * (attempt + 1))
    raise RuntimeError("unreachable")


def info(title: str) -> dict:
    params = {
        "action": "query",
        "format": "json",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "1200",
    }
    data = json.loads(_get(API + "?" + urllib.parse.urlencode(params)))
    pages = data["query"]["pages"]
    page = next(iter(pages.values()))
    if "imageinfo" not in page:
        raise SystemExit(f"missing on Commons: {title}")
    return page["imageinfo"][0]


def strip_tags(value: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", value or "")).strip()


def cover(img: Image.Image) -> Image.Image:
    """Centre-crop to 4:3 then resize, so every card has the same aspect."""
    img = img.convert("RGB")
    w, h = img.size
    target = SIZE[0] / SIZE[1]
    if w / h > target:
        new_w = int(h * target)
        img = img.crop(((w - new_w) // 2, 0, (w - new_w) // 2 + new_w, h))
    else:
        new_h = int(w / target)
        top = max(0, int((h - new_h) * 0.4))  # bias upward, food sits high in most shots
        img = img.crop((0, top, w, top + new_h))
    return img.resize(SIZE, Image.LANCZOS)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    credits = []
    for dish, (slug, title) in PHOTOS.items():
        dest = OUT / f"{slug}.jpg"
        meta = info(title)
        ext = meta.get("extmetadata", {})
        author = strip_tags(ext.get("Artist", {}).get("value", "")) or "unknown"
        licence = strip_tags(ext.get("LicenseShortName", {}).get("value", "")) or "see file page"
        page_url = meta.get("descriptionurl", "")
        if dest.exists() and dest.stat().st_size > 5000:
            print(f"skip  {slug}")
        else:
            raw = _get(meta["thumburl"])
            cover(Image.open(io.BytesIO(raw))).save(dest, "JPEG", quality=80, optimize=True)
            print(f"saved {slug} ({dest.stat().st_size // 1024} KB)")
        credits.append((dish, slug, title, author, licence, page_url))
        time.sleep(1)

    lines = [
        "# Dish photo credits",
        "",
        "All dish photos come from Wikimedia Commons and keep their original licences.",
        "They were downloaded, centre-cropped to 4:3 and resized to 800x600 by",
        "`scripts/fetch_dish_photos.py`; no other editing was done.",
        "",
        "| Dish | File | Author | Licence | Source |",
        "| --- | --- | --- | --- | --- |",
    ]
    for dish, slug, title, author, licence, url in credits:
        name = title.removeprefix("File:")
        lines.append(f"| {dish} | `{slug}.jpg` | {author} | {licence} | [{name}]({url}) |")
    (OUT / "CREDITS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote CREDITS.md with {len(credits)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())
