# QuantumPDF

File and folder pickers use Zenity when available, and fall back to Tk otherwise.

QuantumPDF (`quantumpdf`) is a desktop GUI toolkit for common PDF operations.

Features:
- Merge multiple PDFs
- Extract selected pages from a PDF
- Decode password-protected PDFs
- Convert PDF pages to images
- Edit pages from one or more PDFs and export them to a new PDF

Install:

```bash
pip install quantumpdf
quantumpdf
```

Metadata commands:

```bash
quantumpdf --version
quantumpdf --author
quantumpdf --email
quantumpdf --date
```

## Edit PDFs

Open the Edit tab and choose **Single PDF** or **Multiple PDFs**. Multi-file
edits combine the selected documents into one PDF. Click a thumbnail in the
scrollable page strip to select a page. The controls on the right delete the
selected page or rotate it by +90°, −90°, +180°, or −180°.

Drag a thumbnail to an insertion marker in the strip to reorder it. Hold near
either edge to scroll to off-screen pages. Right-click a thumbnail or the page
preview to move that page to the front, to the back, or one position earlier or later.

Edit shortcuts: Delete or D removes the selected page, K rotates it 90° left,
L rotates it 90° right, and Page Up / Page Down select the previous / next page.

**Export PDF** asks for a folder and filename every time. It does not modify the
source PDFs. To edit a password-protected PDF, unlock it in the Decode tab first.

## Dark / Light Theme

quantumpdf opens in a dark theme by default. A light theme is available too.

Switch the theme for one run:

```sh
quantumpdf --theme light
quantumpdf --theme dark
```

Other per-run overrides:

```sh
quantumpdf --font_size 14 --zoom 1.3
```

Make the theme permanent by editing `~/.config/quantumpdf/settings.json`
(created from the bundled defaults on first launch):

```json
{
    "ui": {
        "theme": "dark",
        "font_family": "Arial",
        "font_size": 12,
        "tk_scaling": 1.15
    }
}
```

Supported themes are `dark` and `light`. Individual colors such as
`background_color`, `foreground_color`, `input_background_color`,
`button_background_color` and `accent_color` can also be set in the same `ui` block.
Command-line options only affect the current run and never rewrite `settings.json`.
