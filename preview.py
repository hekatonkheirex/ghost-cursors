#!/usr/bin/env python3
import json
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
BUILD_DIR = ROOT / "build"

CELL = 96
COLS = 5
FONT_MARGIN = 4


def collect_preview_frames():
    aliases = json.loads((ROOT / "aliases.json").read_text())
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
    frames = collect_preview_frames()
    assert len(frames) == len(aliases["designs"]), (
        f"expected {len(aliases['designs'])} designs, found {len(frames)} PNGs"
    )
    rows = (len(frames) + COLS - 1) // COLS
    sheet = Image.new("RGB", (COLS * CELL, rows * CELL), "black")
    draw = ImageDraw.Draw(sheet)
    for i, (name, png) in enumerate(frames):
        col, row = i % COLS, i // COLS
        x, y = col * CELL, row * CELL
        with Image.open(png).convert("RGBA") as im:
            sheet.paste(im, (x + (CELL - im.width) // 2, y + FONT_MARGIN), im)
        draw.text((x + 4, y + CELL - 16), name, fill="white")
    out = ROOT / "preview.png"
    sheet.save(out)
    print(f"Wrote {out} ({len(frames)} designs, {COLS}x{rows} grid)")


if __name__ == "__main__":
    main()
