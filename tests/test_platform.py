"""Unit tests for the platform seam.

These run on every OS: OS-specific behaviour is selected by monkeypatching the
``pulse_platform`` constants, and filesystem/psutil calls are redirected to
temporary paths or fakes.  The macOS window-manager behaviour itself still
needs the manual M4 pass (see tests/README.md).
"""

import os
import pathlib
import plistlib
import sys
import types
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt                                    # noqa: E402

import pulse_platform as pp                                      # noqa: E402
import strix_i18n                                                # noqa: E402


def test_config_dir_honours_override(monkeypatch, tmp_path):
    target = tmp_path / "cfg"
    monkeypatch.setenv("PULSE_CONFIG_DIR", str(target))
    assert pp.config_dir() == str(target)


def test_config_dir_macos_application_support(monkeypatch):
    monkeypatch.delenv("PULSE_CONFIG_DIR", raising=False)
    monkeypatch.setattr(pp, "IS_MACOS", True)
    monkeypatch.setattr(pp, "IS_WINDOWS", False)
    monkeypatch.setattr(pp.os.path, "expanduser",
                        lambda p: p.replace("~", "/Users/tester"))
    expected = os.path.join(
        "/Users/tester", "Library", "Application Support", "PulseMonitor")
    # os.path.join mixes separators on Windows; compare normalized paths.
    assert os.path.normpath(pp.config_dir()) == os.path.normpath(expected)


def test_linux_autostart_entry_quotes_paths():
    entry = pp.linux_autostart_entry(
        ["/usr/bin/python3", "/home/me/My App/pulse_monitor.py"])
    assert "Type=Application" in entry
    assert 'Exec="/usr/bin/python3" "/home/me/My App/pulse_monitor.py"' in entry
    assert "X-GNOME-Autostart-enabled=true" in entry


def test_linux_autostart_written_and_removed(monkeypatch, tmp_path):
    script = tmp_path / "pulse_monitor.py"
    script.write_text("", encoding="utf-8")
    path = tmp_path / "autostart.desktop"
    monkeypatch.setenv("PULSE_AUTOSTART_PATH", str(path))
    monkeypatch.setattr(pp, "IS_WINDOWS", False)
    monkeypatch.setattr(pp, "IS_MACOS", False)

    pp.ensure_autostart(True, str(script))
    text = path.read_text(encoding="utf-8")
    # Quote both paths the same way the writer does: on Windows the
    # backslashes are escaped for the .desktop Exec line.
    assert pp._desktop_quote(str(script)) in text
    assert pp._desktop_quote(os.path.abspath(sys.executable)) in text

    pp.ensure_autostart(False, str(script))
    assert not path.exists()


def test_macos_launch_agent_written_and_removed(monkeypatch, tmp_path):
    script = tmp_path / "pulse_monitor.py"
    script.write_text("", encoding="utf-8")
    path = tmp_path / "LaunchAgents" / (pp.MACOS_LAUNCH_AGENT_LABEL + ".plist")
    monkeypatch.setenv("PULSE_AUTOSTART_PATH", str(path))
    monkeypatch.setattr(pp, "IS_WINDOWS", False)
    monkeypatch.setattr(pp, "IS_MACOS", True)

    pp.ensure_autostart(True, str(script))
    payload = plistlib.loads(path.read_bytes())
    assert payload["Label"] == pp.MACOS_LAUNCH_AGENT_LABEL
    assert payload["ProgramArguments"] == [
        os.path.abspath(sys.executable), str(script)]
    assert payload["RunAtLoad"] is True
    assert payload["KeepAlive"] is False

    pp.ensure_autostart(False, str(script))
    assert not path.exists()


def test_autostart_state_uses_entry_file_off_windows(monkeypatch, tmp_path):
    path = tmp_path / "entry"
    monkeypatch.setenv("PULSE_AUTOSTART_PATH", str(path))
    monkeypatch.setattr(pp, "IS_WINDOWS", False)
    assert pp.autostart_enabled(True) is False
    path.write_text("", encoding="utf-8")
    assert pp.autostart_enabled(False) is True


