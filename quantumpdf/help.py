"""
quantumpdf/help.py

Author: Benevant Mathew
Date: 2026-06-21
"""


def print_help() -> None:
    help_message = """
Usage: quantumpdf [OPTIONS]

QuantumPDF desktop tools for editing, merging, subsetting, decoding, and converting PDFs.

Options:
    --version, -v      Show the version of quantumpdf and exit
    --help, -h         Show this help message and exit
    --email, -e        Show email and exit
    --author, -a       Show author and exit
    --date, -d         Show release date and exit
    --theme {dark,light}
                       Override the GUI theme for this run (default: dark)
    --font_size SIZE   Override the GUI font size for this run
    --zoom SCALE       Override Tk scaling for this run
    (No arguments)     Launch the GUI application

GUI pickers use Zenity when available, otherwise Tk.
Edit shortcuts: Delete or D to remove a page, K/L to rotate left/right, and
Page Up/Page Down to select the previous/next page. Drag thumbnails to reorder
pages, or right-click a page to move it to either end or one position at a time.

Settings:
    User-editable GUI settings are created at ~/.config/quantumpdf/settings.json on
    first launch. Edit that file to choose the persistent theme (dark or light), font
    and window size. Command-line options only affect the current run.
    """
    print(help_message)