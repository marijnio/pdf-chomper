# PDF Presentation Compressor (macOS & Windows)

A standalone, beginner-friendly Python 3 terminal tool for macOS and Windows that compresses PDF presentations and documents using Ghostscript.

- **Zero External Dependencies**: Built entirely with the Python standard library (`os`, `sys`, `subprocess`, `shutil`, `pathlib`, `re`, `argparse`).
- **Double-Click Launchers**:
  - **macOS**: `Compress PDF.command` (Finder)
  - **Windows**: `Compress PDF.bat` (File Explorer)
- **Drag-and-Drop Friendly**: Drag and drop PDF files directly into your terminal or command prompt window.
- **Interactive & CLI Support**: Run interactively with guided menus or automate via command-line flags.
- **Clear Size Summaries**: Displays original size, new size, space saved (MB), and reduction percentage.

---

## Prerequisites

This tool requires **Python 3** and **Ghostscript** to perform PDF downsampling and stream compression.

### On macOS

1. Check if Ghostscript is installed:
   ```bash
   which gs
   ```
2. If not installed, install it via [Homebrew](https://brew.sh):
   ```bash
   brew install ghostscript
   ```

### On Windows

1. Install Python 3 from [python.org](https://www.python.org/downloads/) (ensure **"Add python.exe to PATH"** is checked during setup).
2. Install Ghostscript via Windows Package Manager (`winget`):
   ```cmd
   winget install ArtifexSoftware.GhostScript
   ```
   *Or download the official installer directly from [ghostscript.com](https://ghostscript.com/releases.html).*

---

## How to Run

### Method 1: Double-Click (Easiest)

- **On macOS**: Double-click **`Compress PDF.command`** in Finder.
  > *Note: If macOS displays a security prompt on the first launch, right-click (or Control-click) `Compress PDF.command` and select **Open**.*
- **On Windows**: Double-click **`Compress PDF.bat`** in File Explorer.

A terminal window will open automatically, ready for you to drag and drop your PDF! When finished, press `[Enter]` to close the window.

---

### Method 2: Terminal / Command Prompt Interactive Mode

Run without arguments to start the interactive wizard:

```bash
# macOS / Linux
python3 compress_pdf.py

# Windows
python compress_pdf.py
# or: py -3 compress_pdf.py
```

1. **Provide PDF**: Drag and drop your PDF file into the terminal, or paste the file path.
2. **Choose Strength**:
   - `1) Extreme / Screen (72 DPI - maximum size reduction)`
   - `2) Display / Deck (96 DPI - balanced for screen presentations)`
   - `3) Standard / eBook (150 DPI - Ghostscript default)`
   - `4) High / Print (300 DPI - light compression)`
   - `5) Custom DPI (prompt user for integer)`
3. **Review Summary**: View before-and-after file sizes, reduction percentage, and the path to the compressed file.

The compressed file is automatically saved alongside the original file with `_compressed_<DPI>dpi.pdf` appended (e.g., `PitchDeck_compressed_96dpi.pdf`).

---

### Method 3: Command-Line Arguments (Direct)

You can also bypass prompts by providing arguments directly:

```bash
# Compress with 96 DPI preset
python compress_pdf.py presentation.pdf --dpi 96

# Compress with custom output path
python compress_pdf.py presentation.pdf --dpi 150 --output final_compressed.pdf

# Display help and options
python compress_pdf.py --help
```

---

## Options Reference

| Flag | Description |
| :--- | :--- |
| `input` | Optional path to input `.pdf` file. If omitted, prompts interactively. |
| `-d`, `--dpi` | Target DPI for image downsampling (e.g. `72`, `96`, `150`, `300`). |
| `-o`, `--output` | Custom destination file path (default: `<source>_compressed_<dpi>dpi.pdf`). |
| `-h`, `--help` | Show usage options and exit. |

---

## Ghostscript Command Executed

The tool automatically locates `gs` (macOS/Linux) or `gswin64c` / `gswin32c` (Windows) and executes:
```bash
<gs_binary> -sDEVICE=pdfwrite -dCompatibilityLevel=1.4 -dNOPAUSE -dQUIET -dBATCH \
   -dDownsampleColorImages=true -dColorImageResolution=<DPI> \
   -dDownsampleGrayImages=true -dGrayImageResolution=<DPI> \
   -sOutputFile=<OUTPUT_PATH> <INPUT_PATH>
```

---

## Technical Notes: DPI vs. JPEG Quality in Ghostscript

### Why DPI Downsampling is the Primary Lever
In presentation decks and documents (Keynote, PowerPoint, Google Slides exports), bloated file sizes (50–100MB+) are almost exclusively caused by embedded oversized images (e.g., 12–24 megapixel phone photos or uncompressed graphics dropped onto a slide where they only display at 800×600 points).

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
- **Design Decision**: To preserve a fast, frictionless, single-question terminal workflow, this tool intentionally controls compression through target DPI rather than forcing users to balance both resolution and quantization settings.

---

## License

This project is released into the public domain under [The Unlicense](file:///Users/273974/Developer/my-terminal-pdf-compressor/LICENSE). You are free to copy, modify, publish, use, compile, sell, or distribute this software for any purpose, commercial or non-commercial.

