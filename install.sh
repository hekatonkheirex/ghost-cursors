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
