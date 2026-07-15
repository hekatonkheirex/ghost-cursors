#!/usr/bin/env python3
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
BUILD_DIR = ROOT / "build"

CELL = 96
COLS = 5
FONT_MARGIN = 4
BACKGROUNDS = ((5, 8, 10), (245, 248, 250), (0, 229, 255))


def collect_preview_frames(aliases):
    frames = []
    for name, spec in aliases["designs"].items():
        png = BUILD_DIR / f"{name}_32.png"
        if not png.exists() and spec.get("svg_frames"):
            png = BUILD_DIR / f"{name}_0_32.png"
        if png.exists():
            frames.append((name, png))
    return sorted(frames)


def main():
    aliases = json.loads((ROOT / "aliases.json").read_text())
    frames = collect_preview_frames(aliases)
    assert len(frames) == len(aliases["designs"]), (
        f"expected {len(aliases['designs'])} designs, found {len(frames)} PNGs"
    )
    rows = (len(frames) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * CELL, rows * CELL), "black")
    draw = ImageDraw.Draw(sheet)
    for i, (name, png) in enumerate(frames):
        col, row = i % COLS, i // COLS
        x, y = col * CELL, row * CELL
        band_width = CELL // len(BACKGROUNDS)
        for band, color in enumerate(BACKGROUNDS):
            left = x + band * band_width
            right = x + CELL if band == len(BACKGROUNDS) - 1 else left + band_width
            draw.rectangle((left, y, right - 1, y + 63), fill=color)
        with Image.open(png).convert("RGBA") as im:
            for band in range(len(BACKGROUNDS)):
                cursor_x = x + band * band_width + (band_width - im.width) // 2
                sheet.paste(im, (cursor_x, y + 16), im)
        draw.text((x + 4, y + CELL - 16), name, fill="white")
    out = ROOT / "preview.png"
    sheet.save(out)
    print(f"Wrote {out} ({len(frames)} designs, {COLS}x{rows} grid)")


if __name__ == "__main__":
    main()
