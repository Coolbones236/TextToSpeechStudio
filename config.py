"""Central configuration: paths, themes, defaults, validation and atomic persistence."""
from __future__ import annotations

import json
import os
import tempfile
from typing import Any

APP_DIR_NAME = "TextToSpeechStudio"
CONFIG_DIR = os.path.join(os.path.expanduser("~"), "Documents", APP_DIR_NAME)
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
CACHE_DIR = os.path.join(CONFIG_DIR, "Cache")
DEFAULT_EXPORT_DIR = os.path.join(CONFIG_DIR, "Exports")
LIBRARY_DIR = os.path.join(CONFIG_DIR, "Generated")  # auto-saved generations

FONT_FAMILY = "Segoe UI"

DEFAULT_THEME = "Cyberpunk"
COLOR_THEMES = {
    "Cyberpunk": {
        "BG": "#0F131F", "SIDEBAR": "#151A28", "PANEL": "#151A28", "CARD": "#1C2333",
        "ACCENT_PURPLE": "#C5A3FF", "ACCENT_CYAN": "#45F0D1", "TEXT_PRIMARY": "#FFFFFF",
        "TEXT_SECONDARY": "#94A3B8", "BORDER": "#2A344A", "BTN_HOVER": "#2A344A",
    },
    "Ocean Breeze": {
        "BG": "#0F172A", "SIDEBAR": "#1E293B", "PANEL": "#1E293B", "CARD": "#334155",
        "ACCENT_PURPLE": "#38BDF8", "ACCENT_CYAN": "#34D399", "TEXT_PRIMARY": "#F8FAFC",
        "TEXT_SECONDARY": "#94A3B8", "BORDER": "#475569", "BTN_HOVER": "#475569",
    },
    "Forest": {
        "BG": "#061A14", "SIDEBAR": "#0B2920", "PANEL": "#0B2920", "CARD": "#12382C",
        "ACCENT_PURPLE": "#34D399", "ACCENT_CYAN": "#A7F3D0", "TEXT_PRIMARY": "#ECFDF5",
        "TEXT_SECONDARY": "#6EE7B7", "BORDER": "#1F4E3D", "BTN_HOVER": "#1F4E3D",
    },
    "Midnight": {
        "BG": "#09090B", "SIDEBAR": "#18181B", "PANEL": "#18181B", "CARD": "#27272A",
        "ACCENT_PURPLE": "#A855F7", "ACCENT_CYAN": "#EC4899", "TEXT_PRIMARY": "#FAFAFA",
        "TEXT_SECONDARY": "#A1A1AA", "BORDER": "#3F3F46", "BTN_HOVER": "#3F3F46",
    },
}

VOICE_LOCALES = ["en-US", "en-GB", "en-AU", "en-CA", "en-IN", "All"]
OPEN_FOLDER_CHOICES = ["ask", "always", "never"]

NUMERIC_LIMITS: dict[str, tuple[float, float]] = {
    "speed": (1, 10),
    "volume": (0, 100),
    "pitch": (-50, 50),                  # Hz offset
    "large_text_threshold": (1_000, 500_000),
    "max_history": (1, 500),
    "retry_attempts": (0, 5),
}


def default_settings() -> dict[str, Any]:
    return {
        # Existing keys (kept for compatibility with views.py)
        "voice_index": 0,
        "speed": 5,
        "volume": 100,
        "format": "mp3",
        "color_theme": DEFAULT_THEME,
        "import_dir": os.path.expanduser("~"),
        "export_dir": DEFAULT_EXPORT_DIR,
        "recent_generations": [],
        # New keys
        "pitch": 0,
        "voice_locale": "en-US",
        "confirm_on_exit": True,
        "confirm_large_text": True,
        "confirm_delete": True,
        "large_text_threshold": 20_000,
        "open_folder_after_save": "ask",
        "purge_cache_on_exit": True,
        "max_history": 50,
        "retry_attempts": 2,
        "window_geometry": "1200x800",
    }


def sanitize(settings: dict[str, Any]) -> dict[str, Any]:
    """Clamp numbers, validate choices and fall back to defaults for bad values."""
    defaults = default_settings()
    clean = dict(settings)

    for key, (lo, hi) in NUMERIC_LIMITS.items():
        try:
            clean[key] = min(hi, max(lo, float(clean.get(key, defaults[key]))))
        except (TypeError, ValueError):
            clean[key] = defaults[key]
    for key in ("large_text_threshold", "max_history", "retry_attempts", "pitch"):
        clean[key] = int(clean[key])

    fmt = str(clean.get("format", "mp3")).lstrip(".").lower()
    clean["format"] = fmt if fmt in ("mp3", "wav") else "mp3"

    if clean.get("color_theme") not in COLOR_THEMES:
        clean["color_theme"] = DEFAULT_THEME
    if clean.get("voice_locale") not in VOICE_LOCALES:
        clean["voice_locale"] = defaults["voice_locale"]
    if clean.get("open_folder_after_save") not in OPEN_FOLDER_CHOICES:
        clean["open_folder_after_save"] = "ask"

    for key in ("confirm_on_exit", "confirm_large_text", "confirm_delete", "purge_cache_on_exit"):
        clean[key] = bool(clean.get(key, defaults[key]))

    if not isinstance(clean.get("recent_generations"), list):
        clean["recent_generations"] = []
    if not isinstance(clean.get("voice_index"), int) or clean["voice_index"] < 0:
        clean["voice_index"] = 0
    return clean


def load_settings(path: str = CONFIG_FILE) -> dict[str, Any]:
    settings = default_settings()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                settings.update(data)
        except (OSError, json.JSONDecodeError) as exc:
            print(f"Could not read settings ({exc}); using defaults.")
    return sanitize(settings)


def save_settings(settings: dict[str, Any], path: str = CONFIG_FILE) -> None:
    """Write atomically so a crash mid-write can't corrupt the config."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(sanitize(settings), f, indent=4)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
