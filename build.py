#!/usr/bin/env python3
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).parent
SVG_DIR = ROOT / "svg"
BUILD_DIR = ROOT / "build"
CURSORS_DIR = ROOT / "cursors"
SIZES = [24, 32, 48, 64]
THEME_NAME = "ghost-section9"


def check_deps():
    missing = [t for t in ("rsvg-convert", "xcursorgen") if shutil.which(t) is None]
    try:
        import PIL  # noqa: F401
    except ImportError:
        missing.append("Pillow (pip install --user Pillow)")
    if missing:
        print(f"Missing dependencies: {', '.join(missing)}", file=sys.stderr)
        print("Install with: sudo pacman -S xorg-xcursorgen librsvg && pip install --user Pillow", file=sys.stderr)
        sys.exit(1)


def load_aliases():
    return json.loads((ROOT / "aliases.json").read_text())


def main():
    check_deps()
    data = load_aliases()
    print(f"Loaded {len(data['designs'])} designs, {len(data['aliases'])} aliases.")


if __name__ == "__main__":
    main()
