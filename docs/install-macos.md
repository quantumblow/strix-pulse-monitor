# Installing Strix Pulse Monitor on macOS

## Requirements

- macOS 13 or newer (the current PySide6 wheel is built for macOS 13+).
- Apple Silicon or Intel; the released build is arm64 (Apple Silicon).
- No Administrator rights, Screen Recording, Accessibility or Input Monitoring
  permission is needed.

## From the DMG

1. Open `Strix-Pulse-Monitor-<version>.dmg`.
2. Drag **Strix Pulse Monitor** to **Applications**.
3. The build is ad-hoc signed but not notarized. On first launch macOS may say
   the developer cannot be verified:
   - Right-click the app → **Open** → **Open**, or
   - System Settings → Privacy & Security → **Open Anyway**, or
   - `xattr -dr com.apple.quarantine "/Applications/Strix Pulse Monitor.app"`.
4. The app runs as a menu-bar agent (no Dock icon). Click the menu-bar pulse
   icon and choose **Show / Hide**.

## From source

Use Python 3.10+ (python.org or Homebrew; the system Python is too old):

```bash
git clone https://github.com/quantumblow/strix-pulse-monitor
cd strix-pulse-monitor
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
python pulse_monitor.py
```

Running from source shows Python in the Dock; the source build is intended for
development and testing.

## Build the app

```bash
./macos/build.sh 1.1.0
open "macos/dist/Strix Pulse Monitor.app"
```

See [macos/README.md](../macos/README.md) for signing, Gatekeeper and
notarization notes.

## GPU notes

- **Apple Silicon:** GPU utilisation is read from the IORegistry
  (`IOAccelerator` → `PerformanceStatistics` → `Device Utilization %`) by
  `/usr/sbin/ioreg`. No root is required. The source is undocumented and poll
  based; if the key is absent the GPU row shows **N/A**.
- Apple Silicon uses **unified memory**: when ioreg reports `In use system memory`,
  the row shows that GPU allocation next to the percentage (used/total system
  RAM). It is not a dedicated VRAM figure.
- `powermetrics` would be the official source but requires root, so the app
  deliberately does not use it.

## Start on login

Tick **Start on login** in the menu-bar menu. The app writes:

`~/Library/LaunchAgents/com.strix.pulsemonitor.plist`

and the entry runs at the next login. The app owns that file: it is refreshed
from the current app path whenever the app starts, so moving the `.app` does not
leave a stale command behind. macOS may list the app under
**System Settings → General → Login Items & Extensions**; allow it there if the
background item was disabled.

## Window layering on macOS

macOS has no `WindowStaysOnBottomHint`. The widget starts **always on top**; turn
the **Always on top** toggle off to use the desktop layer. It then becomes a
normal-level tool window: it stays visible on the desktop, but normal windows can
cover it. It is not a true "below every window" desktop layer, and it is not
pinned to every Space in this release.

## Files

| Path | Purpose |
|---|---|
| `~/Library/Application Support/PulseMonitor/settings.json` | position, scale, pin, language |
| `~/Library/Application Support/PulseMonitor/pulse.lock` | single-instance lock |
| `~/Library/LaunchAgents/com.strix.pulsemonitor.plist` | start-on-login entry |

## Uninstall

1. Untick **Start on login** (or delete the LaunchAgent plist).
2. Quit the app from the menu-bar menu.
3. Move the app to the Trash and remove
   `~/Library/Application Support/PulseMonitor`.

## Verify the download

```bash
shasum -a 256 -c SHA256SUMS
```
