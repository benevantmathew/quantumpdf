"""
settings.py

UI settings (dark/light theme, fonts, window size) for quantumpdf.

User settings live in ~/.config/quantumpdf/settings.json and are created from the
bundled application/settings.json on first launch.
"""
import json
import os
import shutil

APP_NAME = "quantumpdf"
SETTINGS_FILENAME = "settings.json"

DEFAULT_UI_SETTINGS = {
    "font_family": "Arial",
    "font_size": 12,
    "tk_scaling": 1.15,
    "window_width": 900,
    "window_height": 640,
    "theme": "dark",
}

THEME_COLORS = {
    "dark": {
        "background_color": "#1e1e1e",
        "foreground_color": "#f2f2f2",
        "muted_foreground_color": "#a3a3a3",
        "input_background_color": "#2d2d2d",
        "input_foreground_color": "#ffffff",
        "button_background_color": "#3a3a3a",
        "button_foreground_color": "#ffffff",
        "accent_color": "#2563eb",
        "accent_foreground_color": "#ffffff",
        "scrollbar_background_color": "#2d2d2d",
        "section_background_color": "#252525",
        "header_background_color": "#111827",
        "header_foreground_color": "#ffffff",
        "header_muted_color": "#9ca3af",
    },
    "light": {
        "background_color": "#f4f7fb",
        "foreground_color": "#263248",
        "muted_foreground_color": "#637089",
        "input_background_color": "#ffffff",
        "input_foreground_color": "#111827",
        "button_background_color": "#e5e7eb",
        "button_foreground_color": "#111827",
        "accent_color": "#bfdbfe",
        "accent_foreground_color": "#111827",
        "scrollbar_background_color": "#e5e7eb",
        "section_background_color": "#ffffff",
        "header_background_color": "#172033",
        "header_foreground_color": "#ffffff",
        "header_muted_color": "#b6c2d9",
    },
}

COLOR_KEYS = tuple(next(iter(THEME_COLORS.values())).keys())
INT_KEYS = ("font_size", "window_width", "window_height")


def get_user_settings_path():
    """
    Return ~/.config/quantumpdf/settings.json (HOME is honored for tests).
    """
    return os.path.join(os.path.expanduser("~"), ".config", APP_NAME, SETTINGS_FILENAME)


def get_factory_settings_path():
    """
    Return the bundled default settings.json path.
    """
    return os.path.join(
        os.path.dirname(os.path.abspath(__file__)),
        "..", "..", "application", SETTINGS_FILENAME,
    )


def ensure_user_settings(settings_path=None):
    """
    Create the user settings file from the bundled defaults when it is missing.
    """
    settings_path = settings_path or get_user_settings_path()
    if os.path.exists(settings_path):
        return settings_path

    os.makedirs(os.path.dirname(settings_path), exist_ok=True)
    try:
        shutil.copy2(get_factory_settings_path(), settings_path)
    except OSError:
        with open(settings_path, "w", encoding="utf-8") as f:
            json.dump({"ui": DEFAULT_UI_SETTINGS}, f, indent=4)
    return settings_path


def _positive_int(value, default_value):
    """
    Convert config values to positive int with fallback.
    """
    try:
        int_value = int(value)
    except (TypeError, ValueError):
        return default_value
    return int_value if int_value > 0 else default_value


def _positive_float(value, default_value):
    """
    Convert config values to positive float with fallback.
    """
    try:
        float_value = float(value)
    except (TypeError, ValueError):
        return default_value
    return float_value if float_value > 0 else default_value


def _normalize_theme(value):
    """
    Normalize theme name with dark fallback.
    """
    theme = str(value or DEFAULT_UI_SETTINGS["theme"]).strip().lower()
    return theme if theme in THEME_COLORS else DEFAULT_UI_SETTINGS["theme"]


def load_ui_settings(settings_path=None, overrides=None):
    """
    Load UI settings from settings.json and apply optional per-run overrides.
    """
    settings_path = ensure_user_settings(settings_path)
    try:
        with open(settings_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        data = {}

    file_settings = data.get("ui", {}) if isinstance(data, dict) else {}
    if not isinstance(file_settings, dict):
        file_settings = {}

    theme = _normalize_theme(file_settings.get("theme", DEFAULT_UI_SETTINGS["theme"]))
    if overrides and overrides.get("theme") is not None:
        theme = _normalize_theme(overrides["theme"])

    settings = DEFAULT_UI_SETTINGS.copy()
    settings.update(THEME_COLORS[theme])
    settings.update(file_settings)

    for key, value in (overrides or {}).items():
        if value is not None:
            settings[key] = value

    settings["theme"] = _normalize_theme(settings.get("theme"))
    if settings["theme"] != theme:
        # Theme changed through an override after the initial palette selection.
        explicit_colors = {
            key: settings[key]
            for key in COLOR_KEYS
            if key in file_settings or (overrides or {}).get(key) is not None
        }
        settings.update(THEME_COLORS[settings["theme"]])
        settings.update(explicit_colors)

    settings["font_family"] = str(settings.get("font_family") or DEFAULT_UI_SETTINGS["font_family"])
    for key in INT_KEYS:
        settings[key] = _positive_int(settings.get(key), DEFAULT_UI_SETTINGS[key])
    settings["tk_scaling"] = _positive_float(
        settings.get("tk_scaling"), DEFAULT_UI_SETTINGS["tk_scaling"]
    )
    for key in COLOR_KEYS:
        settings[key] = str(settings.get(key) or THEME_COLORS[settings["theme"]][key])
    return settings
