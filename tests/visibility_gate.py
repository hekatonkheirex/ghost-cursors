#!/usr/bin/env python3
"""Fast structural regression gate for theme-wide cursor visibility."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
POINTER_SVGS = {"arrow.svg", "help.svg", *(f"progress_{i}.svg" for i in range(4))}


def pointer_layers(path: Path):
    root = ET.parse(path).getroot()
    paths = [node for node in root if node.tag.endswith("path")]
    return paths[:2]


def main() -> int:
    errors = []
    files = sorted((ROOT / "svg").glob("*.svg"))
    for path in files:
        name = path.name
        root = ET.parse(path).getroot()
        for node in root.iter():
            stroke = node.get("stroke")
            width = float(node.get("stroke-width", 0))
            if stroke == "#00E5FF" and node.get("fill") != "#D9FFFF":
                errors.append(f"{name}: cyan-only stroke lacks a high-visibility core")
            if stroke == "#000000" and width in {14, 16, 18}:
                errors.append(f"{name}: legacy separation halo is too narrow ({width:g})")

    for name in POINTER_SVGS:
        layers = pointer_layers(ROOT / "svg" / name)
        if len(layers) < 2:
            errors.append(f"{name}: missing pointer layers")
            continue
        halo, body = layers
        if halo.get("fill") != "#000000" or float(halo.get("stroke-width", 0)) < 28:
            errors.append(f"{name}: black halo must be filled and at least 28 SVG units")
        if body.get("fill") != "#D9FFFF" or body.get("stroke") != "#00E5FF":
            errors.append(f"{name}: pointer body must use ice-cyan fill and cyan edge")
        if float(body.get("stroke-width", 0)) > 14:
            errors.append(f"{name}: cyan edge is too wide to preserve the black halo")
        if halo.get("d") != body.get("d"):
            errors.append(f"{name}: halo and body geometry differ")
    if errors:
        print("\n".join(f"FAIL: {error}" for error in errors), file=sys.stderr)
        return 1
    print(
        f"OK: {len(files)} SVGs enforce the high-visibility core/halo contract; "
        f"{len(POINTER_SVGS)} pointer-bearing SVGs also have solid bodies."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
