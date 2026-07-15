# ghost-section9

A Ghost in the Shell–inspired Linux XCursor theme: ice-cyan Section-9-HUD
reticles, high-contrast pointers, and an animated targeting-lock wait/progress
spinner. Every cursor uses a black separation halo and a minimum 1.69 px
ice-white core at the 24 px base size, so its silhouette remains legible on
dark, light, and cyan surfaces.

## Build

Requires `rsvg-convert`, `xorg-xcursorgen`, and Python's `Pillow`:

```bash
sudo pacman -S xorg-xcursorgen librsvg   # if not already installed
pip install --user Pillow
python3 validate_svg.py   # sanity-check the SVG masters
python3 build.py          # svg -> png -> XCursor binaries in cursors/
python3 preview.py        # contact sheet on dark, light, and cyan surfaces
python3 tests/visibility_gate.py
python3 evals/pointer_visibility_eval.py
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
