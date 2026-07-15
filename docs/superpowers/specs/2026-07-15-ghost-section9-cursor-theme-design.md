# Ghost-Section9 XCursor Theme — Design

## Goal
A Linux XCursor theme (`ghost-section9`) inspired by Ghost in the Shell's
Section 9 HUD/targeting overlays: thin cyan tactical-reticle cursors on a
transparent field, installable via `~/.icons`.

## Non-goals
- No Windows `.cur/.ani` or CSS/web export — X11/Wayland XCursor only.
- No theming beyond cursors (no icon set, no GTK theme).
- No packaging for AUR/distro repos — local install script only.

## Palette
- Accent stroke: electric cyan `#00E5FF` on solid pointer bodies.
- Visibility core: ice cyan `#D9FFFF` for pointer bodies and open reticles.
- Open-line core: ice white, 18 SVG units, or 1.69px at the smallest 24px render.
- Open-line separation halo: opaque black, 40 SVG units, or 3.75px total at 24px.
- Reticle-only cursors remain transparent inside. Every cursor uses an ice-cyan
  core over a black halo; pointer-bearing cursors also use a solid body so the
  full theme remains visible on dark, light, and cyan UI surfaces.

## Repo layout
```
ghost-cursors/
  svg/                  # SVG masters, 256x256 canvas, one file per cursor
    pointer.svg
    text.svg
    wait_0.svg .. wait_3.svg      # animation frames
    progress_0.svg .. progress_3.svg
    crosshair.svg
    grab.svg
    grabbing.svg
    not-allowed.svg
    resize-n.svg resize-ne.svg   # s/e/w/se/sw/nw derived at build time by rotating these two
    help.svg
    move.svg
  build/                 # generated, gitignored: rendered PNGs + xcursorgen configs
  cursors/               # generated, gitignored: compiled XCursor binaries + symlink aliases
  aliases.json            # maps every standard X11 cursor name -> source design
  build.py                 # svg -> png (rsvg-convert) -> xcursor (xcursorgen)
  install.sh                # copies cursors/ + index.theme to ~/.icons/ghost-section9
  preview.py                 # composites all cursors on black bg into contact-sheet PNG
  index.theme
```

## Sizes
Rendered at 24, 32, 48, 64 px (covers standard + common HiDPI scaling). Hotspot
coordinates are defined once per design in `aliases.json`-adjacent per-icon
metadata and scaled proportionally per size at build time.

## Cursor designs
| Name | Design | Animated |
|---|---|---|
| pointer (default, left_ptr, arrow, top_left_arrow, ...) | HUD arrow, angular tip + trailing corner-bracket tick | no |
| text (xterm, ibeam) | vertical I-beam, small top/bottom caliper ticks | no |
| wait (watch) | rotating corner-bracket reticle, 4 frames @ 120ms | yes |
| progress (left_ptr_watch) | pointer + small rotating bracket badge, 4 frames @ 120ms | yes |
| crosshair | circle + tick-mark reticle | no |
| grab (openhand) / grabbing (closedhand) | open/closed bracket "claw" | no |
| not-allowed (no-drop, crossed_circle) | two crossing brackets over a circle | no |
| resize-n/s/e/w/ne/nw/se/sw (all sb_*, *_resize, size_*) | double chevrons along resize axis | no |
| help (question_arrow) | arrow + "?" in a small corner-bracket badge | no |
| move (fleur, size_all) | 4-way bracket cross | no |

`aliases.json` enumerates the full ~30 standard X11 names and maps each to one
of the ~13 unique designs above, so every name a toolkit (GTK/Qt/browser)
looks up resolves to a themed cursor instead of falling back to the system default.

## Build pipeline
1. `build.py` reads `aliases.json` for hotspot + size list per design.
2. For each unique SVG (and each animation frame), shell out to
   `rsvg-convert -w <size> -h <size> svg/<name>.svg -o build/<name>_<size>.png`.
   The 6 rotated resize variants (s/e/w/se/sw/nw) are produced by rotating the
   rendered `resize-n`/`resize-ne` PNGs 90°/180°/270° with Pillow — no extra
   SVG masters needed, and hotspot coordinates rotate with the same transform.
3. Write an xcursorgen config per design: lines of
   `<size> <xhot> <yhot> <png-path> [<delay-ms>]` (delay only for animated names).
4. Shell out to `xcursorgen build/<name>.config cursors/<name>` to produce the
   compiled binary.
5. For every alias in `aliases.json` pointing at an already-built design,
   create a symlink `cursors/<alias> -> <design>` instead of rebuilding.
6. Write `cursors/index.theme` with `[Icon Theme]` / `Name=ghost-section9`.

Dependencies: `rsvg-convert` (present), `xorg-xcursorgen` (user will install
manually — not present yet), Python `Pillow` (for resize-variant rotation and
`preview.py` compositing). `build.py` checks all three on startup and exits
with an install hint if missing, rather than failing deep in the pipeline.

## Install
`install.sh` copies `cursors/` (including `index.theme`) to
`~/.icons/ghost-section9/`. No sudo, no system-wide install path, since this
is a personal theme.

## Verification
No unit-testable logic — this is a visual asset pipeline. Verification is:
1. `build.py` exits 0 and produces every file `aliases.json` expects
   (a post-build check in the script itself: assert every alias name has a
   corresponding file/symlink in `cursors/`).
2. `preview.py` composites every unique design (all frames of animated ones)
   on a black background into one contact-sheet PNG for visual review without
   installing/switching the live cursor theme.
3. Manual: `install.sh`, then `gsettings set org.gnome.desktop.interface
   cursor-theme ghost-section9` (or hyprland/KDE equivalent) and visually
   confirm on the live desktop.

## Open risk
`xorg-xcursorgen` is not yet installed on this machine. User will install it
themselves (`sudo pacman -S xorg-xcursorgen`) before running `build.py`.
