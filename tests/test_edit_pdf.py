import os
import tempfile
import unittest
from concurrent.futures import CancelledError
from threading import Event

import pymupdf


class EditPDFTests(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.first = os.path.join(scratch.name, "first.pdf")
        self.second = os.path.join(scratch.name, "second.pdf")
        self.output = os.path.join(scratch.name, "output.pdf")
        for path, labels in [(self.first, ["First", "Delete me"]), (self.second, ["Third", "Fourth", "Fifth"])]:
            with pymupdf.open() as pdf:
                for label in labels:
                    page = pdf.new_page(width=200, height=300)
                    page.insert_text((30, 40), label)
                pdf[0].set_rotation(90)
                pdf.save(path)

    def test_export_applies_edits_in_input_order_without_changing_sources(self):
        from quantumpdf.sections.edit_pdf.main import export_pdf, load_pages

        pages = load_pages((self.first, self.second))
        del pages[1]
        pages = [page.rotated(turn) for page, turn in zip(pages, (-90, 90, 180, -180))]
        export_pdf(tuple(pages), self.output, (self.first, self.second))
        with pymupdf.open(self.output) as pdf:
            self.assertEqual([page.get_text().strip() for page in pdf], ["First", "Third", "Fourth", "Fifth"])
            self.assertEqual([page.rotation for page in pdf], [0, 180, 180, 180])
        with pymupdf.open(self.first) as pdf:
            self.assertEqual([page.rotation for page in pdf], [90, 0])

    def test_export_refuses_to_overwrite_any_input_even_if_all_its_pages_are_deleted(self):
        from quantumpdf.sections.edit_pdf.main import export_pdf, load_pages

        with self.assertRaisesRegex(ValueError, "source PDF"):
            export_pdf(tuple(load_pages((self.first,))), self.second, (self.first, self.second))
        with pymupdf.open(self.second) as pdf:
            self.assertEqual(len(pdf), 3)

    def test_cancelled_export_keeps_the_previous_destination(self):
        from quantumpdf.sections.edit_pdf.main import export_pdf, load_pages

        with open(self.output, "wb") as stream:
            stream.write(b"previous contents")
        cancelled = Event()
        cancelled.set()
        with self.assertRaises(CancelledError):
            export_pdf(tuple(load_pages((self.first,))), self.output, (self.first,), cancelled)
        with open(self.output, "rb") as stream:
            self.assertEqual(stream.read(), b"previous contents")

    def test_export_rejects_an_empty_document(self):
        from quantumpdf.sections.edit_pdf.main import export_pdf

        with self.assertRaises(ValueError):
            export_pdf((), self.output, (self.first,))
        self.assertFalse(os.path.exists(self.output))

    def test_preview_respects_existing_and_pending_rotation_without_stretching(self):
        from quantumpdf.sections.edit_pdf.main import load_pages, render_page

        page = load_pages((self.first,))[0]
        before = render_page(page, 150, 150)
        after = render_page(page.rotated(-90), 150, 150)
        self.assertEqual((before.width, before.height), (150, 100))
        self.assertEqual((after.width, after.height), (100, 150))

    def test_load_rejects_invalid_input(self):
        from quantumpdf.sections.edit_pdf.main import load_pages

        with self.assertRaisesRegex(ValueError, "invalid.pdf"):
            load_pages((self.first, os.path.join(os.path.dirname(self.first), "invalid.pdf")))
