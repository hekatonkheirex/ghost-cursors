# Ghost-Section9 Cursor Theme Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build and install a Linux XCursor theme (`ghost-section9`) with Section-9-HUD-styled, cyan-on-transparent cursors, including an animated wait/progress spinner.

**Architecture:** Hand-authored SVG masters (256×256 viewBox) → `rsvg-convert` rasterizes to PNG at 4 sizes → Pillow derives rotated resize variants → `xcursorgen` compiles PNG+hotspot configs into XCursor binaries → symlinks fan the ~14 unique binaries out to the full ~30 standard X11 cursor names → `install.sh` copies the result to `~/.icons/ghost-section9`.

**Tech Stack:** Python 3 stdlib + Pillow (image rotate/composite), `rsvg-convert` (SVG→PNG), `xorg-xcursorgen` (PNG→XCursor binary). No new Python packages beyond Pillow.

## Global Constraints
- Stroke color: `#00E5FF` (electric cyan), fill: none, everywhere — from spec.
- SVG masters: 256×256 viewBox, one file per unique design (or per animation frame) — from spec.
- Render sizes: 24, 32, 48, 64 px — from spec.
- Repo layout, dependencies, and design→alias mapping fixed by spec at `docs/superpowers/specs/2026-07-15-ghost-section9-cursor-theme-design.md`.
- No sudo in any script; `xorg-xcursorgen` install is the user's manual step (already deferred).
- **Naming fix vs. spec:** the spec's design row "pointer (default, left_ptr, ...)" is renamed to design key **`arrow`** in code, because X11 themes also define a separate standard cursor literally named `pointer` (the CSS link/hand cursor). Keeping the arrow design named `arrow` avoids a collision; `default`/`left_ptr`/etc. alias to `arrow`, while `pointer`/`hand2`/`pointing_hand` alias to the `grab` design.

---

### Task 1: Scaffolding — directories, alias map, dependency-checked build script skeleton

**Files:**
- Create: `aliases.json`
- Create: `build.py`
- Create: `svg/` (empty dir, populated in Tasks 2–3)
- Test: `validate_deps.sh` (manual dependency probe, not pytest — see step 3)

**Interfaces:**
- Produces: `aliases.json` schema — top-level keys `designs` (dict of design-name → `{svg, hot:[x,y]}` or `{svg_frames:[...], hot:[x,y], delay_ms:int}` or `{derive_from:str, rotate:int, hot:[x,y]}`) and `aliases` (dict of X11-cursor-name → design-name). `build.py` exposes `check_deps() -> None` (exits 1 on missing tool) and `load_aliases() -> dict`.

- [ ] **Step 1: Create `aliases.json`**

