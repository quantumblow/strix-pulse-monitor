#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Strix i18n — leichtgewichtige Mehrsprachigkeit für die Strix-Desktop-Tools.

Erkennt beim ersten Start automatisch die Sprache des Betriebssystems, erlaubt
eine manuelle Auswahl (die von der App in ihrer Konfiguration gespeichert wird)
und fällt immer auf Englisch zurück. Die Übersetzungen liegen als eine JSON-Datei
pro Sprache im Ordner ``i18n/`` neben der App (``i18n/<code>.json``); Englisch ist
der Durchreiche-Standard und braucht keine Datei.

Dieses Modul ist bewusst abhängigkeitsfrei und über alle Python-Tools portabel.
"""

import json
import locale
import os
import re
import subprocess
import sys

# (Code, muttersprachlicher Name) — dieselben 13 Sprachen wie auf der Website.
LANGS = [
    ("en", "English"), ("de", "Deutsch"), ("fr", "Français"), ("es", "Español"),
    ("it", "Italiano"), ("pt-BR", "Português (BR)"), ("pl", "Polski"),
    ("uk", "Українська"), ("ru", "Русский"), ("sv", "Svenska"),
    ("zh-CN", "简体中文"), ("ja", "日本語"), ("ko", "한국어"),
]
LANG_CODES = [c for c, _n in LANGS]
LANG_NAME = dict(LANGS)

# Primäres Sprachkürzel des Systems -> unser Code (Sonderfälle ohne Region).
_PRIMARY = {"pt": "pt-BR", "zh": "zh-CN"}


def _first_apple_language(text):
    """First language tag from ``defaults read -g AppleLanguages`` output."""
    match = re.search(r'"([^"]+)"', text or "")
    return match.group(1) if match else ""


def _macos_preferred_language():
    """The user's preferred UI language, as seen by LaunchServices.

    Finder-launched apps inherit no LANG/LC_ALL, so locale.getdefaultlocale()
    would otherwise report English even on a Chinese or German Mac.
    """
    try:
        out = subprocess.run(
            ["/usr/bin/defaults", "read", "-g", "AppleLanguages"],
            capture_output=True, text=True, timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    if out.returncode != 0:
        return ""
    return _first_apple_language(out.stdout)


def detect_os_lang(default="en"):
    """Ermittelt aus der Systemumgebung einen unserer Sprachcodes."""
    raw = ""
    if sys.platform == "darwin":
        raw = _macos_preferred_language()
    if not raw:
        try:
            raw = locale.getdefaultlocale()[0] or ""
        except Exception:
            raw = ""
    if not raw:
        for var in ("LC_ALL", "LC_MESSAGES", "LANG", "LANGUAGE"):
            val = os.environ.get(var, "")
            if val:
                raw = val
                break
    raw = raw.replace("-", "_").split(".")[0].split(":")[0]
    if not raw:
        return default
    parts = raw.split("_")
    prim = parts[0].lower()
    region = parts[1].upper() if len(parts) > 1 else ""
    combo = ("%s-%s" % (prim, region)) if region else prim
    for c in LANG_CODES:                       # exakte Übereinstimmung (pt_BR -> pt-BR)
        if c.lower() == combo.lower():
            return c
    if prim in _PRIMARY:                        # Sonderfall-Zuordnung
        return _PRIMARY[prim]
    for c in LANG_CODES:                        # nur Primärkürzel (de_AT -> de)
        if c.split("-")[0].lower() == prim:
            return c
    return default


def _app_dir():
    # Unter PyInstaller liegen die per --add-data gebündelten Dateien in _MEIPASS.
    # In a PyInstaller 6 .app bundle they live in Contents/Resources while
    # _MEIPASS points at Contents/Frameworks, so pick the candidate that
    # actually contains i18n/ (source trees and onefile builds hit the first).
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    for candidate in (base, os.path.join(os.path.dirname(base), "Resources")):
        if os.path.isdir(os.path.join(candidate, "i18n")):
            return candidate
    return base


class Translator:
    """Lädt bei Bedarf ``i18n/<lang>.json`` und übersetzt englische Quelltexte."""

    def __init__(self, lang="en", i18n_dir=None):
        self.dir = i18n_dir or os.path.join(_app_dir(), "i18n")
        self._cache = {}
        self.lang = "en"
        self._map = {}
        self.set(lang)

    def set(self, lang):
        self.lang = lang if lang in LANG_CODES else "en"
        self._map = {} if self.lang == "en" else self._load(self.lang)
        return self.lang

    def _load(self, lang):
        if lang in self._cache:
            return self._cache[lang]
        data = {}
        try:
            with open(os.path.join(self.dir, "%s.json" % lang), "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                data = loaded
        except Exception:
            data = {}
        self._cache[lang] = data
        return data

    def __call__(self, s, **kw):
        t = self._map.get(s, s)
        if kw:
            try:
                return t.format(**kw)
            except Exception:
                return s.format(**kw)
        return t
