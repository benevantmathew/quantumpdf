"""Zenity-first desktop pickers with Tk fallbacks when unavailable."""

import os
import shutil
import subprocess
from tkinter import filedialog, messagebox


# Zenity's default pipe delimiter is valid in a filename.
_SEPARATOR = "\x1f"


def _pick(dialog, **options):
    multiple = dialog == "askopenfilenames"
    empty = () if multiple else ""
    fallback = getattr(filedialog, dialog)
    executable = shutil.which("zenity")
    if not executable:
        return fallback(**options)

    args = [executable, "--file-selection"]
    if multiple:
        args.extend(["--multiple", f"--separator={_SEPARATOR}"])
    elif dialog == "askdirectory":
        args.append("--directory")
    elif dialog == "asksaveasfilename":
        args.extend(["--save", "--confirm-overwrite"])
    if options.get("title"):
        args.append(f"--title={options['title']}")
    directory = os.path.abspath(os.path.expanduser(options.get("initialdir") or "~"))
    initial = os.path.join(directory, options.get("initialfile") or "")
    args.append(f"--filename={initial}")
    for label, pattern in options.get("filetypes", ()):
        if isinstance(pattern, (tuple, list)):
            pattern = " ".join(pattern)
        if pattern == "*.*":
            pattern = "*"
        args.append(f"--file-filter={label} | {pattern}")

    try:
        result = subprocess.run(args, capture_output=True, check=False)
    except OSError:
        return fallback(**options)
    if result.returncode != 0:
        return empty
    # Decode using the filesystem encoding and strip only Zenity's output newline.
    selected = os.fsdecode(result.stdout)
    if selected.endswith("\n"):
        selected = selected[:-1]
    if not selected:
        return empty
    if multiple:
        return tuple(selected.split(_SEPARATOR))
    extension = options.get("defaultextension")
    if dialog == "asksaveasfilename" and extension and not os.path.splitext(selected)[1]:
        selected += extension
        # The chooser only checked the name before we appended the extension.
        parent = {"parent": options["parent"]} if options.get("parent") is not None else {}
        if os.path.lexists(selected) and not messagebox.askyesno(
            "Replace existing file?", f"Replace {os.path.basename(selected)}?", **parent
        ):
            return ""
    return selected


def askopenfilename(**options):
    return _pick("askopenfilename", **options)


def askopenfilenames(**options):
    return _pick("askopenfilenames", **options)


def askdirectory(**options):
    return _pick("askdirectory", **options)


def asksaveasfilename(**options):
    return _pick("asksaveasfilename", **options)
