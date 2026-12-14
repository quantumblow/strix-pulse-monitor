#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Platform seam for Strix Pulse Monitor.

Every operating-system decision lives in this module so ``pulse_monitor.py``
stays platform-agnostic.  Windows and Linux keep their existing behaviour;
macOS adds its own configuration directory, LaunchAgent autostart, window
flags and (optional) GPU reader.

The functions are deliberately small and free of global application state so
they can be unit-tested on any platform (see ``tests/test_platform.py``).
"""

from __future__ import annotations

import os
import plistlib
import re
import subprocess
import sys

import psutil
from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase
from PySide6.QtWidgets import QApplication

# ---------------------------------------------------------------------------
# OS detection
# ---------------------------------------------------------------------------
# ``os.name`` is "posix" on both Linux and macOS, which is exactly the trap
# this module exists to avoid.  Use these constants everywhere.
IS_WINDOWS = sys.platform == "win32"
IS_MACOS = sys.platform == "darwin"
IS_LINUX = not IS_WINDOWS and not IS_MACOS       # Linux and other POSIX

AUTOSTART_NAME = "Strix Pulse Monitor"
MACOS_LAUNCH_AGENT_LABEL = "com.strix.pulsemonitor"
WINDOWS_RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
WINDOWS_STARTUP_SHORTCUT = AUTOSTART_NAME + ".lnk"

MAC_IOREG = "/usr/sbin/ioreg"


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def config_dir() -> str:
    """Per-user settings directory.

    Honours ``PULSE_CONFIG_DIR`` so tests (and portable runs) never touch the
    real profile.  Otherwise: APPDATA on Windows, Application Support on
    macOS, XDG_CONFIG_HOME on Linux.
    """
    override = os.environ.get("PULSE_CONFIG_DIR")
    if override:
        return override
    if IS_WINDOWS:
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
        return os.path.join(base, "PulseMonitor")
    if IS_MACOS:
        base = os.path.expanduser("~/Library/Application Support")
        return os.path.join(base, "PulseMonitor")
    base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))
    return os.path.join(base, "PulseMonitor")


# ---------------------------------------------------------------------------
# Start on login
# ---------------------------------------------------------------------------
def autostart_path() -> str | None:
    """Path of the login entry, or None for the Windows registry backend."""
    override = os.environ.get("PULSE_AUTOSTART_PATH")
    if override:
        return override
    if IS_WINDOWS:
        return None
    if IS_MACOS:
        return os.path.join(os.path.expanduser("~/Library/LaunchAgents"),
                            MACOS_LAUNCH_AGENT_LABEL + ".plist")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config")
    return os.path.join(base, "autostart", "strix-pulse-monitor.desktop")


def windows_startup_shortcut_path() -> str:
    """Legacy Startup-folder entry written by the installer before 1.1.1.

    Kept only so ``ensure_autostart`` can delete it: the app owns the single
    login entry (the HKCU Run value) on every platform.
    """
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    return os.path.join(base, "Microsoft", "Windows", "Start Menu", "Programs",
                        "Startup", WINDOWS_STARTUP_SHORTCUT)


def autostart_enabled(settings_value: bool) -> bool:
    """Source of truth for the checkbox.

    Windows reads the HKCU Run value (the setting only seeds the very first
    run, so a fresh install still starts on login by default).  Linux and
    macOS use the entry file.
    """
    if IS_WINDOWS:
        return _windows_run_value() is not None or bool(settings_value)
    path = autostart_path()
    return bool(path and os.path.exists(path))


def app_argv(script_path: str) -> list[str]:
    """Command that starts this instance, without relying on $PATH.

    Frozen builds run the executable directly; source runs use the current
    interpreter plus the script, so a login session with a different PATH
    still starts the same environment (e.g. a venv Python).
    """
    if getattr(sys, "frozen", False):
        return [os.path.abspath(sys.executable)]
    script = os.path.abspath(script_path)
    if os.path.isfile(script):
        return [os.path.abspath(sys.executable), script]
    return []


def _desktop_quote(arg: str) -> str:
    # .desktop Exec quoting: escape backslashes first, then double quotes.
    return '"' + arg.replace("\\", "\\\\").replace('"', '\\"') + '"'


def linux_autostart_entry(argv: list[str]) -> str:
    return (
        "[Desktop Entry]\n"
        "Type=Application\n"
        f"Name={AUTOSTART_NAME}\n"
        "Comment=Always-on-top system monitor widget\n"
        f"Exec={' '.join(_desktop_quote(a) for a in argv)}\n"
        "Icon=strix-pulse-monitor\n"
        "Terminal=false\n"
        "Categories=Utility;System;Monitor;\n"
        "X-GNOME-Autostart-enabled=true\n"
    )


def macos_launch_agent_payload(argv: list[str]) -> dict:
    """LaunchAgent property list for ``argv``.

    RunAtLoad starts the widget at login; KeepAlive stays false so the user's
    Exit menu item is not immediately overridden by launchd.
    """
    return {
        "Label": MACOS_LAUNCH_AGENT_LABEL,
        "ProgramArguments": list(argv),
        "RunAtLoad": True,
        "KeepAlive": False,
    }


def _write_if_changed(path: str, data: bytes) -> None:
    try:
        with open(path, "rb") as f:
            if f.read() == data:
                return
    except OSError:
        pass
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def windows_autostart_command(script_path: str) -> str | None:
    """Command line for the HKCU Run value, quoted for the Windows parser.

    Frozen builds point at the executable; source runs use ``pythonw.exe`` plus
    the script so a login launch does not flash a console window.  The same
    interpreter/script pair is used by the Linux and macOS entries.
    """
    argv = app_argv(script_path)
    if not argv:
        return None
    if not getattr(sys, "frozen", False):
        directory = os.path.dirname(argv[0])
        for name in ("pythonw.exe", "python.exe"):
            candidate = os.path.join(directory, name)
            if os.path.isfile(candidate):
                argv[0] = candidate
                break
    return subprocess.list2cmdline(argv)


def _windows_run_value() -> str | None:
    """Current HKCU Run command, or None when the entry is missing."""
    try:
        import winreg
    except ImportError:
        return None
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY, 0,
                            winreg.KEY_QUERY_VALUE) as key:
            value, _ = winreg.QueryValueEx(key, AUTOSTART_NAME)
    except OSError:
        return None
    return str(value)


def _remove_legacy_windows_startup_shortcut() -> None:
    try:
        os.unlink(windows_startup_shortcut_path())
    except OSError:
        pass


def _ensure_windows_autostart(enable: bool, script_path: str) -> None:
    try:
        import winreg
    except ImportError:
        winreg = None
    if winreg is not None:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, WINDOWS_RUN_KEY, 0,
                                winreg.KEY_SET_VALUE
                                | winreg.KEY_QUERY_VALUE) as key:
                if enable:
                    command = windows_autostart_command(script_path)
                    if command:
                        winreg.SetValueEx(key, AUTOSTART_NAME, 0,
                                          winreg.REG_SZ, command)
                else:
                    try:
                        winreg.DeleteValue(key, AUTOSTART_NAME)
                    except FileNotFoundError:
                        pass
        except Exception:
            pass
    # 1.0.x-1.1.0 installers also dropped a Startup-folder shortcut, so Windows
    # started two copies at login and the second one hit the single-instance
    # notice.  Remove it in both states: the Run value is the only entry.
    _remove_legacy_windows_startup_shortcut()


def ensure_autostart(enable: bool, script_path: str) -> None:
    """Create/remove the login entry.  Never raises: startup must not fail."""
    if IS_WINDOWS:
        _ensure_windows_autostart(enable, script_path)
        return

    path = autostart_path()
    if path is None:
        return
    try:
        if not enable:
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
            return

        argv = app_argv(script_path)
        if not argv:
            return
        if IS_MACOS:
            data = plistlib.dumps(macos_launch_agent_payload(argv),
                                  fmt=plistlib.FMT_XML)
        else:
            data = linux_autostart_entry(argv).encode("utf-8")
        _write_if_changed(path, data)
    except FileNotFoundError:
        pass
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Window flags / fonts / tray
# ---------------------------------------------------------------------------
def window_flags(on_top: bool):
    """Frameless tool-window flags for the requested stacking mode.

    macOS has no WindowStaysOnBottomHint.  A plain Qt.Tool window is already
    above normal windows; with WA_MacAlwaysShowToolWindow Qt lowers it to the
    normal level when the app deactivates, which is the closest equivalent of
    the desktop-widget mode.  WindowStaysOnTopHint keeps it at the modal-panel
    level and therefore on top even while the app is inactive.
    """
    flags = Qt.FramelessWindowHint | Qt.Tool
    if IS_MACOS:
        # The card paints its own soft shadow; suppress the native NSPanel
        # shadow so Retina screenshots do not show a rectangular halo.
        flags |= Qt.NoDropShadowWindowHint
        if on_top:
            flags |= Qt.WindowStaysOnTopHint
    else:
        flags |= (Qt.WindowStaysOnTopHint if on_top
                  else Qt.WindowStaysOnBottomHint)
    return flags


def apply_platform_window_attributes(widget) -> None:
    """Attributes that must be set before the native window is created."""
    if IS_MACOS:
        # Without this, NSPanel (Qt.Tool) hides whenever the app deactivates.
        widget.setAttribute(Qt.WA_MacAlwaysShowToolWindow, True)


def apply_stacking(widget, on_top: bool) -> None:
    """Apply a runtime top/bottom toggle through Qt window flags."""
    visible = widget.isVisible()
    # The attribute must exist before a re-created native window is shown.
    apply_platform_window_attributes(widget)
    if IS_MACOS:
        # No bottom hint on macOS: off means "normal level when inactive",
        # which Qt derives from Tool + WA_MacAlwaysShowToolWindow.
        widget.setWindowFlag(Qt.WindowStaysOnTopHint, on_top)
    else:
        widget.setWindowFlag(Qt.WindowStaysOnBottomHint, not on_top)
        widget.setWindowFlag(Qt.WindowStaysOnTopHint, on_top)
    # Keep the always-show attribute across the native window re-creation that
    # setWindowFlag() may trigger, and apply it before show().
    apply_platform_window_attributes(widget)
    if visible:
        widget.show()


def lower_macos_window(widget) -> bool:
    """Put a macOS tool window at NSNormalWindowLevel (desktop-widget mode).

    Qt creates Qt.Tool windows at NSFloatingWindowLevel and only lowers them
    when the application deactivates.  At startup that leaves the card above
    other apps until the user clicks one; setting the level explicitly gives
    the same result immediately.  Soft-fails (returns False) if the native
    Objective-C call is unavailable.
    """
    if not IS_MACOS:
        return False
    app = QApplication.instance()
    if app is None or app.platformName() != "cocoa":
        # winId() is only an NSView* on the Cocoa platform; calling objc with
        # an offscreen/minimal window would be undefined behaviour.
        return False
    try:
        import ctypes
        import ctypes.util

        lib = ctypes.CDLL(ctypes.util.find_library("objc")
                          or "/usr/lib/libobjc.A.dylib")
        lib.sel_registerName.restype = ctypes.c_void_p
        lib.sel_registerName.argtypes = [ctypes.c_char_p]
        send = lib.objc_msgSend
        get_window = ctypes.cast(
            send, ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_void_p))
        set_level = ctypes.cast(
            send, ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p,
                                   ctypes.c_long))
        view = ctypes.c_void_p(int(widget.winId()))
        if not view.value:
            return False
        window = get_window(view, lib.sel_registerName(b"window"))
        if not window:
            return False
        set_level(window, lib.sel_registerName(b"setLevel:"), 0)
        return True
    except Exception:
        return False


def tray_trigger_toggles_visibility() -> bool:
    """macOS opens the context menu on click and also emits Trigger.

    Wiring Trigger to Show/Hide there would hide the widget every time the
    menu opens, so the macOS build relies on the menu's Show / Hide entry.
    """
    return not IS_MACOS


def tray_icon_is_template() -> bool:
    return IS_MACOS


_UI_FONT = ""
_MONO_FONT = ""


def ui_font_family() -> str:
    """Native UI font; the historical Segoe UI on Windows/Linux."""
    global _UI_FONT
    if not IS_MACOS:
        return "Segoe UI"
    if not _UI_FONT:
        family = QFontDatabase.systemFont(QFontDatabase.GeneralFont).family()
        _UI_FONT = family or "Helvetica Neue"
    return _UI_FONT


def mono_font_family() -> str:
    """Native monospace font; the historical Consolas on Windows/Linux."""
    global _MONO_FONT
    if not IS_MACOS:
        return "Consolas"
    if not _MONO_FONT:
        family = QFontDatabase.systemFont(QFontDatabase.FixedFont).family()
        _MONO_FONT = family or "Menlo"
    return _MONO_FONT


# ---------------------------------------------------------------------------
# Data sources
# ---------------------------------------------------------------------------
def cpu_freq_text() -> str:
    """Frequency suffix for the CPU row.

    Apple Silicon exposes no live per-core clock to unprivileged processes
    (psutil reports the maximum), so the macOS row simply omits it.
    """
    if IS_MACOS:
        return ""
    try:
        freq = psutil.cpu_freq()
        return f"{freq.current / 1000:.1f}GHz" if freq else ""
    except Exception:
        return ""


def disk_usage_totals() -> tuple[float, float]:
    """Sum of mounted local filesystems, in bytes.

    On macOS every volume of the boot APFS container reports the same
    capacity as "/" (counting both would double the displayed total), so
    helper volumes are skipped.  statfs ``used`` for a mount only counts
    that volume's own blocks though: "/" is the sealed system volume (a
    few GB) while the data volume holds the real files.  All volumes of a
    container share one free pool (statfs f_bavail, exposed as ``free``),
    so ``total - free`` at any mount is the whole-container usage — the
    number Disk Utility shows.
    """
    total = used = 0.0
    for part in psutil.disk_partitions(all=False):
        if "cdrom" in part.opts or not part.fstype:
            continue
        if IS_MACOS and part.mountpoint.startswith("/System/Volumes/"):
            continue
        try:
            du = psutil.disk_usage(part.mountpoint)
        except (PermissionError, OSError):
            continue
        total += du.total
        if IS_MACOS:
            # sdiskusage.free is statfs f_bavail, which for an APFS mount
            # is the whole container's free pool shared with every volume.
            used += du.total - du.free
        else:
            used += du.used
    return total, used


# ---------------------------------------------------------------------------
# Memory
# ---------------------------------------------------------------------------
# psutil's vm.used on macOS is active+wired from HOST_VM_INFO; it cannot
# see the memory compressor, so it reports the RAM row low against other
# monitors.  The "in use" consensus across system monitors is
# active + wired + compressor-occupied pages: recently-used pages (file or
# anonymous) + kernel pages + the compressor's RAM footprint.  The
# anonymous sum overshoots (it also counts inactive app pages), so the
# active counter is the right base.
VM_STAT = "/usr/bin/vm_stat"

_VM_PAGE_SIZE = re.compile(r"page size of (\d+) bytes")
_VM_ACTIVE = re.compile(r"^Pages active:\s*(\d+)\.", re.M)
_VM_WIRED = re.compile(r"^Pages wired down:\s*(\d+)\.", re.M)
_VM_COMPRESSOR = re.compile(r"^Pages occupied by compressor:\s*(\d+)\.", re.M)


def parse_vm_stat_used_bytes(output: str) -> int | None:
    """Active + wired + compressor-occupied pages as bytes, or None.

    "Pages occupied by compressor" is the actual on-RAM footprint (the
    pre-compression "Pages stored in compressor" counter is deliberately
    ignored), and "Pages active" counts recently-used pages of any backing.
    The page size is taken from the header line — Apple Silicon reports
    16K pages, Intel 4K — never hardcoded.
    """
    text = output or ""
    page = _VM_PAGE_SIZE.search(text)
    if not page:
        return None
    try:
        size = int(page.group(1))
        pages = sum(int(rx.search(text).group(1))
                    for rx in (_VM_ACTIVE, _VM_WIRED, _VM_COMPRESSOR))
    except (AttributeError, ValueError):
        return None
    if size <= 0 or pages < 0:
        return None
    return size * pages


def read_mac_memory_used_bytes() -> int | None:
    """In-use memory (active+wired+compressed) via vm_stat, or None on failure."""
    if not (IS_MACOS and os.path.isfile(VM_STAT)):
        return None
    try:
        out = subprocess.run([VM_STAT], capture_output=True, text=True,
                              timeout=2)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode != 0:
        return None
    return parse_vm_stat_used_bytes(out.stdout)


def memory_used_bytes() -> int:
    """Physical memory in use (bytes).

    On macOS this is the active + wired + compressed figure from vm_stat —
    the "in use" number other system monitors report — soft-falling back
    to psutil's own figure when vm_stat is unavailable.  Windows/Linux keep
    psutil's ``vm.used``.
    """
    if IS_MACOS:
        mac = read_mac_memory_used_bytes()
        if mac is not None:
            return mac
    return psutil.virtual_memory().used


# macOS virtual interfaces: loopback, VPN tunnels, AirDrop/AWDL, Low Latency,
# bridges and transition tunnels.  Summing them double-counts VPN traffic.
_MAC_VIRTUAL_NET = ("lo", "utun", "awdl", "llw", "bridge", "gif", "stf")


def net_io_totals() -> tuple[int, int]:
    """(bytes_recv, bytes_sent) since boot."""
    if IS_MACOS:
        recv = sent = 0
        counters = psutil.net_io_counters(pernic=True) or {}
        for name, c in counters.items():
            if name.startswith(_MAC_VIRTUAL_NET):
                continue
            recv += c.bytes_recv
            sent += c.bytes_sent
        return recv, sent
    c = psutil.net_io_counters()
    return c.bytes_recv, c.bytes_sent


_MAC_GPU_UTIL = re.compile(r'"Device Utilization %"\s*=\s*"?(\d+)"?')
_MAC_GPU_UTIL_FALLBACK = re.compile(
    r'"Renderer Utilization %"\s*=\s*"?(\d+)"?')
_MAC_GPU_MEM = re.compile(r'"In use system memory"\s*=\s*"?(\d+)"?')


def parse_mac_gpu_percent(output: str) -> float | None:
    """Parse IOAccelerator's PerformanceStatistics from ioreg output.

    Apple Silicon exposes "Device Utilization %" (Intel/older GPUs may only
    have "Renderer Utilization %").  The keys and their values are documented
    only by observation, hence the soft failure: no key -> None -> "N/A".
    """
    for pattern in (_MAC_GPU_UTIL, _MAC_GPU_UTIL_FALLBACK):
        match = pattern.search(output or "")
        if not match:
            continue
        try:
            return max(0.0, min(float(match.group(1)), 100.0))
        except (TypeError, ValueError):
            continue
    return None


def mac_gpu_available() -> bool:
    return IS_MACOS and os.path.isfile(MAC_IOREG)


def parse_mac_gpu_memory_bytes(output: str) -> int | None:
    """Bytes of unified memory currently allocated to the GPU, or None.

    This is Apple's "In use system memory" counter, not a dedicated VRAM
    figure; the UI divides it by the machine's total unified memory.
    """
    match = _MAC_GPU_MEM.search(output or "")
    if not match:
        return None
    try:
        return max(0, int(match.group(1)))
    except (TypeError, ValueError):
        return None


def parse_mac_gpu_stats(output: str) -> tuple[float | None, int | None]:
    return parse_mac_gpu_percent(output), parse_mac_gpu_memory_bytes(output)


def read_mac_gpu_stats() -> tuple[float | None, int | None]:
    """Unprivileged GPU (utilisation, unified memory bytes) sample via ioreg.

    ioreg is polled (a few dozen milliseconds) on the existing GPU daemon
    thread.  powermetrics would be the official source but requires root,
    which this app deliberately never asks for.
    """
    if not mac_gpu_available():
        return None, None
    try:
        out = subprocess.run(
            [MAC_IOREG, "-r", "-d", "1", "-w", "0", "-c", "IOAccelerator"],
            capture_output=True, text=True, timeout=3,
        )
    except (OSError, subprocess.SubprocessError):
        return None, None
    if out.returncode != 0:
        return None, None
    return parse_mac_gpu_stats(out.stdout)


def read_mac_gpu_percent() -> float | None:
    return read_mac_gpu_stats()[0]
