# macOS

Strix Pulse Monitor runs natively on Apple Silicon (arm64) with PySide6. The
app is a menu-bar agent: no Dock icon, no Dock menu, no network access and no
elevated privileges.

## From source (development)

Use Python 3.10+ (python.org or Homebrew; the system Python 3.9 is too old):

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python pulse_monitor.py
```

This is the quickest smoke test. The Dock will show Python while running from
source; build the `.app` below for the menu-bar-only experience.

## Build the app

```bash
./macos/build.sh 1.1.2
# -> macos/dist/Strix Pulse Monitor.app
# -> macos/dist/Strix-Pulse-Monitor-1.1.2.dmg
```

The script installs PySide6 and PyInstaller into the active Python
environment, builds an `LSUIElement` app bundle, ad-hoc signs it and (when
`hdiutil` is available) creates a DMG.

## Gatekeeper

Ad-hoc signing is enough for the machine that built it. A downloaded build has
the quarantine attribute and is not notarized, so macOS shows "unidentified
developer" or "damaged":

- Right-click the app -> **Open** -> **Open** again, or
- System Settings -> Privacy & Security -> **Open Anyway**, or
- `xattr -dr com.apple.quarantine "/Applications/Strix Pulse Monitor.app"`

For a warning-free public release, sign with a Developer ID Application
certificate and notarize with `notarytool` + `stapler`. That requires a paid
Apple Developer Program membership; the build script deliberately does not
require it.

## What works on macOS

- CPU and network rates via psutil. RAM is reported from `vm_stat`
  (active + wired + compressed bytes) — the in-use figure other system
  monitors show; simple sums overshoot by counting inactive app pages, and
  psutil's own figure cannot see the memory compressor.  Both fall back to
  psutil if `vm_stat` is unavailable.
- Disk usage: helper volumes under `/System/Volumes` are skipped so the boot
  container is not counted twice. Each mount reports the container usage via
  `total - free` (statfs `f_bavail` is the shared free pool) — the figure
  Disk Utility shows. External volumes under `/Volumes` are included.
- GPU utilisation: read from `ioreg`'s `IOAccelerator` statistics without root.
  This is an undocumented, poll-based source; if the key is unavailable the row
  degrades to **N/A**. Apple Silicon uses unified memory: when the registry
  reports `In use system memory`, the row shows that allocation next to the
  percentage (used/total system RAM). It is not a dedicated VRAM figure.
- Start on login: a per-user LaunchAgent at
  `~/Library/LaunchAgents/com.strix.pulsemonitor.plist`, written from the
  running interpreter/app path. It takes effect at the next login.
- Tray menu: the menu-bar icon is a template image; single-click opens the menu
  (use **Show / Hide** there — clicking the icon itself no longer toggles the
  widget). The widget starts always on top; turn the toggle off for the
  normal-level desktop mode.

## Icon

The `.app` icon is `PulseMonitor.icns`; its 1024 px master is
`icon-master.png`. To redesign it, edit `make_icon.py` and run:

```bash
python3 macos/make_icon.py          # writes icon.iconset/ + icon-master.png
# on macOS this also writes PulseMonitor.icns via iconutil.
# elsewhere, compose the iconset manually:
pip install icnsutil
python3 -m icnsutil compose -f macos/PulseMonitor.icns \
  macos/icon.iconset/*.png
```

macOS's `iconutil` is used automatically when `make_icon.py` runs there.

## Files

| Path | Purpose |
|---|---|
| `~/Library/Application Support/PulseMonitor/settings.json` | position, scale, pin, language |
| `~/Library/Application Support/PulseMonitor/pulse.lock` | single-instance lock |
| `~/Library/LaunchAgents/com.strix.pulsemonitor.plist` | start-on-login entry |

Uninstall by deleting the app and those two locations, and unticking **Start on
login** first (or delete the plist).

## Notes

- Minimum macOS for the currently pinned PySide6 6.x wheel is 13.0. If support
  for macOS 12 is required, pin PySide6 6.9.x and adjust
  `LSMinimumSystemVersion` in `PulseMonitor.spec`.
- The app does not need Screen Recording, Accessibility or Input Monitoring
  permissions.
