# Changelog

All notable changes to Strix Pulse Monitor are documented here. Format:
[Keep a Changelog](https://keepachangelog.com/); versioning: [SemVer](https://semver.org/).

## [Unreleased]

## [1.1.2] - 2026-12-14

### Fixed
- **RAM bar disagreed with its own text — and both read off against the
  other monitors.** The fill used psutil's `vm.percent`
  (`(total - available)/total`, which counts purgeable/speculative pages
  as used) while the label showed `vm.used` (active+wired), so 8G/16G
  drew a ~60% bar; and `vm.used` cannot see the memory compressor, so it
  read low. An anonymous-page sum then overshot (it also counts inactive
  app pages). Bar, text and tooltip now derive from one platform seam:
  on macOS it parses `vm_stat` and reports active + wired +
  compressor-occupied bytes — the in-use figure other system monitors
  report; Windows/Linux keep psutil's `vm.used`.
- **macOS: DISK row showed the sealed system volume instead of the disk.**
  `disk_usage_totals()` summed statfs `used`, which for the root APFS
  mount counts only the read-only system snapshot (a few GB), while the
  data volume holding the real files was skipped. On macOS the row now
  uses `total - free` (statfs f_bavail is the shared container free pool),
  matching Disk Utility's container usage. Linux/Windows are unchanged.

## [1.1.1] - 2026-12-08

### Fixed
- **Windows: false "already running" notice at every login/restart.** The setup
  wizard created a `shell:startup` shortcut while the app also registered
  itself under `HKCU\...\Run`, so Windows launched two copies and the second
  one hit the single-instance guard. The HKCU Run value is now the only login
  entry: the installer no longer creates the shortcut (and removes a leftover
  one when upgrading), the tray toggle creates/removes the Run value and
  deletes the legacy shortcut, and the checkbox reflects the registry instead
  of the saved setting. macOS and Linux were already single-entry and are
  unchanged.
- **Uninstall leaves no login entry** — the uninstaller now deletes the
  `HKCU\...\Run` value, so the next login no longer tries to start a deleted
  executable.
- **Source runs no longer delete the installed app's login entry** — a source
  run registers `pythonw.exe` plus the script (matching the Linux/macOS
  entries) instead of removing the Run value.

### Changed
- **About card** — rebuilt as an instrument-panel poster: a painted PULSE
  wordmark with a cyan→violet gradient and halo, HUD corner brackets, an
  accent hairline, a monospace version chip, a licence tag and an outlined
  Close button. Still a fixed-size card; the name and version moved to
  distinct labels so the typography has a real hierarchy.
- **Menus** — **Pin** is now a checkable entry in the tray menu (it toggled
  silently before, showing no state), **Always on top / bottom** became the
  clearer **Always on top**, and the tray and widget menus now share the same
  grouping and order. All 13 locales updated for the renamed entry.

## [1.1.0] - 2026-12-02

### Added
- **macOS (Apple Silicon) support** — the widget runs natively with PySide6 as
  a menu-bar agent: `Qt.Tool` + `WA_MacAlwaysShowToolWindow` keeps it visible
  when the app is inactive, a template tray icon, a LaunchAgent for **Start on
  login** (`~/Library/LaunchAgents`), settings under
  `~/Library/Application Support/PulseMonitor`, native system fonts and
  AppleLanguages-based UI language detection.
- **macOS GPU utilisation** — unprivileged `ioreg` sampling of
  `IOAccelerator` → `PerformanceStatistics` → `Device Utilization %`, plus the
  unified-memory allocation (`In use system memory`) as used/total system RAM
  when the registry reports it. Unified memory is not labelled as VRAM; the row
  degrades to **N/A** when neither key is available.
- **macOS packaging** — `macos/build.sh` + `PulseMonitor.spec` build an
  `LSUIElement` `.app` and a DMG with an ad-hoc signature. Includes a
  Big Sur-style icon (`PulseMonitor.icns` + `make_icon.py` generator).
- **Platform seam** — all OS-specific decisions moved into `pulse_platform.py`
  (`config_dir`, autostart, window flags, fonts, disk/network/GPU data sources),
  with unit tests that run on every platform.

### Changed
- First launch now starts **always on top** on Windows, Linux and macOS. An
  existing saved `on_top: false` (desktop layer) is preserved.
- README is now Chinese-first (`README.md`) with an English copy
  (`README.en.md`), credits to the original project and a fork-vs-upstream
  summary.
- Linux/macOS no longer share an `os.name != "nt"` branch: macOS has its own
  configuration, autostart and window-layering paths. Windows and Linux
  behaviour is unchanged.
- macOS disk totals skip `/System/Volumes/*` so the APFS data volume is not
  counted twice; macOS network totals exclude loopback, VPN and AirDrop
  interfaces.
- macOS tray clicks no longer toggle visibility (the context menu opens on the
  same click); use the menu's **Show / Hide**.
- macOS desktop-widget mode now drops to the normal window level immediately at
  startup instead of floating above other apps until the first app switch.

## [1.0.4] - 2026-11-28

### Added
- **About dialog** — a new **About** entry in the tray menu and in the widget
  context menu shows the running version (`1.0.4`) and a clickable GitHub mark
  that opens the project fork
  (<https://github.com/quantumblow/strix-pulse-monitor>) in the default browser.
  The dialog is translated into all 13 UI languages.
- **Bundled GitHub mark** — the logo is a small PNG inlined in
  `pulse_monitor.py`, so the app still installs as one Python file plus the
  translation JSON and needs no extra asset.
- **Larger, fixed About window** — the About box is now locked in both
  dimensions at 690 px wide (1.5× the previous 460 px), with type scaled to
  match (42 px brand, 23 px version line, 20 px repository link) and a 90 px
  GitHub mark. The old fixed width let the window manager resize only the
  height; locking it and scaling the contents makes the version and link
  readable without a broken resize affordance.

### Changed
- **Longer meter bars** — the CPU / GPU / RAM / DISK tracks no longer reserve
  fixed `52 × scale` and `106 × scale` text columns. The label and value columns
  are measured from the actual text at the capped font size; all four rows share
  the widest value column, so the tracks keep one uniform length while starting
  just after the labels and stopping before the right-aligned values. This
  removes the empty gutters on both sides — most visible at 2×–4×, where the
  text stops growing while the card keeps scaling.
- Version defaults bumped to **1.0.4** in the `.deb` builder, the NSIS installer
  fallback and `build.bat`; the About dialog reads the new `APP_VERSION`
  constant.

## [1.0.3] - 2026-11-28

### Added
- **Window scaling (0.5×–4×)** — Ctrl + mouse wheel zooms in 10 % steps in
  place; the scale is saved as `scale` in `settings.json` (default 1.0) and
  restored on launch. Zoomed windows are nudged back inside the screen so the
  card can never grow out of reach.
- **Four-corner resizing** — drag any corner for a uniform resize that keeps the
  opposite corner anchored. The grab zone reaches from the window edge to
  `SHADOW_PAD + clamp(14 × scale, 10, 24)` px inward, so the rounded corner is
  grabbable, and Pin only locks *moving*: a pinned widget can still be resized.
- **Font scale cap** — text tracks the window when shrinking below 1× but stops
  growing at **2×**, while the card and its rows keep scaling up to 4×.
- **Scaling tests** — `tests/` covers scale math, settings validation,
  Ctrl+wheel, corner anchoring, the pin exception and persistence;
  `tests/README.md` documents the manual X11 pass (0.5/1/2/4 screenshots,
  four-corner cursors, geometry and restart).

### Changed
- **Smoother zoom and corner drags** — each scale change now applies size and
  position with a single `setGeometry` request instead of re-applying fixed-size
  constraints every frame, and the shadow layer count is capped at large
  scales. The root layout no longer constrains the top-level size, so a resize
  produces one native configure per frame instead of an extra minimum-size
  resize (which made the window appear to jump sideways). Wheel zoom keeps the
  card's top-left fixed and only changes its size, so no per-frame move can
  make it wobble.
- **Eased Ctrl+wheel zoom** — a wheel notch still adds exactly 10 %, but the
  card now eases to the new scale with smoothstep over roughly 320 ms instead
  of jumping in one frame. Smoothstep spreads the movement evenly across the
  frames; the previous exponential ease-out front-loaded most of a step into
  the first frame. Rapid notches retarget the same animation, and the final
  scale is persisted when it settles.
- Version defaults bumped to **1.0.3** in the `.deb` builder and the NSIS
  installer fallback (release builds still take the tag version).

## [1.0.2] - 2026-11-28

### Added
- **Window layering toggle** — a new "Always on top / bottom" item in the tray
  menu and the widget context menu switches between floating above normal
  windows (`WindowStaysOnTopHint`) and the previous desktop-level behaviour
  (`WindowStaysOnBottomHint`). On X11 the runtime switch is applied with an EWMH
  `_NET_WM_STATE` client message, because Qt only honours those flags when the
  native window is created. The choice is persisted as `on_top` in
  `settings.json` and restored on launch.

## [1.0.1] - 2026-11-28

### Added
- **GPU VRAM readout** — the GPU row now shows memory used/total next to
  utilisation (`8% 1.8/16G`), and the tray tooltip lists it too. NVIDIA comes
  from `nvidia-smi` `memory.used`/`memory.total`; AMD from
  `mem_info_vram_used`/`mem_info_vram_total` in the same sysfs directory as
  `gpu_busy_percent`. Windows GPU counters stay utilisation-only, and
  unsupported backends keep the old percentage-only row.

### Fixed
- **Autostart on Linux** — the tray toggle now creates/removes the XDG drop-in
  (`~/.config/autostart/strix-pulse-monitor.desktop`) instead of silently doing
  nothing outside Windows, and the menu entry reads **"Start on login"** rather
  than claiming Windows. The drop-in runs the interpreter the app is using
  rather than the launcher, because a login session's `PATH` often lacks the
  Python that has PySide6 (e.g. a conda install), and it is regenerated when
  out of date so older entries self-heal. The checkbox reflects what is on disk.
- **Windows installer version** — the NSIS installer now takes its version from
  the release tag (`PulseMonitor.nsi` default + `build.bat`/release workflow),
  so Apps & features no longer reports 1.0.0 for every release.

## [1.0.0] - 2026-07-10

### Added
- Initial public release of the PySide6 desktop widget: live CPU, GPU, RAM,
  storage and network rows in a frameless glass card, with tray menu and
  persistent position/pin state.
- **Native Linux support** — launcher, `.desktop` entry, `install.sh`/
  `uninstall.sh` (with `--autostart`), and a `.deb` builder.
- **Linux GPU utilisation** via AMD sysfs (`gpu_busy_percent`, no root); NVIDIA
  continues to work through `nvidia-smi`. Intel GPUs degrade gracefully to N/A.
- XDG-aware config directory on Linux (`~/.config/PulseMonitor`).
- Windows setup wizard: PyInstaller spec + `build.bat` + per-user NSIS installer
  (`PulseMonitor.nsi`) with optional desktop shortcut and "start with Windows".

### Changed
- Unified on the full PySide6 widget; the old **Pulse Lite** edition is
  superseded (its source was not recoverable and its features are a subset of
  this app).

### Security
- The Windows GPU-counter fallback invokes **PowerShell by absolute path**
  instead of a bare name (defense-in-depth against `%PATH%` hijacking). See
  `SECURITY.md`.
