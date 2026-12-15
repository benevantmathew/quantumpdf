"""The Edit notebook tab and its page preview strip."""

import os
import tkinter as tk
from concurrent.futures import CancelledError
from queue import Empty, Queue
from threading import Event, Thread
from tkinter import messagebox, ttk

from quantumpdf import file_picker
from quantumpdf.sections.edit_pdf.main import export_pdf, load_pages, render_page


PDF_TYPES = [("PDF files", "*.pdf")]
THUMB_WIDTH = 94
THUMB_HEIGHT = 74
STRIP_HEIGHT = 102


class EditTab:
    def __init__(self, tab: ttk.Frame, colors: dict):
        self.tab = tab
        self.colors = colors
        self.pages = []
        self.sources = ()
        self.selected = 0
        self.results = Queue()
        self.cancel_export = Event()
        self.busy = False
        self.preview_job = None
        self.strip_job = None
        self.poll_job = None
        self.preview_image = None
        self.thumbnails = {}
        self._build()
        self._update_buttons()
        self._bind_shortcuts()
        self.tab.bind("<Destroy>", self._destroy)

    def _bind_shortcuts(self):
        self.window = self.tab.winfo_toplevel()
        shortcuts = {
            "<Delete>": self.delete_button.invoke,
            "<k>": self.rotate_buttons[1].invoke,
            "<l>": self.rotate_buttons[0].invoke,
            "<Prior>": lambda: self._select_page(self.selected - 1),
            "<Next>": lambda: self._select_page(self.selected + 1),
        }

        def dispatch(action):
            if self.tab.master.select() == str(self.tab) and self.pages and not self.busy:
                action()
                return "break"
            return None

        self.shortcut_bindings = {
            sequence: self.window.bind(sequence, lambda _event, action=action: dispatch(action), add="+")
            for sequence, action in shortcuts.items()
        }

    def _destroy(self, _event):
        for sequence, binding in self.shortcut_bindings.items():
            self.window.unbind(sequence, binding)
        self.cancel_export.set()
        for widget, job in ((self.preview, self.preview_job), (self.strip, self.strip_job),
                            (self.tab, self.poll_job)):
            if job is not None:
                widget.after_cancel(job)

    def _build(self):
        toolbar = ttk.Frame(self.tab, style="Section.TFrame")
        toolbar.pack(fill="x", pady=(0, 8))
        self.open_buttons = []
        for text, multiple in [("Single PDF", False), ("Multiple PDFs", True)]:
            button = ttk.Button(toolbar, text=text, command=lambda m=multiple: self._pick_files(m))
            button.pack(side="left", padx=(0, 6))
            self.open_buttons.append(button)

        workspace = ttk.Frame(self.tab, style="Section.TFrame")
        workspace.pack(fill="both", expand=True)
        workspace.columnconfigure(0, weight=1)
        workspace.rowconfigure(0, weight=1)
        canvas_bg = self.colors["input_background_color"]
        self.preview = tk.Canvas(workspace, bg=canvas_bg, highlightthickness=0, width=1, height=1)
        self.preview.grid(row=0, column=0, sticky="nsew")
        self.preview.bind("<Configure>", self._schedule_preview)
        self.strip = tk.Canvas(workspace, bg=canvas_bg, highlightthickness=0,
                               width=1, height=STRIP_HEIGHT, takefocus=True)
        self.strip.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        scrollbar = ttk.Scrollbar(workspace, orient="horizontal", command=self.strip.xview)
        scrollbar.grid(row=2, column=0, sticky="ew")
        self.scrollbar = scrollbar
        self.strip.configure(xscrollincrement=16, xscrollcommand=self._strip_scrolled)
        self.strip.bind("<Configure>", self._schedule_strip)
        self.strip.bind("<Button-1>", self._select_thumbnail)
        self.strip.bind("<Left>", lambda _event: self._select_page(self.selected - 1))
        self.strip.bind("<Right>", lambda _event: self._select_page(self.selected + 1))
        self.strip.bind("<MouseWheel>", lambda e: self.strip.xview_scroll(-1 if e.delta > 0 else 1, "units"))
        self.strip.bind("<Button-4>", lambda _e: self.strip.xview_scroll(-1, "units"))
        self.strip.bind("<Button-5>", lambda _e: self.strip.xview_scroll(1, "units"))

        actions = ttk.Frame(workspace, style="Section.TFrame")
        actions.grid(row=0, column=1, rowspan=3, padx=(12, 0), sticky="ns")
        ttk.Label(actions, text="Page actions", style="Body.TLabel").pack(anchor="w", pady=(0, 4))
        self.delete_button = ttk.Button(actions, text="Delete Page", command=self._delete_page)
        self.delete_button.pack(fill="x", pady=2)
        self.rotate_buttons = []
        for degrees in (90, -90, 180, -180):
            sign = "+" if degrees > 0 else "-"
            button = ttk.Button(actions, text=f"Rotate {sign}{abs(degrees)}°",
                                command=lambda d=degrees: self._rotate_page(d))
            button.pack(fill="x", pady=1)
            self.rotate_buttons.append(button)
        self.export_button = ttk.Button(actions, text="Export PDF", command=self._export)
        self.export_button.pack(fill="x", pady=(8, 1))
        self.cancel_button = ttk.Button(actions, text="Cancel Export", command=self.cancel_export.set)
        self.status = ttk.Label(self.tab, text="Choose a single PDF or multiple PDFs to start.",
                                style="Muted.TLabel", width=1)
        self.status.pack(fill="x", pady=(7, 0))

    def _update_buttons(self):
        ready = bool(self.pages) and not self.busy
        for button in self.open_buttons:
            button.state(["disabled" if self.busy else "!disabled"])
        for button in [*self.rotate_buttons, self.export_button]:
            button.state(["!disabled" if ready else "disabled"])
        self.delete_button.state(["!disabled" if ready and len(self.pages) > 1 else "disabled"])

    def _pick_files(self, multiple):
        if multiple:
            sources = tuple(file_picker.askopenfilenames(parent=self.tab, title="Select PDFs to edit", filetypes=PDF_TYPES))
        else:
            source = file_picker.askopenfilename(parent=self.tab, title="Select a PDF to edit", filetypes=PDF_TYPES)
            sources = (source,) if source else ()
        if sources:
            self._run("Loading PDFs…", load_pages, sources, on_success=lambda pages: self._loaded(sources, pages))

    def _loaded(self, sources, pages):
        self.sources = sources
        self.pages = pages
        self.thumbnails.clear()
        self.strip.xview_moveto(0)
        self._refresh_strip()
        self._select_page(0)

    def _select_thumbnail(self, event):
        self.strip.focus_set()
        index = int(self.strip.canvasx(event.x)) // THUMB_WIDTH
        if 0 <= index < len(self.pages):
            self._select_page(index)

    def _select_page(self, index):
        if not self.pages:
            return
        self.selected = min(len(self.pages) - 1, max(0, index))
        left = self.selected * THUMB_WIDTH
        right = left + THUMB_WIDTH
        visible_left = self.strip.canvasx(0)
        visible_width = self.strip.winfo_width()
        total = len(self.pages) * THUMB_WIDTH
        if left < visible_left:
            self.strip.xview_moveto(left / total)
        elif right > visible_left + visible_width:
            self.strip.xview_moveto((right - visible_width + 16) / total)
        self._update_status()
        self._schedule_preview()
        self._schedule_strip()

    def _update_status(self):
        if not self.busy and self.pages:
            page = self.pages[self.selected]
            self.status.configure(text=f"Page {self.selected + 1} of {len(self.pages)}  •  "
                                       f"{os.path.basename(page.source)}, page {page.index + 1}")

    def _delete_page(self):
        if len(self.pages) > 1:
            page = self.pages.pop(self.selected)
            self.thumbnails.pop(page, None)
            self._refresh_strip()
            self._select_page(self.selected)
            self._update_buttons()

    def _rotate_page(self, degrees):
        page = self.pages[self.selected]
        self.thumbnails.pop(page, None)
        self.pages[self.selected] = page.rotated(degrees)
        self._schedule_preview()
        self._schedule_strip()

    def _refresh_strip(self):
        self.strip.configure(scrollregion=(0, 0, len(self.pages) * THUMB_WIDTH, STRIP_HEIGHT))
        self._schedule_strip()

    def _strip_scrolled(self, first, last):
        self.scrollbar.set(first, last)
        self._schedule_strip()

    def _schedule_strip(self, _event=None):
        if self.strip_job is None:
            self.strip_job = self.strip.after_idle(self._draw_strip)

    def _draw_strip(self):
        self.strip_job = None
        self.strip.delete("all")
        left = max(0, int(self.strip.canvasx(0)))
        start = left // THUMB_WIDTH
        end = min(len(self.pages), (left + self.strip.winfo_width()) // THUMB_WIDTH + 1)
        old = self.thumbnails
        self.thumbnails = {}
        for index in range(start, end):
            page = self.pages[index]
            x = index * THUMB_WIDTH
            selected = index == self.selected
            background = self.colors["accent_color" if selected else "section_background_color"]
            foreground = self.colors["accent_foreground_color" if selected else "foreground_color"]
            self.strip.create_rectangle(x + 3, 3, x + THUMB_WIDTH - 3, STRIP_HEIGHT - 3,
                                        fill=background, outline="")
            if page not in old:
                old[page] = self._photo(page, THUMB_WIDTH - 16, THUMB_HEIGHT)
            image = self.thumbnails[page] = old[page]
            if image is not None:
                self.strip.create_image(x + THUMB_WIDTH // 2, 42, image=image)
            self.strip.create_text(x + THUMB_WIDTH // 2, 89, text=str(index + 1), fill=foreground)

    def _schedule_preview(self, _event=None):
        if self.preview_job is not None:
            self.preview.after_cancel(self.preview_job)
        self.preview_job = self.preview.after(60, self._draw_preview)

    def _draw_preview(self):
        self.preview_job = None
        width, height = self.preview.winfo_width(), self.preview.winfo_height()
        self.preview.delete("all")
        self.preview_image = None
        if min(width, height) < 20:
            return
        if self.pages:
            self.preview_image = self._photo(self.pages[self.selected], min(width - 20, 1200), min(height - 20, 1200))
        if self.preview_image is not None:
            image = self.preview_image
            left = width // 2 - image.width() // 2
            top = height // 2 - image.height() // 2
            self.preview.create_rectangle(left - 1, top - 1, left + image.width(), top + image.height(),
                                          outline=self.colors["button_background_color"])
            self.preview.create_image(left, top, image=image, anchor="nw")
        else:
            text = "Preview unavailable" if self.pages else "No pages loaded"
            self.preview.create_text(width // 2, height // 2, text=text, fill=self.colors["muted_foreground_color"])

    def _photo(self, page, width, height):
        try:
            pixmap = render_page(page, width, height)
            return tk.PhotoImage(master=self.tab, data=pixmap.tobytes("ppm"), format="PPM")
        except (OSError, RuntimeError, ValueError, IndexError, tk.TclError):
            return None

    def _export(self):
        destination = file_picker.asksaveasfilename(parent=self.tab, title="Export edited PDF as",
                                                   defaultextension=".pdf", filetypes=PDF_TYPES)
        if not destination:
            return
        self.cancel_export.clear()
        self.cancel_button.pack(fill="x", pady=1)
        self._run("Exporting PDF…", export_pdf, tuple(self.pages), destination, self.sources, self.cancel_export,
                  on_success=lambda _: messagebox.showinfo("Export complete", f"Saved to:\n{destination}", parent=self.tab))

    def _run(self, status, operation, *args, on_success):
        self.busy = True
        self._update_buttons()
        self.status.configure(text=status)

        def worker():
            try:
                self.results.put((operation(*args), None))
            except Exception as exc:
                self.results.put((None, exc))

        Thread(target=worker).start()
        self.poll_job = self.tab.after(40, self._finish, on_success)

    def _finish(self, on_success):
        try:
            result, error = self.results.get_nowait()
        except Empty:
            self.poll_job = self.tab.after(40, self._finish, on_success)
            return
        self.poll_job = None
        self.busy = False
        self.cancel_button.pack_forget()
        if error is None:
            on_success(result)
        elif not isinstance(error, CancelledError):
            messagebox.showerror("PDF editing failed", str(error), parent=self.tab)
        self._update_buttons()
        if self.pages:
            self._update_status()
        else:
            self.status.configure(text="Choose a single PDF or multiple PDFs to start.")