```json
{
  "designs": {
    "arrow":       { "svg": "arrow.svg", "hot": [20, 20] },
    "text":        { "svg": "text.svg", "hot": [128, 128] },
    "wait":        { "svg_frames": ["wait_0.svg", "wait_1.svg", "wait_2.svg", "wait_3.svg"], "hot": [128, 128], "delay_ms": 120 },
    "progress":    { "svg_frames": ["progress_0.svg", "progress_1.svg", "progress_2.svg", "progress_3.svg"], "hot": [20, 20], "delay_ms": 120 },
    "crosshair":   { "svg": "crosshair.svg", "hot": [128, 128] },
    "grab":        { "svg": "grab.svg", "hot": [128, 128] },
    "grabbing":    { "svg": "grabbing.svg", "hot": [128, 128] },
    "not-allowed": { "svg": "not-allowed.svg", "hot": [128, 128] },
    "help":        { "svg": "help.svg", "hot": [20, 20] },
    "move":        { "svg": "move.svg", "hot": [128, 128] },
    "resize-n":    { "svg": "resize-n.svg", "hot": [128, 128] },
    "resize-e":    { "derive_from": "resize-n", "rotate": 90, "hot": [128, 128] },
    "resize-ne":   { "svg": "resize-ne.svg", "hot": [128, 128] },
    "resize-nw":   { "derive_from": "resize-ne", "rotate": 90, "hot": [128, 128] }
  },
  "aliases": {
    "default": "arrow", "left_ptr": "arrow", "right_ptr": "arrow", "top_left_arrow": "arrow",
    "arrow": "arrow",
    "text": "text", "xterm": "text", "ibeam": "text",
    "wait": "wait", "watch": "wait",
    "progress": "progress", "left_ptr_watch": "progress",
    "crosshair": "crosshair", "cross": "crosshair",
    "grab": "grab", "openhand": "grab", "hand1": "grab", "hand2": "grab", "pointing_hand": "grab", "pointer": "grab",
    "grabbing": "grabbing", "closedhand": "grabbing", "dnd-none": "grabbing",
    "not-allowed": "not-allowed", "no-drop": "not-allowed", "crossed_circle": "not-allowed", "forbidden": "not-allowed",
    "help": "help", "question_arrow": "help", "whats_this": "help",
    "move": "move", "fleur": "move", "size_all": "move",
    "n-resize": "resize-n", "s-resize": "resize-n", "sb_v_double_arrow": "resize-n", "size_ver": "resize-n", "v_double_arrow": "resize-n",
    "e-resize": "resize-e", "w-resize": "resize-e", "sb_h_double_arrow": "resize-e", "size_hor": "resize-e", "h_double_arrow": "resize-e",
    "ne-resize": "resize-ne", "sw-resize": "resize-ne", "size_bdiag": "resize-ne", "fd_double_arrow": "resize-ne",
    "nw-resize": "resize-nw", "se-resize": "resize-nw", "size_fdiag": "resize-nw", "bd_double_arrow": "resize-nw"
  }
}
```

- [ ] **Step 2: Create `svg/` directory**

```bash
mkdir -p svg
```

- [ ] **Step 3: Write `build.py` skeleton with `check_deps` and `load_aliases`**

```python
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
```

- [ ] **Step 4: Verify skeleton runs (deps not required yet since only `check_deps`/`load_aliases` executed at import time in `main`)**

Run: `python3 build.py`
Expected: either prints `Loaded 14 designs, 30 aliases.` (if `rsvg-convert`/`xcursorgen`/Pillow all present) or exits 1 with a `Missing dependencies:` line naming exactly what's absent. Confirm the message names the right tool(s) — this is the script's only defensive check, so it must fire correctly before any pipeline work happens.

- [ ] **Step 5: Commit**

```bash
git add aliases.json build.py svg
git commit -m "Add alias map and build script skeleton"
```

---

### Task 2: Static SVG masters (10 designs) + validator

**Files:**
- Create: `svg/arrow.svg`, `svg/text.svg`, `svg/crosshair.svg`, `svg/grab.svg`, `svg/grabbing.svg`, `svg/not-allowed.svg`, `svg/help.svg`, `svg/move.svg`, `svg/resize-n.svg`, `svg/resize-ne.svg`
- Create: `validate_svg.py`

**Interfaces:**
- Consumes: none (pure asset files).
- Produces: 10 SVG files each with `viewBox="0 0 256 256"`, consumed by Task 4's `build.py` renderer via the `svg` key in `aliases.json`.

- [ ] **Step 1: Write the 10 static SVG masters**

`svg/arrow.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,190 L64,150 L96,222 L124,210 L94,138 L150,132 Z"
        fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M170,20 L210,20 L210,60" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
</svg>
```

`svg/text.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <line x1="128" y1="30" x2="128" y2="226" stroke="#00E5FF" stroke-width="10" stroke-linecap="round"/>
  <line x1="100" y1="30" x2="156" y2="30" stroke="#00E5FF" stroke-width="10" stroke-linecap="round"/>
  <line x1="100" y1="226" x2="156" y2="226" stroke="#00E5FF" stroke-width="10" stroke-linecap="round"/>
</svg>
```

