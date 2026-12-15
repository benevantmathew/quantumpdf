import os
import tempfile
import time
import tkinter as tk
import unittest
from tkinter import ttk
from unittest.mock import patch

import pymupdf

from quantumpdf.common.basic_functions.settings import load_ui_settings
from quantumpdf.gui.gui import QuantumPDFApp


class EditTabTests(unittest.TestCase):
    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")
        self.addCleanup(self.root.destroy)
        self.scratch = tempfile.TemporaryDirectory()
        self.addCleanup(self.scratch.cleanup)
        self.app = QuantumPDFApp(self.root, load_ui_settings(None))
        self.notebook = self.app.notebook
        tabs = {self.notebook.tab(tab, "text"): tab for tab in self.notebook.tabs()}
        self.assertIn("Edit", tabs)
        self.notebook.select(tabs["Edit"])
        self.tab = self.root.nametowidget(tabs["Edit"])
        self.root.update()

    def widget(self, text, widget_type=ttk.Button):
        def descend(parent):
            for child in parent.winfo_children():
                if isinstance(child, widget_type) and child.cget("text") == text:
                    return child
                if match := descend(child):
                    return match
            return None

        result = descend(self.tab)
        self.assertIsNotNone(result, text)
        return result

    def pdf(self, name, count):
        path = os.path.join(self.scratch.name, name)
        with pymupdf.open() as pdf:
            for index in range(count):
                pdf.new_page().insert_text((50, 60), f"{name} #{index + 1}")
            pdf.save(path)
        return path

    def pump(self, condition):
        deadline = time.monotonic() + 4
        while not condition() and time.monotonic() < deadline:
            self.root.update()
            time.sleep(0.01)
        self.assertTrue(condition())

    def test_single_file_picker_and_last_page_guard(self):
        export = self.widget("Export PDF")
        delete = self.widget("Delete Page")
        self.assertTrue(export.instate(["disabled"]))
        source = self.pdf("single.pdf", 1)
        with patch("quantumpdf.file_picker.askopenfilename", return_value=source) as pick:
            self.widget("Single PDF").invoke()
            self.pump(lambda: export.instate(["!disabled"]))
            pick.assert_called_once()
        self.assertTrue(delete.instate(["disabled"]))

    def test_edit_shortcuts_rotate_and_delete_only_when_available(self):
        edit = self.app.edit_tab
        export = self.widget("Export PDF")
        source = self.pdf("shortcuts.pdf", 2)
        with patch("quantumpdf.file_picker.askopenfilename", return_value=source):
            self.widget("Single PDF").invoke()
            self.pump(lambda: export.instate(["!disabled"]))

        def press(key):
            focus = self.root.focus_get()
            assert focus is not None
            focus.event_generate(f"<KeyPress-{key}>")
            self.root.update()

        self.root.focus_force()
        self.root.update()
        press("Prior")
        self.assertEqual(edit.selected, 0)
        press("Next")
        press("Next")
        self.assertEqual(edit.selected, 1)
        press("Prior")
        self.assertEqual(edit.selected, 0)
        press("k")
        self.assertEqual(edit.pages[0].rotation, 270)
        press("l")
        self.assertEqual(edit.pages[0].rotation, 0)

        self.notebook.select(0)
        press("Delete")
        press("l")
        self.assertEqual([(page.index, page.rotation) for page in edit.pages], [(0, 0), (1, 0)])
        self.notebook.select(self.tab)
        edit.busy = True
        edit._update_buttons()
        press("Delete")
        press("l")
        self.assertEqual([(page.index, page.rotation) for page in edit.pages], [(0, 0), (1, 0)])
        edit.busy = False
        edit._update_buttons()

        edit.strip.focus_force()
        press("Right")
        self.assertEqual(edit.selected, 1)
        press("Delete")
        press("Delete")
        self.assertEqual([page.index for page in edit.pages], [0])

    def test_multiple_file_picker_edit_and_prompt_on_every_export(self):
        first = self.pdf("first.pdf", 2)
        second = self.pdf("second.pdf", 2)
        output = os.path.join(self.scratch.name, "edited.pdf")
        export = self.widget("Export PDF")
        with patch("quantumpdf.file_picker.askopenfilenames", return_value=(first, second)):
            self.widget("Multiple PDFs").invoke()
            self.pump(lambda: export.instate(["!disabled"]))
        self.widget("Rotate +90°").invoke()
        self.widget("Rotate -90°").invoke()
        self.widget("Rotate +180°").invoke()
        self.widget("Rotate -180°").invoke()
        self.widget("Delete Page").invoke()
        self.widget("Rotate -90°").invoke()
        with patch("quantumpdf.file_picker.asksaveasfilename", side_effect=["", output, ""]) as save, \
                patch("tkinter.messagebox.showinfo") as success:
            export.invoke()
            self.assertFalse(os.path.exists(output))
            export.invoke()
            self.pump(lambda: success.called)
            export.invoke()
            self.assertEqual(save.call_count, 3)
        with pymupdf.open(output) as pdf:
            self.assertEqual([page.get_text().strip() for page in pdf], ["first.pdf #2", "second.pdf #1", "second.pdf #2"])
            self.assertEqual([page.rotation for page in pdf], [270, 0, 0])