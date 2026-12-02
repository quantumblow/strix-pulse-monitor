#!/usr/bin/env bash
# Build Strix Pulse Monitor.app (and a DMG) on macOS.
#   ./macos/build.sh [VERSION]
# Requires: macOS 13+, Xcode Command Line Tools, Python 3.10+.
# For an isolated toolchain:
#   python3 -m venv .venv && . .venv/bin/activate
set -euo pipefail

cd "$(dirname "$0")"
REPO="$(cd .. && pwd)"
VERSION="${1:-${PULSE_VERSION:-1.0.4}}"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "This script must run on macOS (codesign/hdiutil are required)." >&2
    exit 1
fi

python3 -m pip install --upgrade pip
python3 -m pip install -r "$REPO/requirements.txt" pyinstaller

# The .icns is committed; regenerate it (via Qt + iconutil) if it is missing.
if [[ ! -f PulseMonitor.icns ]]; then
    python3 make_icon.py
fi

PULSE_VERSION="$VERSION" python3 -m PyInstaller --noconfirm --clean \
    PulseMonitor.spec

APP="dist/Strix Pulse Monitor.app"
if [[ ! -d "$APP" ]]; then
    echo "Build failed: $APP not found" >&2
    exit 1
fi

# Local use: ad-hoc signature. Public distribution additionally needs a
# Developer ID identity + notarization (see macos/README.md).
codesign --force --deep --sign - "$APP"
codesign --verify --deep --strict "$APP"

DMG="dist/Strix-Pulse-Monitor-${VERSION}.dmg"
if command -v hdiutil >/dev/null 2>&1; then
    rm -rf dist/dmg
    mkdir -p dist/dmg
    cp -R "$APP" dist/dmg/
    ln -s /Applications dist/dmg/Applications
    hdiutil create -volname "Strix Pulse Monitor" -srcfolder dist/dmg \
        -ov -format UDZO "$DMG"
    rm -rf dist/dmg
fi

echo
echo "Built: $APP"
if [[ -f "$DMG" ]]; then
    echo "DMG:   $DMG"
fi
echo
echo "Local run: open \"$APP\""
echo "First launch of an unsigned/ad-hoc build: right-click -> Open, or"
echo "  System Settings -> Privacy & Security -> Open Anyway."
