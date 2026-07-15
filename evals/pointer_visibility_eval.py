#!/usr/bin/env python3
"""Rendered quality eval for every cursor master on hostile UI colors."""

import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
BACKGROUNDS = {
    "dark": (5, 8, 10),
    "light": (245, 248, 250),
    "cyan": (0, 229, 255),
}


def linear(channel: int) -> float:
    value = channel / 255
    return value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4


def luminance(rgb) -> float:
    r, g, b = (linear(value) for value in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b) -> float:
    lighter, darker = sorted((luminance(a), luminance(b)), reverse=True)
    return (lighter + 0.05) / (darker + 0.05)


def evaluate(svg: Path, png: Path):
    subprocess.run(
        ["rsvg-convert", "-w", "24", "-h", "24", str(svg), "-o", str(png)],
        check=True,
    )
    cursor = Image.open(png).convert("RGBA")
    pixels = cursor.get_flattened_data() if hasattr(cursor, "get_flattened_data") else cursor.getdata()
    visible = [(r, g, b, a) for r, g, b, a in pixels if a >= 128]
    coverage = len(visible) / (cursor.width * cursor.height)
    failures = []
    minimum_coverage = 0.20 if svg.name in {"arrow.svg", "help.svg"} else 0.015
    if coverage < minimum_coverage:
        failures.append(f"coverage {coverage:.1%} is below {minimum_coverage:.1%}")

    results = []
    for name, background in BACKGROUNDS.items():
        contrasting = sum(contrast((r, g, b), background) >= 3 for r, g, b, _ in visible)
        ratio = contrasting / len(visible)
        results.append(f"{name}={ratio:.1%}")
        if ratio < 0.18:
            failures.append(f"{name} background has only {ratio:.1%} high-contrast cursor pixels")
    return coverage, results, failures


def main() -> int:
    failures = []
    files = sorted((ROOT / "svg").glob("*.svg"))
    with tempfile.TemporaryDirectory() as tmp:
        for svg in files:
            coverage, results, cursor_failures = evaluate(svg, Path(tmp) / f"{svg.stem}.png")
            print(f"{svg.name}: coverage={coverage:.1%}; contrast: {', '.join(results)}")
            failures.extend(f"{svg.name}: {failure}" for failure in cursor_failures)
    if failures:
        print("\n".join(f"FAIL: {failure}" for failure in failures))
        return 1
    print(f"PASS: all {len(files)} cursor masters remain measurable at 24px on dark, light, and cyan surfaces.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
