"""Load PDF pages, render previews, and export a new edited PDF."""

import os
import tempfile
from concurrent.futures import CancelledError
from dataclasses import dataclass, replace
from itertools import groupby
from operator import attrgetter

import pikepdf
import pymupdf


@dataclass(frozen=True, slots=True)
class EditPage:
    source: str
    index: int
    rotation: int = 0

    def rotated(self, degrees: int) -> "EditPage":
        return replace(self, rotation=(self.rotation + degrees) % 360)


def load_pages(sources: tuple[str, ...]) -> list[EditPage]:
    pages = []
    for source in sources:
        try:
            with pikepdf.open(source) as pdf:
                if pdf.is_encrypted:
                    raise ValueError("Use the Decode tab first to unlock this PDF.")
                if not pdf.pages:
                    raise ValueError("The document has no pages.")
                pages.extend(EditPage(source, index) for index in range(len(pdf.pages)))
        except pikepdf.PasswordError as exc:
            raise ValueError(f"{source}: Use the Decode tab first to unlock this PDF.") from exc
        except (OSError, pikepdf.PdfError, ValueError) as exc:
            raise ValueError(f"{source}: {exc}") from exc
    return pages


def render_page(page: EditPage, max_width: int, max_height: int) -> pymupdf.Pixmap:
    # Called only on the Tk thread, like the existing Convert tab.
    with pymupdf.open(page.source) as pdf:
        source_page = pdf[page.index]
        width, height = source_page.rect.width, source_page.rect.height
        if page.rotation % 180:
            width, height = height, width
        scale = min(max_width / width, max_height / height)
        matrix = pymupdf.Matrix(scale, scale).prerotate(page.rotation)
        return source_page.get_pixmap(matrix=matrix, colorspace=pymupdf.csRGB)


def export_pdf(pages: tuple[EditPage, ...], destination: str, sources: tuple[str, ...], cancelled=None) -> None:
    if not pages:
        raise ValueError("Keep at least one page before exporting.")
    output = os.path.normcase(os.path.realpath(destination))
    for source in sources:
        if output == os.path.normcase(os.path.realpath(source)) or (
            os.path.exists(output) and os.path.exists(source) and os.path.samefile(output, source)
        ):
            raise ValueError("Choose a new filename; export cannot overwrite a source PDF.")

    def check_cancelled():
        if cancelled is not None and cancelled.is_set():
            raise CancelledError()

    with pikepdf.Pdf.new() as pdf:
        min_version = "1.3"
        for source, group in groupby(pages, key=attrgetter("source")):
            check_cancelled()
            selected = tuple(group)
            start = len(pdf.pages)
            with pikepdf.open(source) as original:
                pdf.add_pages_from(original, pages=[page.index for page in selected])
                if tuple(map(int, original.pdf_version.split("."))) > tuple(map(int, min_version.split("."))):
                    min_version = original.pdf_version
            for offset, page in enumerate(selected):
                if page.rotation:
                    pdf.pages[start + offset].rotate(page.rotation, relative=True)

        check_cancelled()
        # Stage beside the destination so an error or cancellation leaves it intact.
        fd, temporary = tempfile.mkstemp(prefix=".quantumpdf-", suffix=".pdf", dir=os.path.dirname(output))
        os.close(fd)
        try:
            pdf.save(temporary, min_version=min_version)
            check_cancelled()
            os.replace(temporary, output)
        finally:
            if os.path.exists(temporary):
                os.unlink(temporary)