`svg/crosshair.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <circle cx="128" cy="128" r="60" fill="none" stroke="#00E5FF" stroke-width="8"/>
  <line x1="128" y1="20" x2="128" y2="52" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
  <line x1="128" y1="204" x2="128" y2="236" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
  <line x1="20" y1="128" x2="52" y2="128" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
  <line x1="204" y1="128" x2="236" y2="128" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
</svg>
```

`svg/grab.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M80,60 L58,60 L58,196 L80,196" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M176,60 L198,60 L198,196 L176,196" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
</svg>
```

`svg/grabbing.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M108,72 L88,72 L88,184 L108,184" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M148,72 L168,72 L168,184 L148,184" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
</svg>
```

`svg/not-allowed.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <circle cx="128" cy="128" r="70" fill="none" stroke="#00E5FF" stroke-width="10"/>
  <line x1="68" y1="68" x2="112" y2="112" stroke="#00E5FF" stroke-width="10" stroke-linecap="round"/>
  <line x1="144" y1="144" x2="188" y2="188" stroke="#00E5FF" stroke-width="10" stroke-linecap="round"/>
</svg>
```

`svg/help.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,190 L64,150 L96,222 L124,210 L94,138 L150,132 Z"
        fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M168,20 L216,20 L216,68" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linecap="round"/>
  <text x="176" y="58" font-family="monospace" font-size="42" fill="#00E5FF">?</text>
</svg>
```

`svg/move.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M108,40 L128,16 L148,40" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M108,216 L128,240 L148,216" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M40,108 L16,128 L40,148" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M216,108 L240,128 L216,148" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <line x1="128" y1="60" x2="128" y2="196" stroke="#00E5FF" stroke-width="6"/>
  <line x1="60" y1="128" x2="196" y2="128" stroke="#00E5FF" stroke-width="6"/>
</svg>
```

`svg/resize-n.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M98,64 L128,34 L158,64" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M98,192 L128,222 L158,192" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <line x1="128" y1="76" x2="128" y2="180" stroke="#00E5FF" stroke-width="6"/>
</svg>
```

`svg/resize-ne.svg`:
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M148,58 L188,38 L168,78" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M108,198 L68,218 L88,178" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round"/>
  <line x1="98" y1="158" x2="158" y2="98" stroke="#00E5FF" stroke-width="6"/>
