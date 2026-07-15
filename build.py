#!/usr/bin/env python3
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent
SVG_DIR = ROOT / "svg"
BUILD_DIR = ROOT / "build"
CURSORS_DIR = ROOT / "cursors"
THEME_CURSORS_DIR = CURSORS_DIR / "cursors"
SIZES = [24, 32, 48, 64]
THEME_NAME = "ghost-section9"
CANVAS = 256  # SVG viewBox is 0 0 256 256; "hot" values in aliases.json are in this space.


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


def render_svg(svg_path, size, out_png):
    out_png.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["rsvg-convert", "-w", str(size), "-h", str(size), str(svg_path), "-o", str(out_png)],
        check=True,
    )


def rotate_png(src_png, degrees, out_png):
    with Image.open(src_png) as im:
        im.rotate(-degrees, expand=False).save(out_png)


def rotate_hot(hot, degrees, canvas=256):
    x, y = hot
    cx = cy = canvas / 2
    x, y = x - cx, y - cy
    rad = math.radians(-degrees)
    nx = x * math.cos(rad) - y * math.sin(rad)
    ny = x * math.sin(rad) + y * math.cos(rad)
    return (round(nx + cx), round(ny + cy))


def scale_hot(hot, size, canvas=CANVAS):
    # ponytail: xcursorgen (and the Xcursor file spec) requires xhot/yhot < the
    # image's own pixel dimensions. "hot" in aliases.json is authored in the
    # 256x256 SVG canvas; scale it down to each render size or xcursorgen fails
    # silently (writes a truncated file, exits 1, no stderr) for every design
    # whose hot exceeds a render size (11/14 designs use hot~128, all fail at
    # every size <128 without this).
    return tuple(round(v * size / canvas) for v in hot)


def build_design(name, spec):
    hot = spec["hot"]
    derive = spec.get("derive_from")
    rotate = spec.get("rotate", 0)
    frames = spec.get("svg_frames") or ([spec["svg"]] if not derive else [None])
    delay = spec.get("delay_ms")
    config_lines = []
    for size in SIZES:
        for i, frame_name in enumerate(frames):
            if derive:
                src_png = BUILD_DIR / f"{derive}_{size}.png"
                out_png = BUILD_DIR / f"{name}_{size}.png"
                rotate_png(src_png, rotate, out_png)
                h = scale_hot(rotate_hot(hot, rotate), size)
            elif len(frames) == 1:
                svg_path = SVG_DIR / frame_name
                out_png = BUILD_DIR / f"{name}_{size}.png"
                render_svg(svg_path, size, out_png)
                h = scale_hot(hot, size)
            else:
                svg_path = SVG_DIR / frame_name
                out_png = BUILD_DIR / f"{name}_{i}_{size}.png"
                render_svg(svg_path, size, out_png)
                h = scale_hot(hot, size)
            delay_part = f" {delay}" if delay else ""
            config_lines.append(f"{size} {h[0]} {h[1]} {out_png.name}{delay_part}")
    config_path = BUILD_DIR / f"{name}.config"
    config_path.write_text("\n".join(config_lines) + "\n")
    return config_path


def compile_cursor(name, config_path):
    THEME_CURSORS_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["xcursorgen", config_path.name, str((THEME_CURSORS_DIR / name).resolve())],
        check=True,
        cwd=BUILD_DIR,
    )


def write_index_theme():
    (CURSORS_DIR / "index.theme").write_text(
        f"[Icon Theme]\nName={THEME_NAME}\nInherits=Adwaita\n"
    )


def main():
    check_deps()
    data = load_aliases()
    designs = data["designs"]
    aliases = data["aliases"]

    BUILD_DIR.mkdir(exist_ok=True)
    if CURSORS_DIR.exists():
        shutil.rmtree(CURSORS_DIR)
    THEME_CURSORS_DIR.mkdir(parents=True)

    # Non-derived designs first so derived ones can rotate their rendered PNGs.
    order = [n for n, s in designs.items() if not s.get("derive_from")]
    order += [n for n, s in designs.items() if s.get("derive_from")]

    for name in order:
        config_path = build_design(name, designs[name])
        compile_cursor(name, config_path)

    for alias, target in aliases.items():
        link_path = THEME_CURSORS_DIR / alias
        if link_path.exists() or link_path.is_symlink():
            continue
        link_path.symlink_to(target)

    write_index_theme()

    expected = set(aliases.keys()) | set(designs.keys())
    actual = {p.name for p in THEME_CURSORS_DIR.iterdir()}
    missing = expected - actual
    assert not missing, f"Missing cursor outputs: {missing}"
    print(f"Built {len(actual)} cursor names ({len(designs)} unique designs) in {THEME_CURSORS_DIR}")


if __name__ == "__main__":
    main()
