# Tests

## Automated

```bash
python -m pytest tests -q
```

Requires Python 3.10+, PySide6 and psutil. The widget tests force Qt's
**offscreen** platform (see `conftest.py`) so they never depend on a window
manager, a tray or the current desktop session; `DISPLAY` is not needed.

- `test_scaling.py` — pure helpers: the 0.5–4.0 clamp, wheel-step math, the 2×
  font cap, the `clamp(14 × scale, 10, 24)` grip plus the shadow margin, corner hit-testing, uniform
  drag math, opposite-corner anchoring, layout metrics and settings validation.
- `test_scaling_ui.py` — a real `PulseWidget` driven through its event
  handlers: Ctrl+wheel (step, in-place resize, clamping), font cap on the actual
  labels, the four corner cursors, resizing from every corner, Pin locking
  moving but not resizing, scale/position persistence across a reload, and the
  meter tracks sharing one uniform length at 0.5×–4×.
- `test_about.py` — the About dialog: semver version, the locked larger size,
  the GitHub mark and its link, and the About entry in the tray menu.

## Manual X11 pass

The automated tests cannot cover window-manager behaviour. The v1.0.3 release
was checked on a real X11 session with `xdotool` + ImageMagick against a
throw-away config:

```bash
CFG=$(mktemp -d)
XDG_CONFIG_HOME="$CFG" python3 pulse_monitor.py &
```

1. **Scales** — with the pointer over the card, Ctrl+wheel up four notches gives
   `scale: 1.4` in `$CFG/PulseMonitor/settings.json` and the window's top-left
   does not move; scrolling down clamps at `0.5`, scrolling up clamps at `4.0`. Capture the window at 0.5/1/2/4 by
   writing `"scale"` into `settings.json` before launch and compare the physical
   size with `layout_metrics(scale)`.
2. **Corners** — grab each corner: the cursor becomes a diagonal resize cursor,
   both dimensions scale together and the opposite corner does not move. The
   zone starts at the window edge and reaches 10/14/24 px past the shadow margin
   at 0.5×/1×/2×+, so the rounded corner itself works.
3. **Pin** — with Pin on, dragging the body does not move the card, but dragging
   a corner still resizes it.
4. **Persistence** — restart the app: `scale`, `x`, `y` and the resulting window
   geometry are restored from `settings.json`.
5. **Screenshots** — `import -window <id> shot.png` then
   `convert shot.png -background '#343a46' -flatten shot-flat.png` (the card is
   translucent, so flatten it before sharing).

## Manual macOS pass

Run once on each test Mac (M4 Air and M4 Pro, macOS 15+) from a throw-away
profile:

```bash
CFG=$(mktemp -d)
PULSE_CONFIG_DIR="$CFG/PulseMonitor" \
PULSE_AUTOSTART_PATH="$CFG/LaunchAgents/com.strix.pulsemonitor.plist" \
python3 pulse_monitor.py
```

1. **Stays visible** — switch to another app; the widget must not disappear
   (`Qt.Tool` + `WA_MacAlwaysShowToolWindow`). Switch back: position and scale
   unchanged.
2. **Stacking** — with **Always on top** off, another app's window should cover
   the card after activating it; with the toggle on, the card stays above it.
3. **Spaces / fullscreen** — switch Spaces, enter/leave fullscreen, open Mission
   Control and Stage Manager. Note whether the card follows; all-Spaces
   pinning is not part of the first release.
4. **First click** — click the card while another app is active; it should start
   dragging immediately, not just activate the app.
5. **Tray** — the menu-bar icon is a monochrome template in light and dark menu
   bars; clicking it opens the menu without hiding the widget. **Show / Hide**
   works; **Start on login** writes the LaunchAgent plist.
6. **Retina** — at default and scaled resolutions the card and text are sharp;
   no double shadow or black corners.
7. **Data** — CPU/RAM/disk/network against the platform's own tools: RAM is
   the active+wired+compressed figure from `vm_stat` (other monitors' in-use
   number; Activity Monitor's own "Memory Used" counts differently, expect a
   small divergence); the disk total is one APFS container (not twice); VPN
   traffic is not double-counted. GPU shows a percentage under Metal load and
   **N/A** when `ioreg` has no `Device Utilization %`.
8. **LaunchAgent** — log out/in with **Start on login** enabled; the widget
   starts. Disable it and confirm the plist is removed.
9. **Gatekeeper** — download the DMG in a fresh user account; the documented
   Right-click → Open / Open Anyway flow works.
10. **Long run** — leave it running 8–24 h; no growth in memory or CPU from the
    polling threads.
