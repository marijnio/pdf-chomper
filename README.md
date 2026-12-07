<p align="center">
  <img src="assets/pdf-chomper-mascot.png" alt="PDF Chomper mascot" width="380" />
</p>

<h1 align="center">PDF Chomper</h1>

<p align="center">
  A quiet little bookworm that eats oversized PDF megabytes.<br />
  <strong>100% offline. Pure Python. macOS, Windows, and Linux.</strong>
</p>

<p align="center">
  <a href="https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest">
    <img src="https://img.shields.io/github/v/release/marijnio/my-terminal-pdf-compressor?label=Download&style=for-the-badge" alt="Download Latest Release" />
  </a>
</p>

---

## Why PDF Chomper?

- **Private by design**: Your decks and documents never leave your machine — no uploads, no file-size paywalls, no accounts.
- **Pure Python engine**: Powered by [`pypdf`](https://pypi.org/project/pypdf/) (BSD-3-Clause) and [`Pillow`](https://pypi.org/project/Pillow/) (MIT-CMU) — no Ghostscript or system binaries required.
- **Double-click friendly**: Launch [`PDF Chomper.command`](PDF%20Chomper.command) (macOS) or [`PDF Chomper.bat`](PDF%20Chomper.bat) (Windows) and drag-and-drop PDFs straight into the window.
- **Scriptable when you need it**: Pass `--dpi`, `--output`, and `--plain` for clean CLI automation.

```text
         .-----.     PDF Chomper
    __  /  o o  \    Quietly eats bloated PDF megabytes.
   (  \/   VVV   )   100% offline • Pure Python
    '---\-------'

Drop a PDF here (or 'q' to quit): ~/Desktop/Q4_Deck.pdf

Q4_Deck.pdf (64.20 MB)

How hungry?
  1) Deep Chomp    — smallest file, email & chat        (72 DPI)
  2) Slide Deck    — crisp on screens & projectors      (96 DPI)  [default]
  3) Everyday      — balanced for reading & sharing     (150 DPI)
  4) Light Nibble  — subtle trim, print-safe            (300 DPI)
  5) Custom DPI    — enter your own number

Pick [1-5] (Enter for 2): 2

         .-----.
    __  /  ^ ^  \    Good meal. 56.52 MB gone (88.0% smaller).
   (  \/   ___   )
    '---\-------'

  Before  ████████████████████   64.20 MB  (67,318,579 bytes)
  After   ██░░░░░░░░░░░░░░░░░░    7.68 MB  (8,053,063 bytes)
  DPI     96
  Saved   /Users/you/Desktop/Q4_Deck_compressed_96dpi.pdf
```

---

## Download

Download a standalone executable for your platform — **no Python installation required**:

| Platform | Download |
| :--- | :--- |
| **macOS** (Apple Silicon — M1/M2/M3/M4) | [PDF-Chomper-macOS-AppleSilicon.zip](https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest/download/PDF-Chomper-macOS-AppleSilicon.zip) |
| **macOS** (Intel) | [PDF-Chomper-macOS-Intel.zip](https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest/download/PDF-Chomper-macOS-Intel.zip) |
| **Windows** (64-bit) | [PDF-Chomper-Windows-x64.zip](https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest/download/PDF-Chomper-Windows-x64.zip) |
| **Linux** (64-bit) | [pdf-chomper-linux-x64.tar.gz](https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest/download/pdf-chomper-linux-x64.tar.gz) |

View all releases, release notes, and `SHA256SUMS.txt` on the [Latest Release page](https://github.com/marijnio/my-terminal-pdf-compressor/releases/latest).

### How to run
1. Unzip the downloaded archive.
2. Double-click **`PDF Chomper`** (macOS) or **`PDF Chomper.exe`** (Windows), or run `./pdf-chomper` in your terminal on Linux.
3. Drag and drop a PDF into the window, press `[Enter]` for the default `96 DPI` Slide Deck preset, and PDF Chomper saves `<name>_compressed_96dpi.pdf` right next to your original file.

> [!NOTE]
> **First-run security notice (unsigned open-source binaries)**
> - **macOS**: If macOS blocks the first launch, open **System Settings → Privacy & Security** and click **Open Anyway** (or run `xattr -d com.apple.quarantine "PDF Chomper"` in Terminal).
> - **Windows**: If Windows SmartScreen appears, click **More info → Run anyway**.

---

## Run from Source (Python 3.10+)

### 1. Prerequisites

PDF Chomper needs **Python 3.10+** and two lightweight Python packages (`pypdf` and `Pillow`).

- **macOS / Linux**:
  ```bash
  python3 -m venv .venv
  .venv/bin/pip install -r requirements.txt
  ```

- **Windows**:
  1. Install Python 3 from [python.org](https://www.python.org/downloads/) (check **"Add python.exe to PATH"**).
  2. Set up the local environment:
     ```cmd
     py -3 -m venv .venv
     .venv\Scripts\pip install -r requirements.txt
     ```

Both [`PDF Chomper.command`](PDF%20Chomper.command) and [`PDF Chomper.bat`](PDF%20Chomper.bat) automatically detect and use `.venv` when present.

### 2. Run PDF Chomper

#### Method 1: Double-Click (Easiest)
- **macOS**: Double-click **`PDF Chomper.command`** in Finder.
  > *If macOS blocks the first launch, right-click `PDF Chomper.command` and choose **Open**.*
- **Windows**: Double-click **`PDF Chomper.bat`** in File Explorer.

Drag and drop your PDF into the terminal window, press `[Enter]` for the default `96 DPI` Slide Deck setting, and PDF Chomper saves `<name>_compressed_96dpi.pdf` right next to your original file.

#### Method 2: Interactive Terminal
```bash
# macOS / Linux
.venv/bin/python pdf_chomper.py

# Windows
.venv\Scripts\python pdf_chomper.py
```

#### Method 3: Direct CLI
```bash
# Compress with the 96 DPI preset
.venv/bin/python pdf_chomper.py presentation.pdf --dpi 96

# Save to a custom output path
.venv/bin/python pdf_chomper.py presentation.pdf --dpi 150 --output final_compressed.pdf

# Script-friendly output (no mascot art, colors, or spinner)
.venv/bin/python pdf_chomper.py presentation.pdf --dpi 96 --plain
```

---

## Options Reference

| Flag | Description |
| :--- | :--- |
| `input` | Optional path to input `.pdf` file. Prompts interactively if omitted. |
| `-d`, `--dpi` | Target DPI for image downsampling (`72`, `96`, `150`, `300`, or custom). |
| `-o`, `--output` | Custom destination path (default: `<name>_compressed_<dpi>dpi.pdf`). |
| `--plain` | Disable mascot art, ANSI colors, and spinner animation (also honors `NO_COLOR`). |
| `-v`, `--version` | Show version (`PDF Chomper 1.0.0`) and exit. |
| `-h`, `--help` | Show usage options and exit. |

---

<details>
<summary>Technical notes: how PDF Chomper shrinks PDFs in pure Python</summary>

### Content-Stream DPI Calculation

In presentation decks and documents (Keynote, PowerPoint, Google Slides exports), bloated file sizes (50–100 MB+) are almost exclusively caused by oversized embedded images rendered at a fraction of their native pixel dimensions.

PDF Chomper inspects each page's PDF content stream (plus nested `/Subtype /Form` XObjects) while tracking the graphics state stack (`q` / `Q`) and Current Transformation Matrix (`cm`):

1. For every image placement (`Do`), it computes the actual rendered width and height on the page in PDF points (`hypot(a, b)` and `hypot(c, d)` scaled by `/UserUnit`), converts to inches (`/ 72`), and multiplies by the target DPI.
2. If the same image XObject is placed multiple times across pages (e.g., as a small thumbnail and a full-slide background), PDF Chomper uses the **largest** rendered size so it never over-downsamples a shared asset.

### Downsampling, Transparency, & Stream Cleanup

- **Lanczos resizing (never upscaling)**: Oversized images are resized cleanly with `Pillow` (`Image.Resampling.LANCZOS`) while preserving aspect ratio. Images already smaller than the target DPI are never upscaled.
- **Transparency & modes**: Alpha channels and `/SMask` transparency masks are preserved cleanly; fully opaque `RGBA`/`LA` images are converted to `RGB`/`L` for better compression, and 1-bit stencil masks (`/ImageMask`) are left untouched.
- **Balanced JPEG quality (`75`) + size guard**: Photographic images are re-encoded at JPEG quality `75` (the sweet spot between crisp slide visuals and compact file size). If re-encoding an image does not shrink its encoded stream, PDF Chomper keeps the original stream.
- **PDF-level deduplication**: Page content streams are Flate-compressed and duplicate/unreferenced PDF objects are removed via `pypdf`.

</details>

---

## License

This project is released into the public domain under [The Unlicense](LICENSE). You are free to copy, modify, publish, use, compile, sell, or distribute this software for any purpose, commercial or non-commercial.
