# Using Strix Pulse Monitor

The widget appears as a small frameless card. On first launch it stays **always
on top** on Windows, Linux and macOS; use the menu toggle to send it to the
desktop layer (normal windows then cover it). A saved desktop-layer choice is
remembered across launches.

| Action | How |
|---|---|
| Move it | Left-click and drag anywhere on the card |
| Resize it | Drag any of the four corners |
| Zoom it | Ctrl + mouse wheel (eased, 10 % per notch) |
| Pin / lock position | Click the pin button (locks moving; corner resizing still works) |
| Float above / desktop layer | Right-click the widget or tray icon → "Always on top" (checked = floats above; default on) |
| Hide to tray | Click ✕ |
| Show / hide again | Click the tray icon (on macOS, use the menu's **Show / Hide**) |
| About / GitHub | Right-click the widget or tray icon → About (version + fork link) |
| Exit completely | Right-click the tray icon → Exit |

> On a Wayland session the stacking hint is compositor-dependent; the X11
> session applies it through EWMH. On macOS there is no bottom hint: "off" is a
> normal-level tool window (visible on the desktop, but normal windows can cover
> it), while "on" stays above other windows even when the app is inactive.

## Window size and zoom

The card scales proportionally between **0.5× and 4×**, and the chosen size is
remembered across launches.

- **Ctrl + mouse wheel** changes the scale by **10 % per notch**, eased over
  about 320 ms. The card's top-left stays fixed, so only its size changes and it
  never moves sideways while zooming.
- **Drag a corner** to resize: both dimensions scale together, the opposite
  corner stays fixed. The grab zone reaches from the window edge to
  `SHADOW_PAD + clamp(14 × scale, 10, 24)` px inward, so the visible rounded
  corner itself is grabbable. The pin only locks moving, so a pinned widget can
  still be resized.
- **Text stops growing at 2×** even when the card is larger; below 1× the text
  shrinks along with the window. Row heights and bar thickness follow the
  window scale; all four bar tracks share the widest value column, so they keep
  one uniform length and fill the row at every zoom.

## What the rows mean

- **CPU / RAM / Storage** — percentage in use. The bar, the label and the
  tooltip share one source. On macOS the RAM row is the active + wired +
  compressed figure from `vm_stat` (what other system monitors report as
  in use) and the storage row equals Disk Utility's APFS container figure;
  Windows and Linux use psutil's numbers.
- **GPU** — utilisation (the bar) from NVIDIA/AMD plus VRAM used/total next to it,
  e.g. `8% 1.8/16G`; on macOS Apple Silicon it is utilisation plus the unified
  GPU memory allocation as used/total system RAM (not dedicated VRAM);
  **N/A** if no supported source.
- **NET** — live download / upload throughput.

## Settings

Window position, scale (`scale` key, 0.5–4.0), pin and layering state are
saved automatically and restored next launch:

- **Windows:** `%APPDATA%\PulseMonitor\settings.json`
- **Linux:** `~/.config/PulseMonitor/settings.json`
- **macOS:** `~/Library/Application Support/PulseMonitor/settings.json`

## Customization

Open `pulse_monitor.py` — the top has a **theme tokens** section (accent colors, background
opacity `BG`, refresh interval `REFRESH_MS`, and the widget width at 1×, which the zoom scales).
