# QuantumPDF

QuantumPDF (`quantumpdf`) is a desktop GUI toolkit for common PDF operations.

Features:
- Merge multiple PDFs
- Extract selected pages from a PDF
- Decode password-protected PDFs
- Convert PDF pages to images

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