@pytest.mark.parametrize("text, expected", [
    ('"PerformanceStatistics" = {"Device Utilization %"=12,}', 12.0),
    ('"Device Utilization %" = 250', 100.0),
    ('"Renderer Utilization %"=37', 37.0),
    ('"Device Utilization %"="42"', 42.0),
    ('"PerformanceStatistics" = {"Device Utilization %"=0}', 0.0),
    ('"PerformanceStatistics" = {}', None),
    ("", None),
])
def test_parse_mac_gpu_percent(text, expected):
    assert pp.parse_mac_gpu_percent(text) == expected


def test_macos_disk_totals_skip_apfs_system_volumes(monkeypatch):
    parts = [
        SimpleNamespace(mountpoint="/", fstype="apfs", opts="rw"),
        SimpleNamespace(mountpoint="/System/Volumes/Data", fstype="apfs",
                        opts="rw"),
        SimpleNamespace(mountpoint="/Volumes/External", fstype="hfs", opts="rw"),
    ]
    seen = []
    monkeypatch.setattr(pp, "IS_MACOS", True)
    monkeypatch.setattr(pp.psutil, "disk_partitions",
                        lambda all=False: parts)

    def fake_usage(mountpoint):
        seen.append(mountpoint)
        if mountpoint == "/":
            # Sealed system volume: statfs 'used' is only its own 10G
            # while the container has 39G free of 460G.
            return SimpleNamespace(total=460, used=10, free=39)
        # Plain external disk: du.used and total-free agree.
        return SimpleNamespace(total=100, used=40, free=60)

    monkeypatch.setattr(pp.psutil, "disk_usage", fake_usage)
    total, used = pp.disk_usage_totals()
    assert seen == ["/", "/Volumes/External"]
    # Container accounting: (460-39) + (100-60), not statfs per-volume used.
    assert (total, used) == (560, 461)


def test_disk_totals_off_macos_use_statfs_used(monkeypatch):
    parts = [SimpleNamespace(mountpoint="/", fstype="ext4", opts="rw")]
    monkeypatch.setattr(pp, "IS_MACOS", False)
    monkeypatch.setattr(pp.psutil, "disk_partitions",
                        lambda all=False: parts)
    monkeypatch.setattr(pp.psutil, "disk_usage",
                        lambda mp: SimpleNamespace(total=100, used=40,
                                                   free=60))
    assert pp.disk_usage_totals() == (100, 40)


# Real vm_stat shapes (16K pages on Apple Silicon, 4K on Intel); the counts
# are trimmed to the lines the parser needs plus realistic distractors.
_VM_STAT_16K = """Mach Virtual Memory Statistics: (page size of 16384 bytes)
Pages free:                                3877.
Pages active:                            388077.
Pages inactive:                          385774.
Pages speculative:                         1091.
Pages throttled:                              0.
"Translation faults":                  17046106.
Pages wired down:                        127656.
Pages purgeable:                           1254.
File-backed pages:                       424618.
Anonymous pages:                         350324.
Pages stored in compressor:            271687.
Pages occupied by compressor:            102471.
Compressions:                          427629.
Pageins:                                1458167.
Pageouts:                                  8717.
"""

_VM_STAT_4K = """Mach Virtual Memory Statistics: (page size of 4096 bytes)
Pages free:                               1000.
Pages active:                              200.
Pages wired down:                            50.
Anonymous pages:                            100.
Pages purgeable:                              2.
Pages stored in compressor:               999999.
Pages occupied by compressor:                 25.
"""


def test_parse_vm_stat_sums_active_wired_compressor_16k_pages():
    # 'Anonymous pages' stays in the fixture as a distractor: the basis
    # is 'Pages active' (recently used, any backing) + wired + compressor.
    assert pp.parse_vm_stat_used_bytes(_VM_STAT_16K) \
        == (388077 + 127656 + 102471) * 16384


def test_parse_vm_stat_respects_4k_page_size_header():
    # 'Pages stored in compressor' must not leak into the sum.
    assert pp.parse_vm_stat_used_bytes(_VM_STAT_4K) == (200 + 50 + 25) * 4096


