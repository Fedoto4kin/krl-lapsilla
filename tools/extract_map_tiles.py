"""Cut map-background motifs out of the select-game sheet into square tiles.

Source of truth for the crop boxes. Re-run from the repo root:

    python tools/extract_map_tiles.py

Each tile is a tight square: the ink plus the same kind of margin the sheet
uses between drawings, not a small stamp on a large empty canvas. `src_px`
in map_tiles.json is that square's size on the 1024-wide sheet; the map
scales tiles from it.
"""

import json
import os

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "docs", "art_refs", "ui_map_select_game.png")
OUT_DIR = os.path.join(ROOT, "app", "assets", "images", "common", "map_tiles")
CATALOG = os.path.join(ROOT, "app", "assets", "data", "map_tiles.json")

# Search window (x0, y0, x1, y1). Ink is tightened inside it.
# The lower deer on the sheet is the same stamp as "deer" and is not cut again.
MOTIFS = [
    ("sun", (590, 20, 770, 200)),
    ("bird", (330, 220, 480, 380)),
    ("pines_hill", (680, 275, 870, 500)),
    ("hill_water", (85, 445, 410, 645)),
    ("deer", (680, 645, 875, 835)),
    ("pines_pair", (90, 875, 285, 1105)),
    ("tracks", (105, 1095, 230, 1230)),
    ("hill_shore", (650, 1020, 970, 1200)),
    ("fish", (830, 1180, 1000, 1290)),
]


def tight_square(sheet, box):
    crop = sheet.crop(box)
    pixels = crop.load()
    w, h = crop.size
    xs, ys = [], []
    for y in range(h):
        for x in range(w):
            r, g, b = pixels[x, y][:3]
            if min(r, g, b) < 90:
                xs.append(x)
                ys.append(y)
    if not xs:
        raise RuntimeError(f"no ink in {box}")
    x0, x1 = min(xs), max(xs) + 1
    y0, y1 = min(ys), max(ys) + 1
    long_side = max(x1 - x0, y1 - y0)
    # Margin close to the sheet: a little air, not a second empty frame.
    pad = max(10, int(round(long_side * 0.10)))
    x0 = max(0, x0 - pad)
    y0 = max(0, y0 - pad)
    x1 = min(w, x1 + pad)
    y1 = min(h, y1 + pad)
    ink = crop.crop((x0, y0, x1, y1))
    side = max(ink.size)
    tile = Image.new("RGB", (side, side), (255, 255, 255))
    tile.paste(ink, ((side - ink.width) // 2, (side - ink.height) // 2))
    return tile


def main():
    sheet = Image.open(SOURCE).convert("RGB")
    os.makedirs(OUT_DIR, exist_ok=True)
    sizes = {}
    for name, box in MOTIFS:
        tile = tight_square(sheet, box)
        path = os.path.join(OUT_DIR, f"{name}.png")
        tile.save(path)
        sizes[name] = tile.size[0]
        print(f"{name}: {tile.size[0]} px")

    with open(CATALOG, encoding="utf-8") as f:
        catalog = json.load(f)
    for tile in catalog["tiles"]:
        if tile["id"] in sizes:
            tile["src_px"] = sizes[tile["id"]]
    with open(CATALOG, "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    main()
