"""
theme.py

Apply the configured dark/light theme and font to Tk and ttk widgets.
"""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

NAMED_FONTS = (
    "TkDefaultFont",
    "TkTextFont",
    "TkMenuFont",
    "TkHeadingFont",
    "TkCaptionFont",
    "TkTooltipFont",
)


def _apply_fonts(root, ui_settings):
    """
    Point Tk's named fonts to the configured family and size.
    """
    for name in NAMED_FONTS:
        try:
            tkfont.nametofont(name, root=root).configure(
                family=ui_settings["font_family"],
                size=ui_settings["font_size"],
            )
        except tk.TclError:
            pass


def _apply_option_database(root, s):
    """
    Colors for widgets and dialogs created later (message boxes, file dialogs).
    """
    options = {
        "*background": s["background_color"],
        "*foreground": s["foreground_color"],
        "*Button.background": s["button_background_color"],
        "*Button.foreground": s["button_foreground_color"],
        "*Button.activeBackground": s["accent_color"],
        "*Button.activeForeground": s["accent_foreground_color"],
        "*Entry.background": s["input_background_color"],
        "*Entry.foreground": s["input_foreground_color"],
        "*Entry.insertBackground": s["input_foreground_color"],
        "*Entry.selectBackground": s["accent_color"],
        "*Entry.selectForeground": s["accent_foreground_color"],
        "*Text.background": s["input_background_color"],
        "*Text.foreground": s["input_foreground_color"],
        "*Text.insertBackground": s["input_foreground_color"],
        "*Text.selectBackground": s["accent_color"],
        "*Text.selectForeground": s["accent_foreground_color"],
        "*Listbox.background": s["input_background_color"],
        "*Listbox.foreground": s["input_foreground_color"],
        "*Listbox.selectBackground": s["accent_color"],
        "*Listbox.selectForeground": s["accent_foreground_color"],
        "*TCombobox*Listbox.background": s["input_background_color"],
        "*TCombobox*Listbox.foreground": s["input_foreground_color"],
        "*TCombobox*Listbox.selectBackground": s["accent_color"],
        "*TCombobox*Listbox.selectForeground": s["accent_foreground_color"],
        "*Scrollbar.background": s["scrollbar_background_color"],
        "*Scrollbar.troughColor": s["background_color"],
        "*Menu.background": s["input_background_color"],
        "*Menu.foreground": s["input_foreground_color"],
        "*Menu.activeBackground": s["accent_color"],
        "*Menu.activeForeground": s["accent_foreground_color"],
    }
    for pattern, value in options.items():
        root.option_add(pattern, value)


def _configure_ttk(root, s):
    """
    Configure ttk styles from the theme palette. Returns the ttk.Style object.
    """
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    bg = s["background_color"]
    fg = s["foreground_color"]
    input_bg = s["input_background_color"]
    input_fg = s["input_foreground_color"]
    button_bg = s["button_background_color"]
    button_fg = s["button_foreground_color"]
    accent = s["accent_color"]
    accent_fg = s["accent_foreground_color"]

    style.configure(
        ".",
        background=bg,
        foreground=fg,
        fieldbackground=input_bg,
        troughcolor=bg,
        bordercolor=button_bg,
        lightcolor=button_bg,
        darkcolor=button_bg,
        focuscolor=accent,
        insertcolor=input_fg,
        selectbackground=accent,
        selectforeground=accent_fg,
    )
    style.configure("TFrame", background=bg)
    style.configure("TLabel", background=bg, foreground=fg)
    style.configure(
        "TButton", background=button_bg, foreground=button_fg, padding=(10, 4), borderwidth=1
    )
    style.map(
        "TButton",
        background=[("active", accent), ("pressed", accent)],
        foreground=[("active", accent_fg), ("pressed", accent_fg)],
    )
    style.configure("TEntry", fieldbackground=input_bg, foreground=input_fg, insertcolor=input_fg)
    style.configure(
        "TCombobox",
        fieldbackground=input_bg,
        background=button_bg,
        foreground=input_fg,
        arrowcolor=input_fg,
    )
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", input_bg)],
        foreground=[("readonly", input_fg)],
        selectbackground=[("readonly", input_bg)],
        selectforeground=[("readonly", input_fg)],
        background=[("active", accent)],
    )
    style.configure("TNotebook", background=bg, borderwidth=0)
    style.configure("TNotebook.Tab", background=button_bg, foreground=button_fg, padding=(12, 6))
    style.map(
        "TNotebook.Tab",
        background=[("selected", accent), ("active", accent)],
        foreground=[("selected", accent_fg), ("active", accent_fg)],
    )
    for name in ("TRadiobutton", "TCheckbutton"):
        style.configure(name, background=bg, foreground=fg, indicatorcolor=input_bg)
        style.map(
            name,
            background=[("active", bg)],
            indicatorcolor=[("selected", accent), ("pressed", accent)],
        )
    style.configure(
        "TScrollbar",
        background=s["scrollbar_background_color"],
        troughcolor=bg,
        arrowcolor=fg,
    )
    return style


def _theme_classic_widget(widget, s):
    """
    Recolor one classic Tk widget based on its Tk class.
    """
    bg = s["background_color"]
    fg = s["foreground_color"]
    input_bg = s["input_background_color"]
    input_fg = s["input_foreground_color"]
    accent = s["accent_color"]
    accent_fg = s["accent_foreground_color"]
    widget_class = widget.winfo_class()

    options = {}
    if widget_class in ("Frame", "Toplevel", "Tk", "Canvas"):
        options = {"background": bg}
    elif widget_class == "Labelframe":
        options = {"background": bg, "foreground": fg}
    elif widget_class == "Label":
        options = {"background": bg, "foreground": fg}
    elif widget_class == "Button":
        options = {
            "background": s["button_background_color"],
            "foreground": s["button_foreground_color"],
            "activebackground": accent,
            "activeforeground": accent_fg,
            "highlightbackground": bg,
        }
    elif widget_class in ("Radiobutton", "Checkbutton"):
        options = {
            "background": bg,
            "foreground": fg,
            "activebackground": bg,
            "activeforeground": fg,
            "selectcolor": input_bg,
            "highlightbackground": bg,
        }
    elif widget_class in ("Entry", "Spinbox"):
        options = {
            "background": input_bg,
            "foreground": input_fg,
            "insertbackground": input_fg,
            "selectbackground": accent,
            "selectforeground": accent_fg,
            "highlightbackground": bg,
        }
    elif widget_class in ("Text", "Listbox"):
        options = {
            "background": input_bg,
            "foreground": input_fg,
            "selectbackground": accent,
            "selectforeground": accent_fg,
            "highlightbackground": bg,
        }
        if widget_class == "Text":
            options["insertbackground"] = input_fg
    elif widget_class == "Scrollbar":
        options = {
            "background": s["scrollbar_background_color"],
            "troughcolor": bg,
            "activebackground": accent,
        }

    if options:
        try:
            widget.configure(**options)
        except tk.TclError:
            pass


def _walk(widget, s):
    _theme_classic_widget(widget, s)
    for child in widget.winfo_children():
        _walk(child, s)


def apply_theme(root, ui_settings):
    """
    Apply fonts, ttk styles, option database colors and recolor existing
    classic Tk widgets. Call it after the widgets are built.
    """
    _apply_fonts(root, ui_settings)
    root.configure(background=ui_settings["background_color"])
    _apply_option_database(root, ui_settings)
    style = _configure_ttk(root, ui_settings)
    _walk(root, ui_settings)
    return style