@pytest.mark.parametrize("text", [
    _VM_STAT_16K.replace("Pages occupied by compressor:            102471.\n",
                          ""),      # compressor key missing
    _VM_STAT_16K.replace("Pages active:                            388077.\n",
                          ""),      # active key missing
    _VM_STAT_16K.replace("Mach Virtual Memory Statistics: "
                          "(page size of 16384 bytes)", "nonsense"),  # no header
    "",
    None,
])
def test_parse_vm_stat_bad_input_returns_none(text):
    assert pp.parse_vm_stat_used_bytes(text) is None


def test_memory_used_bytes_macos_prefers_vm_stat(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", True)
    monkeypatch.setattr(pp, "read_mac_memory_used_bytes",
                        lambda: 9_510_109_184)
    assert pp.memory_used_bytes() == 9_510_109_184


def test_memory_used_bytes_macos_falls_back_to_psutil(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", True)
    monkeypatch.setattr(pp, "read_mac_memory_used_bytes", lambda: None)
    monkeypatch.setattr(pp.psutil, "virtual_memory",
                        lambda: SimpleNamespace(used=123))
    assert pp.memory_used_bytes() == 123


def test_memory_used_bytes_off_macos_uses_psutil(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", False)
    monkeypatch.setattr(pp.psutil, "virtual_memory",
                        lambda: SimpleNamespace(used=456))
    assert pp.memory_used_bytes() == 456


def test_macos_net_totals_exclude_virtual_interfaces(monkeypatch):
    counters = {
        "en0": SimpleNamespace(bytes_recv=100, bytes_sent=50),
        "utun3": SimpleNamespace(bytes_recv=1000, bytes_sent=1000),
        "lo0": SimpleNamespace(bytes_recv=5, bytes_sent=5),
        "awdl0": SimpleNamespace(bytes_recv=7, bytes_sent=7),
    }
    monkeypatch.setattr(pp, "IS_MACOS", True)
    monkeypatch.setattr(pp.psutil, "net_io_counters",
                        lambda pernic=False: counters)
    assert pp.net_io_totals() == (100, 50)


def test_non_macos_net_totals_use_aggregate(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", False)
    monkeypatch.setattr(
        pp.psutil, "net_io_counters",
        lambda: SimpleNamespace(bytes_recv=11, bytes_sent=22))
    assert pp.net_io_totals() == (11, 22)


def test_macos_window_flags_have_no_bottom_hint(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", True)
    off = pp.window_flags(False)
    assert not (off & Qt.WindowStaysOnBottomHint)
    assert not (off & Qt.WindowStaysOnTopHint)
    assert off & Qt.Tool

    on = pp.window_flags(True)
    assert on & Qt.WindowStaysOnTopHint
    assert not (on & Qt.WindowStaysOnBottomHint)


def test_non_macos_window_flags_keep_bottom_hint(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", False)
    off = pp.window_flags(False)
    assert off & Qt.WindowStaysOnBottomHint
    assert not (off & Qt.WindowStaysOnTopHint)


def test_tray_trigger_only_toggles_off_macos(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", True)
    assert pp.tray_trigger_toggles_visibility() is False
    monkeypatch.setattr(pp, "IS_MACOS", False)
    assert pp.tray_trigger_toggles_visibility() is True


def test_apple_language_string_parser():
    sample = '(\n    "zh-Hans-CN",\n    "en-CN"\n)'
    assert strix_i18n._first_apple_language(sample) == "zh-Hans-CN"
    assert strix_i18n._first_apple_language("") == ""


def test_macos_language_tag_maps_to_supported_code(monkeypatch):
    monkeypatch.setattr(strix_i18n.sys, "platform", "darwin")
    monkeypatch.setattr(strix_i18n, "_macos_preferred_language",
                        lambda: "zh-Hans-CN")
    assert strix_i18n.detect_os_lang() == "zh-CN"


class _FakeWinreg(types.ModuleType):
    """Minimal HKCU\\...\\Run stand-in for the Windows autostart tests."""

    HKEY_CURRENT_USER = object()
    REG_SZ = 1
    KEY_SET_VALUE = 2
    KEY_QUERY_VALUE = 4

    def __init__(self):
        super().__init__("winreg")
        self.values = {}

    def OpenKey(self, root, path, reserved, access):
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False

    def SetValueEx(self, key, name, reserved, kind, value):
        self.values[name] = value

    def QueryValueEx(self, key, name):
        if name not in self.values:
            raise FileNotFoundError(name)
        return self.values[name], self.REG_SZ

    def DeleteValue(self, key, name):
        try:
            del self.values[name]
        except KeyError:
            raise FileNotFoundError(name) from None


def _windows_env(monkeypatch, tmp_path):
    fake = _FakeWinreg()
    monkeypatch.setitem(sys.modules, "winreg", fake)
    monkeypatch.setattr(pp, "IS_WINDOWS", True)
    monkeypatch.setattr(pp, "IS_MACOS", False)
    monkeypatch.setenv("APPDATA", str(tmp_path))
    return fake


def test_windows_autostart_uses_one_run_entry(monkeypatch, tmp_path):
    fake = _windows_env(monkeypatch, tmp_path)
    script = tmp_path / "pulse_monitor.py"
    script.write_text("", encoding="utf-8")

    shortcut = pathlib.Path(pp.windows_startup_shortcut_path())
    shortcut.parent.mkdir(parents=True)
    shortcut.write_text("legacy", encoding="utf-8")

    # A fresh profile is seeded by the saved setting (default on).
    assert pp.autostart_enabled(True) is True
    pp.ensure_autostart(True, str(script))

    command = fake.values[pp.AUTOSTART_NAME]
    assert str(script) in command
    # The registry is authoritative once it exists, even if the setting is off.
    assert pp.autostart_enabled(False) is True
    # The installer's duplicate Startup-folder entry is gone.
    assert not shortcut.exists()

    # A stale command is rewritten rather than duplicated.
    fake.values[pp.AUTOSTART_NAME] = '"C:\\Old\\Strix Pulse Monitor.exe"'
    pp.ensure_autostart(True, str(script))
    assert str(script) in fake.values[pp.AUTOSTART_NAME]

    pp.ensure_autostart(False, str(script))
    assert pp.AUTOSTART_NAME not in fake.values
    assert pp.autostart_enabled(False) is False
    assert not shortcut.exists()


def test_windows_autostart_command_quotes_frozen_exe(monkeypatch):
    monkeypatch.setattr(pp.sys, "frozen", True, raising=False)
    monkeypatch.setattr(
        pp, "app_argv",
        lambda script: [r"C:\Program Files\Strix\Strix Pulse Monitor.exe"])
    assert pp.windows_autostart_command("unused") == (
        '"C:\\Program Files\\Strix\\Strix Pulse Monitor.exe"')
    monkeypatch.setattr(pp.sys, "frozen", False, raising=False)


def test_windows_autostart_command_prefers_pythonw(monkeypatch, tmp_path):
    python = tmp_path / "python.exe"
    pythonw = tmp_path / "pythonw.exe"
    script = tmp_path / "pulse_monitor.py"
    for path in (python, pythonw, script):
        path.write_text("", encoding="utf-8")
    monkeypatch.setattr(pp.sys, "frozen", False, raising=False)
    monkeypatch.setattr(pp, "app_argv", lambda s: [str(python), str(script)])

    command = pp.windows_autostart_command(str(script))
    assert str(pythonw) in command
    assert str(script) in command



def test_macos_cpu_freq_is_omitted(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", True)
    assert pp.cpu_freq_text() == ""


@pytest.mark.parametrize("text, expected", [
    ('"PerformanceStatistics" = {"In use system memory"=1073741824,}', 1073741824),
    ('"In use system memory" = 0', 0),
    ('"In use system memory"="123"', 123),
    ('"PerformanceStatistics" = {}', None),
])
def test_parse_mac_gpu_memory_bytes(text, expected):
    assert pp.parse_mac_gpu_memory_bytes(text) == expected


def test_parse_mac_gpu_stats_returns_both_values():
    text = ('"PerformanceStatistics" = {"Device Utilization %"=12,'
            '"In use system memory"=1048576}')
    assert pp.parse_mac_gpu_stats(text) == (12.0, 1048576)


def test_lower_macos_window_is_noop_off_macos(monkeypatch):
    monkeypatch.setattr(pp, "IS_MACOS", False)
    assert pp.lower_macos_window(object()) is False
