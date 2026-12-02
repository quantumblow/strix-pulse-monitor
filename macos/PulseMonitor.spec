# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for Strix Pulse Monitor (macOS). Build: ./build.sh.
import os
import re

block_cipher = None
VERSION = os.environ.get("PULSE_VERSION", "1.1.0")
# CFBundleVersion must be numeric (e.g. "1.1.0", not "1.1.0-beta.1").
BUNDLE_VERSION = ".".join(re.findall(r"\d+", VERSION)[:3]) or "0"
ICON = "PulseMonitor.icns" if os.path.exists("PulseMonitor.icns") else None

a = Analysis(
    ['../pulse_monitor.py'],
    pathex=[],
    binaries=[],
    datas=[('../i18n', 'i18n')],      # bundle the 13-language UI translations
    hiddenimports=[],
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Strix Pulse Monitor',
    debug=False,
    strip=False,
    upx=False,
    console=False,          # GUI app: no terminal window
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    name='Strix Pulse Monitor',
)

app = BUNDLE(
    coll,
    name='Strix Pulse Monitor.app',
    icon=ICON,
    bundle_identifier='com.strix.pulsemonitor',
    info_plist={
        # Menu-bar agent: no Dock icon and no application menu bar.
        'LSUIElement': True,
        'NSHighResolutionCapable': True,
        'LSMinimumSystemVersion': '13.0',
        'CFBundleDisplayName': 'Strix Pulse Monitor',
        'CFBundleShortVersionString': VERSION,
        'CFBundleVersion': BUNDLE_VERSION,
    },
)