</svg>
```

- [ ] **Step 2: Write `validate_svg.py`**

```python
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
```

- [ ] **Step 3: Run validator, expect only the 10 files created so far to pass**

Run: `python3 validate_svg.py`
Expected: `OK: 10 SVG files valid.`

- [ ] **Step 4: Commit**

```bash
git add svg validate_svg.py
git commit -m "Add static SVG cursor masters and validator"
```

---

### Task 3: Animated SVG frames (wait ×4, progress ×4)

**Files:**
- Create: `svg/wait_0.svg`, `svg/wait_1.svg`, `svg/wait_2.svg`, `svg/wait_3.svg`
- Create: `svg/progress_0.svg`, `svg/progress_1.svg`, `svg/progress_2.svg`, `svg/progress_3.svg`

**Interfaces:**
- Consumes: none.
- Produces: 8 SVG files consumed by `build.py`'s `svg_frames` handling in Task 4.

- [ ] **Step 1: Write the 4 `wait_*.svg` frames (one corner bracket at full opacity, others dim, cycling clockwise TL→TR→BR→BL)**

`svg/wait_0.svg` (TL active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M48,80 L48,48 L80,48" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M176,48 L208,48 L208,80" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M208,176 L208,208 L176,208" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M80,208 L48,208 L48,176" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/wait_1.svg` (TR active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M48,80 L48,48 L80,48" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M176,48 L208,48 L208,80" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M208,176 L208,208 L176,208" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M80,208 L48,208 L48,176" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/wait_2.svg` (BR active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M48,80 L48,48 L80,48" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M176,48 L208,48 L208,80" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M208,176 L208,208 L176,208" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M80,208 L48,208 L48,176" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/wait_3.svg` (BL active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M48,80 L48,48 L80,48" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M176,48 L208,48 L208,80" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M208,176 L208,208 L176,208" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M80,208 L48,208 L48,176" fill="none" stroke="#00E5FF" stroke-width="10" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
</svg>
```

- [ ] **Step 2: Write the 4 `progress_*.svg` frames (small arrow + small corner-bracket badge in the bottom-right, same cycling pattern)**

`svg/progress_0.svg` (badge TL corner active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,150 L50,122 L74,178 L96,168 L72,112 L112,108 Z"
        fill="none" stroke="#00E5FF" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M170,190 L170,170 L190,170" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M210,170 L230,170 L230,190" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M230,210 L230,230 L210,230" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M190,230 L170,230 L170,210" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/progress_1.svg` (badge TR active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,150 L50,122 L74,178 L96,168 L72,112 L112,108 Z"
        fill="none" stroke="#00E5FF" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M170,190 L170,170 L190,170" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M210,170 L230,170 L230,190" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M230,210 L230,230 L210,230" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M190,230 L170,230 L170,210" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/progress_2.svg` (badge BR active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,150 L50,122 L74,178 L96,168 L72,112 L112,108 Z"
        fill="none" stroke="#00E5FF" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M170,190 L170,170 L190,170" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M210,170 L230,170 L230,190" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M230,210 L230,230 L210,230" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
  <path d="M190,230 L170,230 L170,210" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
</svg>
```

`svg/progress_3.svg` (badge BL active):
```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <path d="M20,20 L20,150 L50,122 L74,178 L96,168 L72,112 L112,108 Z"
        fill="none" stroke="#00E5FF" stroke-width="9" stroke-linejoin="round" stroke-linecap="round"/>
  <path d="M170,190 L170,170 L190,170" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M210,170 L230,170 L230,190" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M230,210 L230,230 L210,230" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="0.25"/>
  <path d="M190,230 L170,230 L170,210" fill="none" stroke="#00E5FF" stroke-width="8" stroke-linejoin="round" stroke-linecap="round" stroke-opacity="1"/>
</svg>
```

- [ ] **Step 3: Run validator, expect all 18 SVGs (10 static + 8 animated) to pass**

Run: `python3 validate_svg.py`
Expected: `OK: 18 SVG files valid.`

- [ ] **Step 4: Commit**

```bash
git add svg
git commit -m "Add animated wait/progress SVG frames"
```

---

### Task 4: Full `build.py` pipeline (render, rotate, compile, alias)

**Files:**
- Modify: `build.py` (replace `main()`, add rendering/rotation/compile functions)

**Interfaces:**
- Consumes: `aliases.json` schema from Task 1, SVG files from Tasks 2–3.
- Produces: `build/*.png` + `build/*.config`, `cursors/<name>` binaries for all 14 designs, `cursors/<alias>` symlinks for every remaining name in `aliases.json["aliases"]`, `cursors/index.theme`. Exposes `render_svg(svg_path, size, out_png)`, `rotate_png(src_png, degrees, out_png)`, `rotate_hot(hot, degrees, canvas=256) -> (x, y)`, `build_design(name, spec) -> Path` (returns xcursorgen config path), `compile_cursor(name, config_path)`.

- [ ] **Step 1: Replace `build.py` with the full pipeline**

```python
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
                h = rotate_hot(hot, rotate)
            elif len(frames) == 1:
                svg_path = SVG_DIR / frame_name
                out_png = BUILD_DIR / f"{name}_{size}.png"
                render_svg(svg_path, size, out_png)
                h = hot
            else:
                svg_path = SVG_DIR / frame_name
                out_png = BUILD_DIR / f"{name}_{i}_{size}.png"
                render_svg(svg_path, size, out_png)
                h = hot
            delay_part = f" {delay}" if delay else ""
            config_lines.append(f"{size} {h[0]} {h[1]} {out_png.name}{delay_part}")
    config_path = BUILD_DIR / f"{name}.config"
    config_path.write_text("\n".join(config_lines) + "\n")
    return config_path


def compile_cursor(name, config_path):
    CURSORS_DIR.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["xcursorgen", config_path.name, str((CURSORS_DIR / name).resolve())],
        check=True,
        cwd=BUILD_DIR,
    )


def write_index_theme():
    (CURSORS_DIR / "index.theme").write_text(f"[Icon Theme]\nName={THEME_NAME}\n")


def main():
    check_deps()
    data = load_aliases()
    designs = data["designs"]
    aliases = data["aliases"]

    BUILD_DIR.mkdir(exist_ok=True)
    if CURSORS_DIR.exists():
        shutil.rmtree(CURSORS_DIR)
    CURSORS_DIR.mkdir()

    # Non-derived designs first so derived ones can rotate their rendered PNGs.
    order = [n for n, s in designs.items() if not s.get("derive_from")]
    order += [n for n, s in designs.items() if s.get("derive_from")]

    for name in order:
        config_path = build_design(name, designs[name])
        compile_cursor(name, config_path)

    for alias, target in aliases.items():
        link_path = CURSORS_DIR / alias
        if link_path.exists() or link_path.is_symlink():
            continue
        link_path.symlink_to(target)

    write_index_theme()

    expected = set(aliases.keys()) | set(designs.keys())
    actual = {p.name for p in CURSORS_DIR.iterdir() if p.name != "index.theme"}
    missing = expected - actual
    assert not missing, f"Missing cursor outputs: {missing}"
    print(f"Built {len(actual)} cursor names ({len(designs)} unique designs) in {CURSORS_DIR}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Run the build and verify the assertion-backed count**

Run: `python3 build.py`
Expected: `Built <N> cursor names (14 unique designs) in .../cursors` with no `AssertionError` traceback (N = `len(set(aliases) | set(designs))`, computed from `aliases.json` — currently 14 designs ∪ 47 alias keys minus overlaps).

- [ ] **Step 3: Spot-check one animated cursor has 4 distinct frame files and correct delay**

Run: `grep 120 build/wait.config | wc -l`
Expected: `4` (one line per size × one frame per size... actually one active frame written per size in the loop, so 4 sizes → 4 lines total, each containing `120`). Confirm with: `cat build/wait.config` and visually check 4 lines, each `<size> 128 128 wait_<i>_<size>.png 120`.

- [ ] **Step 4: Spot-check a derived resize variant rotated correctly**

Run: `python3 -c "from PIL import Image; im=Image.open('build/resize-e_32.png'); print(im.size)"`
Expected: `(32, 32)` — confirms the derived PNG exists and is square (rotation preserved canvas since `expand=False`).

- [ ] **Step 5: Commit**

```bash
git add build.py
git commit -m "Implement full SVG-to-XCursor build pipeline"
```

(`build/` and `cursors/` are generated output — add a `.gitignore` before this commit if `git status` shows them as untracked clutter: `printf 'build/\ncursors/\n' > .gitignore && git add .gitignore`.)

---

### Task 5: Preview contact sheet

**Files:**
- Create: `preview.py`

**Interfaces:**
- Consumes: `build/*.png` (32px renders) produced by Task 4.
- Produces: `preview.png` — a grid contact sheet, one 32px cursor per cell on a black background, labeled with its design name.

- [ ] **Step 1: Write `preview.py`**

```python
#!/usr/bin/env python3
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).parent
BUILD_DIR = ROOT / "build"

CELL = 96
COLS = 5
FONT_MARGIN = 4


def collect_preview_frames():
    import json

    aliases = json.loads((ROOT / "aliases.json").read_text())
    frames = []
    for name, spec in aliases["designs"].items():
        png = BUILD_DIR / f"{name}_32.png"
        if png.exists():
            frames.append((name, png))
    return sorted(frames)


def main():
    frames = collect_preview_frames()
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
```

- [ ] **Step 2: Run it and verify output dimensions**

Run: `python3 preview.py`
Expected: `Wrote .../preview.png (14 designs, 5x3 grid)`

Run: `python3 -c "from PIL import Image; print(Image.open('preview.png').size)"`
Expected: `(480, 288)`

- [ ] **Step 3: Commit**

```bash
git add preview.py
git commit -m "Add cursor contact-sheet preview generator"
```

---

### Task 6: Install script

**Files:**
- Create: `install.sh`

**Interfaces:**
- Consumes: `cursors/` directory produced by Task 4's `build.py`.
- Produces: `$HOME/.icons/ghost-section9/` (or `$ICONS_DIR/ghost-section9` if `ICONS_DIR` env var set, for test isolation).

- [ ] **Step 1: Write `install.sh`**

```bash
#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST_ROOT="${ICONS_DIR:-$HOME/.icons}"
DEST="$DEST_ROOT/ghost-section9"

if [ ! -d "$SCRIPT_DIR/cursors" ]; then
    echo "error: $SCRIPT_DIR/cursors not found — run 'python3 build.py' first" >&2
    exit 1
fi

mkdir -p "$DEST_ROOT"
rm -rf "$DEST"
cp -r "$SCRIPT_DIR/cursors" "$DEST"
echo "Installed ghost-section9 to $DEST"
echo "Activate with: gsettings set org.gnome.desktop.interface cursor-theme ghost-section9"
echo "(or your DE/WM's equivalent cursor-theme setting)"
```

- [ ] **Step 2: Make executable and test into an isolated directory (not the real `~/.icons`)**

```bash
chmod +x install.sh
ICONS_DIR=/tmp/ghost-cursors-test-icons ./install.sh
```
Expected: `Installed ghost-section9 to /tmp/ghost-cursors-test-icons/ghost-section9` followed by the activation hint.

- [ ] **Step 3: Verify the test install has the full file set and clean up**

Run: `diff <(cd cursors && find . | sort) <(cd /tmp/ghost-cursors-test-icons/ghost-section9 && find . | sort)`
Expected: no output (directories identical).

Run: `rm -rf /tmp/ghost-cursors-test-icons`

- [ ] **Step 4: Commit**

```bash
git add install.sh
git commit -m "Add install script"
```

---

### Task 7: End-to-end verification and README

**Files:**
- Create: `README.md`

**Interfaces:**
- Consumes: everything from Tasks 1–6.
- Produces: a documented, reproducible one-command build (`python3 build.py`) and install (`./install.sh`) flow.

- [ ] **Step 1: Write `README.md`**

```markdown
# ghost-section9

A Ghost in the Shell–inspired Linux XCursor theme: thin cyan Section-9-HUD
reticles on a transparent field, with an animated targeting-lock wait/progress
spinner.

## Build

Requires `rsvg-convert`, `xorg-xcursorgen`, and Python's `Pillow`:

```bash
sudo pacman -S xorg-xcursorgen librsvg   # if not already installed
pip install --user Pillow
python3 validate_svg.py   # sanity-check the SVG masters
python3 build.py          # svg -> png -> XCursor binaries in cursors/
python3 preview.py        # renders preview.png, a contact sheet of every cursor
```

## Install

```bash
./install.sh
gsettings set org.gnome.desktop.interface cursor-theme ghost-section9
```

(GNOME shown above; KDE/Hyprland/etc. have their own cursor-theme setting —
point it at `ghost-section9`.)

## Design

See `docs/superpowers/specs/2026-07-15-ghost-section9-cursor-theme-design.md`
for the full design (palette, cursor list, alias mapping).
```

- [ ] **Step 2: Full clean-room rebuild to confirm reproducibility**

```bash
rm -rf build cursors preview.png
python3 validate_svg.py && python3 build.py && python3 preview.py
```
Expected: `OK: 18 SVG files valid.`, then `Built <N> cursor names (14 unique designs) in .../cursors`, then `Wrote .../preview.png (14 designs, 5x3 grid)` — no errors anywhere in the chain.

- [ ] **Step 3: Visually confirm via the preview**

Read: `preview.png` (open it, e.g. with the Read tool or an image viewer) — confirm all 14 cells show distinct cyan HUD glyphs on black, correctly labeled, none blank/corrupted.

- [ ] **Step 4: Commit**

```bash
git add README.md
git commit -m "Add README and confirm reproducible end-to-end build"
```
