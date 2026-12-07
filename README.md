<p align="center">
  <img src="assets/pdf-chomper-mascot.png" alt="PDF Chomper mascot" width="380" />
</p>

<h1 align="center">PDF Chomper</h1>

<p align="center">
  A quiet little bookworm that eats oversized PDF megabytes.<br />
  <strong>100% offline. Zero Python dependencies. macOS, Windows, and Linux.</strong>
</p>

---

## Why PDF Chomper?

- **Private by design**: Your decks and documents never leave your machine — no uploads, no file-size paywalls, no accounts.
- **Zero setup bloat**: Pure Python 3 standard library under the hood, powered locally by Ghostscript.
- **Double-click friendly**: Launch [`PDF Chomper.command`](PDF%20Chomper.command) (macOS) or [`PDF Chomper.bat`](PDF%20Chomper.bat) (Windows) and drag-and-drop PDFs straight into the window.
- **Scriptable when you need it**: Pass `--dpi`, `--output`, and `--plain` for clean CLI automation.

```text
         .-----.     PDF Chomper
    __  /  o o  \    Quietly eats bloated PDF megabytes.
   (  \/   VVV   )   100% offline • Ghostscript-powered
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

## Quick Start

### 1. Prerequisites

PDF Chomper needs **Python 3** and **Ghostscript** installed once on your system.

- **macOS**:
  ```bash
  brew install ghostscript
  ```
  *(If you don't have Homebrew yet, install it from [brew.sh](https://brew.sh).)*

- **Windows**:
  1. Install Python 3 from [python.org](https://www.python.org/downloads/) (check **"Add python.exe to PATH"**).
  2. Install Ghostscript via `winget`:
     ```cmd
     winget install ArtifexSoftware.GhostScript
     ```
     *Or download the installer from [ghostscript.com](https://ghostscript.com/releases.html).*

- **Linux**:
  ```bash
  sudo apt install ghostscript   # Debian / Ubuntu
  sudo dnf install ghostscript   # Fedora / RHEL
  ```

### 2. Run PDF Chomper

#### Method 1: Double-Click (Easiest)
- **macOS**: Double-click **`PDF Chomper.command`** in Finder.
  > *If macOS blocks the first launch, right-click `PDF Chomper.command` and choose **Open**.*
- **Windows**: Double-click **`PDF Chomper.bat`** in File Explorer.

Drag and drop your PDF into the terminal window, press `[Enter]` for the default `96 DPI` Slide Deck setting, and PDF Chomper saves `<name>_compressed_96dpi.pdf` right next to your original file.

#### Method 2: Interactive Terminal
```bash
# macOS / Linux
python3 pdf_chomper.py

# Windows
python pdf_chomper.py
# or: py -3 pdf_chomper.py
```

#### Method 3: Direct CLI
```bash
# Compress with the 96 DPI preset
python3 pdf_chomper.py presentation.pdf --dpi 96

# Save to a custom output path
python3 pdf_chomper.py presentation.pdf --dpi 150 --output final_compressed.pdf

# Script-friendly output (no mascot art, colors, or spinner)
python3 pdf_chomper.py presentation.pdf --dpi 96 --plain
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
<summary>Technical notes: how PDF Chomper shrinks PDFs (DPI vs. Ghostscript QFactor)</summary>

### Ghostscript Command Executed

PDF Chomper locates `gs` (macOS/Linux) or `gswin64c` / `gswin32c` (Windows) and runs:

```bash
<gs_binary> -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dNOPAUSE -dQUIET -dBATCH \
   -dDownsampleColorImages=true -dColorImageResolution=<DPI> \
   -dDownsampleGrayImages=true -dGrayImageResolution=<DPI> \
   -sOutputFile=<OUTPUT_PATH> <INPUT_PATH>
```

### Why DPI Downsampling is the Primary Lever

In presentation decks and documents (Keynote, PowerPoint, Google Slides exports), bloated file sizes (50–100 MB+) are almost exclusively caused by embedded oversized images (e.g., 12–24 megapixel phone photos or uncompressed graphics dropped onto a slide where they only display at 800×600 points).

- **DPI Downsampling** shrinks the underlying pixel matrix ($W \times H$). Dropping from 300+ DPI to 96 or 150 DPI reduces total pixel count quadratically ($O(n^2)$), shedding **70% to 90%** of the file weight with virtually no visible degradation on screen displays or projectors.
- **JPEG Re-quantization** merely alters the compression ratio of existing pixels. Pushing quality lower introduces visible blockiness, color banding on gradients, and blurry text in screenshots for only marginal additional size savings.

### How Ghostscript Manages JPEG Compression (`QFactor`)

Ghostscript does not have a simple `-dQuality=80` switch for PDF generation (`-sDEVICE=pdfwrite`). Instead, it uses Adobe PostScript Distiller parameters via **`QFactor`**:

- **Inverted Scale**: Unlike the standard 1–100 quality scale, `QFactor` is a quantization multiplier:
  - `QFactor 0.15` $\approx$ ~95% Quality (Near-lossless, larger file)
  - `QFactor 0.30` $\approx$ ~85% Quality (High quality)
  - `QFactor 0.90` $\approx$ ~75% Quality (**Ghostscript default**)
  - `QFactor 1.30` $\approx$ ~50% Quality (Noticeable artifacts)
- **The Sweet Spot**: Ghostscript's default `QFactor 0.9` is already finely tuned for PDF downsampling at the "knee of the compression curve."
- **Design Decision**: To preserve a fast, frictionless, single-question terminal workflow, PDF Chomper intentionally controls compression through target DPI rather than forcing users to balance both resolution and quantization settings.

</details>

---

## License

This project is released into the public domain under [The Unlicense](LICENSE). You are free to copy, modify, publish, use, compile, sell, or distribute this software for any purpose, commercial or non-commercial.
