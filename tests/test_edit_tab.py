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
        press("d")
        self.assertEqual([page.index for page in edit.pages], [0])
        press("d")
        press("Delete")
        self.assertEqual([page.index for page in edit.pages], [0])

    def load_single(self, count):
        source = self.pdf("reorder.pdf", count)
        with patch("quantumpdf.file_picker.askopenfilename", return_value=source):
            self.widget("Single PDF").invoke()
            self.pump(lambda: self.widget("Export PDF").instate(["!disabled"]))
        return self.app.edit_tab

    def test_context_menu_moves_clicked_page_to_front_and_back(self):
        edit = self.load_single(4)
        strip = edit.strip
        self.addCleanup(lambda: getattr(edit, "page_menu", None) and edit.page_menu.unpost())
        second = int(strip.canvasx(0))
        from quantumpdf.gui.edit_tab import THUMB_WIDTH
        strip.event_generate("<Button-3>", x=THUMB_WIDTH * 3 // 2 - second, y=30)
        self.assertEqual(edit.selected, 1)
        edit.page_menu.invoke("Move to Front")
        edit.page_menu.unpost()
        self.assertEqual([page.index for page in edit.pages], [1, 0, 2, 3])
        edit.preview.event_generate("<Button-3>", x=30, y=30)
        edit.page_menu.invoke("Move to Back")
        edit.page_menu.unpost()
        self.assertEqual([page.index for page in edit.pages], [0, 2, 3, 1])
        self.assertEqual(edit.selected, 3)
        edit.preview.event_generate("<Button-3>", x=30, y=30)
        self.assertEqual(str(edit.page_menu.entrycget("Move Next", "state")), "disabled")
        edit.page_menu.invoke("Move Previous")
        edit.page_menu.unpost()
        self.assertEqual([page.index for page in edit.pages], [0, 2, 1, 3])
        self.assertEqual(edit.selected, 2)
        edit.preview.event_generate("<Button-3>", x=30, y=30)
        edit.page_menu.invoke("Move Next")
        edit.page_menu.unpost()
        self.assertEqual([page.index for page in edit.pages], [0, 2, 3, 1])

    def test_drag_reorders_between_sources_and_export_keeps_new_order(self):
        from quantumpdf.gui.edit_tab import THUMB_WIDTH

        first = self.pdf("first.pdf", 2)
        second = self.pdf("second.pdf", 2)
        output = os.path.join(self.scratch.name, "reordered.pdf")
        export = self.widget("Export PDF")
        with patch("quantumpdf.file_picker.askopenfilenames", return_value=(first, second)):
            self.widget("Multiple PDFs").invoke()
            self.pump(lambda: export.instate(["!disabled"]))
        strip = self.app.edit_tab.strip
        for event, x in [("<ButtonPress-1>", 20), ("<B1-Motion>", 3 * THUMB_WIDTH),
                         ("<ButtonRelease-1>", 3 * THUMB_WIDTH)]:
            strip.event_generate(event, x=x, y=30)
            self.root.update()
        with patch("quantumpdf.file_picker.asksaveasfilename", return_value=output), \
                patch("tkinter.messagebox.showinfo") as success:
            export.invoke()
            self.pump(lambda: success.called)
        with pymupdf.open(output) as pdf:
            self.assertEqual([page.get_text().strip() for page in pdf],
                             ["first.pdf #2", "second.pdf #1", "first.pdf #1", "second.pdf #2"])

    def test_drag_scrolls_to_offscreen_pages(self):
        edit = self.load_single(200)
        strip = edit.strip
        x = strip.winfo_width() - 2
        strip.event_generate("<ButtonPress-1>", x=20, y=30)
        strip.event_generate("<B1-Motion>", x=x, y=30)
        self.root.update()
        before = strip.xview()[0]
        self.pump(lambda: strip.xview()[0] > before)
        strip.event_generate("<ButtonRelease-1>", x=x, y=30)
        self.assertGreater(edit.selected, 0)
        self.assertEqual(edit.pages[edit.selected].index, 0)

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