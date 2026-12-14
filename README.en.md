# Strix Pulse Monitor

> A lightweight, always-visible desktop system monitor: live CPU, GPU, RAM,
> storage and network readings in a frameless glass card. Always on top by
> default, fully offline, no telemetry.

[![License: MIT](https://img.shields.io/badge/License-MIT-informational.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-blue.svg)](#installation)
[![Security](https://img.shields.io/badge/security-hardened-success.svg)](SECURITY.md)

[简体中文](README.md) | **English**

![Strix Pulse Monitor — current UI with GPU memory](docs/screenshot.png)

## Credits: the original project

This project started as **[strix-tool/strix-pulse-monitor](https://github.com/strix-tool/strix-pulse-monitor)**.
Thanks to the original authors, maintainers and all contributors for the
foundation this work builds on.

This repository, **[quantumblow/strix-pulse-monitor](https://github.com/quantumblow/strix-pulse-monitor)**,
is a personal fork and is not the official strix-tool repository. Compared with
the original, this fork adds:

| Area | What this fork improves |
|---|---|
| **macOS support** | Native Apple Silicon build; menu-bar agent, LaunchAgent login item, `ioreg` GPU reading, unified-memory display; `.app`/DMG packaging and a Big Sur-style icon |
| **Window scaling** | 0.5×–4× proportional zoom with eased 10% Ctrl+wheel steps; four-corner resizing with text capped at 2× |
| **GPU memory** | NVIDIA / AMD VRAM used/total; on Apple Silicon, the GPU's unified-memory allocation |
| **Layering** | Switch between always-on-top and the desktop layer; first launch now defaults to on top |
| **About dialog** | Running version and a clickable GitHub icon |
| **Linux autostart** | Fixed XDG autostart entries, using the current interpreter and self-healing older entries |
| **UI details** | Longer meter tracks, shared value columns, steadier geometry while scaling |
| **Tests & build** | Cross-platform pytest, GitHub Actions (macOS tests + DMG build), and more complete release notes |

## Features

- **CPU / GPU / RAM / storage / network** readings, refreshed once a second.
- **Frameless glass card**: drag to move, Pin to lock, hide to the tray/menu bar.
- **On top by default**: floats above normal windows on first launch; switch to
  the desktop layer from the menu.
- **Free scaling**: 0.5×–4× with Ctrl+wheel or corner drags; text stops growing
  at 2× so a large card stays sharp.
- **Persistent state**: position, scale, pin, layering and language are saved;
  a single-instance guard prevents duplicates.
- **GPU support**: NVIDIA / AMD / Windows performance counters / macOS `ioreg`,
  with a graceful **N/A** fallback.
- **Consistent readouts**: the bar, its label and the tooltip share one
  source; on macOS RAM is the active + wired + compressed figure from
  `vm_stat` (compressed memory included) and storage matches Disk Utility
  (APFS container accounting).  Windows/Linux keep the psutil figures.
- **Offline and hardened**: no network, no telemetry, no admin rights. See
  [SECURITY.md](SECURITY.md).

## Installation

> Download the latest build from
> [Releases](https://github.com/quantumblow/strix-pulse-monitor/releases).
> macOS builds start with **v1.1.0**; the 1.0.x line has no macOS support.

### macOS (Apple Silicon)

Requires macOS 13+:

1. Download the `.dmg` and drag **Strix Pulse Monitor** into Applications.
2. If Gatekeeper blocks the first launch: right-click the app → **Open**, or go
   to **System Settings → Privacy & Security → Open Anyway**.
3. The app runs as a menu-bar agent (no Dock icon); click the pulse icon in the
   menu bar to open its menu.

From source:

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python pulse_monitor.py
```

Build the `.app` / DMG:

```bash
./macos/build.sh
open "macos/dist/Strix Pulse Monitor.app"
```

See [docs/install-macos.md](docs/install-macos.md) and
[macos/README.md](macos/README.md).

### Windows

Download **`Strix Pulse Monitor Setup.exe`** from
[Releases](https://github.com/quantumblow/strix-pulse-monitor/releases) and run
the wizard. Or run from source:

```bat
pip install -r requirements.txt
python pulse_monitor.py
```

> The build is not signed with a paid certificate, so SmartScreen may show
> "unknown publisher" on first run; choose **More info → Run anyway**. See
> [docs/install-windows.md](docs/install-windows.md).

### Linux (Ubuntu / Debian)

```bash
sudo apt install ./strix-pulse-monitor_<version>_all.deb   # from Releases
# or from source:
sudo ./linux/install.sh            # add --user for a per-user install
./linux/install.sh --user --autostart   # start with the desktop session
```

Requires `python3-psutil` and **PySide6** (`python3-pyside6.*` or
`pip install PySide6`). See [docs/install-linux.md](docs/install-linux.md).

## Usage

| Action | How |
|---|---|
| Move | Left-click and drag anywhere on the card |
| Resize | Drag any corner (proportional; opposite corner anchored) |
| Fine zoom | Ctrl + mouse wheel, 10% per notch, 0.5×–4× |
| Pin / lock | Click the pin button (locks moving; corners still resize) |
| On top / desktop layer | Right-click the card or tray/menu-bar icon → **Always on top** (checked = floats above, unchecked = desktop layer) |
| Hide | Click ✕ |
| Show / hide | Click the tray icon (on macOS, use the menu's **Show / Hide**) |
| About / GitHub | Right-click the card or tray icon → **About** |
| Quit | Right-click the tray/menu-bar icon → **Exit** |

First launch starts **on top** on all three platforms. An existing saved
"desktop layer" choice is preserved. macOS has no
`WindowStaysOnBottomHint`: with the toggle off the card is a normal-level tool
window, still visible on the desktop but coverable by normal windows.

## Start on login

- **macOS**: tick **Start on login** in the menu; this writes
  `~/Library/LaunchAgents/com.strix.pulsemonitor.plist` and takes effect at the
  next login.
- **Windows**: tick **Start on login** in the tray menu; this writes the
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` value and takes
  effect at the next login. Do not also put a shortcut in `shell:startup` —
  two entries start two copies and the second shows the "already running"
  notice.
- **Linux**: run `./linux/install.sh --user --autostart`, or use the tray menu.

## Requirements

| Component | Windows | Linux | macOS |
|---|---|---|---|
| Python 3.10+ | required when running from source | `python3` | `python3` (python.org / Homebrew) |
| PySide6 | `pip` | `python3-pyside6.*` / `pip` | `pip` (macOS 13+) |
| psutil | `pip` | `python3-psutil` | `pip` |

## GPU notes

- **NVIDIA**: utilisation and VRAM used/total via `nvidia-smi`.
- **AMD on Linux**: `gpu_busy_percent` and `mem_info_vram_*` from sysfs, no root.
- **Windows**: Intel/AMD utilisation via GPU performance counters (no VRAM).
- **Apple Silicon**: `ioreg` / `IOAccelerator` utilisation; when
  `In use system memory` is available, the row shows the GPU's unified-memory
  allocation as used/total system RAM. This is not dedicated VRAM.
- Any unavailable backend shows **N/A**; the app never requests elevation.

## Changelog

See [CHANGELOG.md](CHANGELOG.md). Recent highlights:

- **v1.1.2**: metric-basis fixes — every bar agrees with its label; on macOS
  RAM is the active + wired + compressed figure from `vm_stat` and storage
  matches Disk Utility (APFS container accounting).
- **v1.1.0**: macOS (Apple Silicon) support, on-top by default, unified-memory
  GPU reading, app icon.
- **v1.0.4**: About dialog, longer meter tracks.
- **v1.0.3**: 0.5×–4× window scaling, four-corner resize, 2× font cap.
- **v1.0.2**: always-on-top / desktop-layer toggle.
- **v1.0.1**: GPU VRAM reading, Linux autostart fix.

## Security & privacy

- No network connections; counters are read through local interfaces such as
  `psutil` and `vm_stat`.
- No administrator rights; on macOS no Screen Recording, Accessibility or Input
  Monitoring permission is required.
- Settings are validated and written atomically; GPU reads run on a daemon
  thread with timeouts.
- See [SECURITY.md](SECURITY.md).

## Contributing

Issues, documentation, translations and code are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md). Platform-specific logic lives in
`pulse_platform.py`; please add tests when adding a platform branch.

## License

[MIT](LICENSE). The original project remains copyright of its authors; this fork's
changes are released under the same license.
