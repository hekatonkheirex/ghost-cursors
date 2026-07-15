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
