#!/usr/bin/env python3
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

SVG_DIR = Path(__file__).parent / "svg"


def validate_all():
    errors = []
    files = sorted(SVG_DIR.glob("*.svg"))
    if not files:
        errors.append("no SVG files found in svg/")
    for f in files:
        try:
            root = ET.parse(f).getroot()
        except ET.ParseError as e:
            errors.append(f"{f.name}: not well-formed XML ({e})")
            continue
        if not root.tag.endswith("svg"):
            errors.append(f"{f.name}: root element is not <svg>")
        if root.get("viewBox") != "0 0 256 256":
            errors.append(f"{f.name}: viewBox is {root.get('viewBox')!r}, expected '0 0 256 256'")
    return errors


if __name__ == "__main__":
    errs = validate_all()
    if errs:
        for e in errs:
            print(f"FAIL: {e}", file=sys.stderr)
        sys.exit(1)
    print(f"OK: {len(list(SVG_DIR.glob('*.svg')))} SVG files valid.")
