#!/usr/bin/env python3
"""
macOS PDF Compressor using Ghostscript.
A beginner-friendly terminal tool to compress PDF presentations and documents.
Zero external Python dependencies.
"""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

# Preset DPI values for compression
PRESETS = {
    "1": ("Extreme / Screen (72 DPI - maximum size reduction)", 72),
    "2": ("Display / Deck (96 DPI - balanced for screen presentations)", 96),
    "3": ("Standard / eBook (150 DPI - Ghostscript default)", 150),
    "4": ("High / Print (300 DPI - light compression)", 300),
}

# ANSI color styling for beginner-friendly terminal UI
class Style:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    GREEN = "\033[32m"
    CYAN = "\033[36m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    MAGENTA = "\033[35m"
    DIM = "\033[2m"


def print_banner() -> None:
    print(f"\n{Style.BOLD}{Style.CYAN}=== PDF Presentation Compressor ==={Style.RESET}")
    print(f"{Style.DIM}Powered by Ghostscript • Zero external dependencies{Style.RESET}\n")


def check_ghostscript() -> str:
    """
    Verify that Ghostscript is installed and available.
    Supports macOS, Linux, and Windows (gswin64c, gswin32c, gs).
    Exits with friendly platform-specific installation instructions if not found.
    """
    # Candidate executable names depending on platform
    if sys.platform == "win32":
        candidates = ["gswin64c", "gswin32c", "gs"]
    else:
        candidates = ["gs"]

    for name in candidates:
        found = shutil.which(name)
        if found:
            return found

    # On Windows, also inspect standard installation directories
    if sys.platform == "win32":
        for program_files in [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        ]:
            gs_dir = Path(program_files) / "gs"
            if gs_dir.is_dir():
                for exe_name in ["gswin64c.exe", "gswin32c.exe"]:
                    matches = list(gs_dir.glob(f"*/bin/{exe_name}"))
                    if matches:
                        matches.sort()
                        return str(matches[-1])

    # Platform-specific installation guidance
    print(f"{Style.RED}{Style.BOLD}Error: Ghostscript was not found on your system.{Style.RESET}\n")
    if sys.platform == "darwin":
        print("To install Ghostscript on macOS using Homebrew, run:")
        print(f"  {Style.BOLD}{Style.GREEN}brew install ghostscript{Style.RESET}\n")
        print("If you do not have Homebrew installed, visit https://brew.sh")
    elif sys.platform == "win32":
        print("To install Ghostscript on Windows using winget, run:")
        print(f"  {Style.BOLD}{Style.GREEN}winget install ArtifexSoftware.GhostScript{Style.RESET}\n")
        print("Alternatively, download the official installer directly from:")
        print("  https://ghostscript.com/releases.html")
    else:
        print("To install Ghostscript on Linux, run:")
        print(f"  {Style.BOLD}{Style.GREEN}sudo apt install ghostscript{Style.RESET}  (Debian/Ubuntu)")
        print(f"  {Style.BOLD}{Style.GREEN}sudo dnf install ghostscript{Style.RESET}  (Fedora/RHEL)")
    sys.exit(1)


def clean_path_input(raw_input: str) -> Path:
    """
    Clean raw input string from terminal, handling quotes and drag-and-drop escapes.
    macOS Terminal often wraps dropped paths in single/double quotes or escapes spaces with '\\'.
    Windows Command Prompt/PowerShell wraps dropped paths in double quotes and uses '\\' as path separators.
    """
    cleaned = raw_input.strip()

    # Strip surrounding single or double quotes
    if (cleaned.startswith('"') and cleaned.endswith('"')) or (
        cleaned.startswith("'") and cleaned.endswith("'")
    ):
        cleaned = cleaned[1:-1].strip()

    # Expand user home directory '~'
    expanded = os.path.expanduser(cleaned)
    target_path = Path(expanded)

    # On macOS/Linux, handle drag-and-drop backslash-escaped spaces (e.g. /path/My\\ File.pdf)
    if sys.platform != "win32" and not target_path.exists() and "\\" in cleaned:
        unescaped = re.sub(r"\\(.)", r"\1", cleaned)
        unescaped_expanded = Path(os.path.expanduser(unescaped))
        if unescaped_expanded.exists():
            return unescaped_expanded.resolve()

    return target_path.resolve()


def prompt_for_pdf_file() -> Path:
    """
    Prompt the user to enter or drag-and-drop a PDF file path.
    Validates existence and .pdf extension.
    """
    while True:
        try:
            user_input = input(
                f"{Style.BOLD}Drag and drop your PDF here (or enter path): {Style.RESET}"
            )
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Style.YELLOW}Operation cancelled by user.{Style.RESET}")
            sys.exit(0)

        if not user_input.strip():
            print(f"{Style.RED}Please provide a file path.{Style.RESET}\n")
            continue

        pdf_path = clean_path_input(user_input)

        if not pdf_path.exists():
            print(f"{Style.RED}File not found at: {pdf_path}{Style.RESET}")
            print(f"{Style.DIM}Tip: Check the path or drag the file directly into this window.{Style.RESET}\n")
            continue

        if not pdf_path.is_file():
            print(f"{Style.RED}The specified path is a directory, not a file.{Style.RESET}\n")
            continue

        if pdf_path.suffix.lower() != ".pdf":
            print(f"{Style.RED}Invalid file extension '{pdf_path.suffix}'. Please select a .pdf file.{Style.RESET}\n")
            continue

        return pdf_path


def prompt_for_dpi() -> int:
    """
    Present a simple numbered menu to choose compression strength or custom DPI.
    """
    print(f"\n{Style.BOLD}Select compression strength:{Style.RESET}")
    for key, (label, _) in PRESETS.items():
        print(f"  {Style.CYAN}{key}){Style.RESET} {label}")
    print(f"  {Style.CYAN}5){Style.RESET} Custom DPI (enter your own value)\n")

    while True:
        try:
            choice = input(f"{Style.BOLD}Enter choice [1-5]: {Style.RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Style.YELLOW}Operation cancelled by user.{Style.RESET}")
            sys.exit(0)

        if choice in PRESETS:
            return PRESETS[choice][1]
        elif choice == "5":
            while True:
                try:
                    custom_input = input(f"{Style.BOLD}Enter custom DPI (e.g. 120): {Style.RESET}").strip()
                    dpi_val = int(custom_input)
                    if dpi_val < 20 or dpi_val > 1200:
                        print(f"{Style.YELLOW}DPI should reasonably be between 20 and 1200.{Style.RESET}")
                        continue
                    return dpi_val
                except ValueError:
                    print(f"{Style.RED}Please enter a valid integer for DPI.{Style.RESET}")
                except (KeyboardInterrupt, EOFError):
                    print(f"\n{Style.YELLOW}Operation cancelled by user.{Style.RESET}")
                    sys.exit(0)
        else:
            print(f"{Style.RED}Invalid choice. Please enter a number from 1 to 5.{Style.RESET}")


def get_default_output_path(input_path: Path, dpi: int) -> Path:
    """
    Generate output path with suffix like _compressed_<DPI>dpi.pdf in the same directory.
    """
    stem = input_path.stem
    parent = input_path.parent
    output_filename = f"{stem}_compressed_{dpi}dpi.pdf"
    return parent / output_filename


def compress_pdf(input_path: Path, output_path: Path, dpi: int, gs_executable: str = "gs") -> bool:
    """
    Execute Ghostscript command to compress the PDF.
    """
    cmd = [
        gs_executable,
        "-sDEVICE=pdfwrite",
        "-dCompatibilityLevel=1.4",
        "-dNOPAUSE",
        "-dQUIET",
        "-dBATCH",
        "-dDownsampleColorImages=true",
        f"-dColorImageResolution={dpi}",
        "-dDownsampleGrayImages=true",
        f"-dGrayImageResolution={dpi}",
        f"-sOutputFile={str(output_path)}",
        str(input_path),
    ]

    print(f"\n{Style.CYAN}Compressing '{input_path.name}' at {dpi} DPI...{Style.RESET}")
    result = subprocess.run(cmd, capture_output=True, text=True)

    if result.returncode != 0:
        print(f"{Style.RED}{Style.BOLD}Ghostscript failed with return code {result.returncode}.{Style.RESET}")
        if result.stderr:
            print(f"{Style.DIM}{result.stderr.strip()}{Style.RESET}")
        return False

    return True


def display_summary(input_path: Path, output_path: Path, dpi: int) -> None:
    """
    Display a detailed summary of compression results:
    - Original file size (in MB, rounded to 2 decimals)
    - New file size (in MB, rounded to 2 decimals)
    - Absolute space saved (MB)
    - Percentage reduced
    - Path to the saved file
    """
    orig_bytes = input_path.stat().st_size
    new_bytes = output_path.stat().st_size

    orig_mb = orig_bytes / (1024 * 1024)
    new_mb = new_bytes / (1024 * 1024)
    saved_mb = orig_mb - new_mb

    print(f"\n{Style.GREEN}{Style.BOLD}✓ Compression Complete!{Style.RESET}")
    print(f"{Style.BOLD}{'=' * 45}{Style.RESET}")
    print(f"  Target Resolution  : {Style.BOLD}{dpi} DPI{Style.RESET}")
    print(f"  Original Size      : {orig_mb:.2f} MB ({orig_bytes:,} bytes)")
    print(f"  New Size           : {new_mb:.2f} MB ({new_bytes:,} bytes)")

    if orig_bytes > 0:
        reduction_pct = ((orig_bytes - new_bytes) / orig_bytes) * 100
        if reduction_pct >= 0:
            print(f"  Space Saved        : {Style.GREEN}{Style.BOLD}{saved_mb:.2f} MB ({reduction_pct:.2f}% reduction){Style.RESET}")
        else:
            print(f"  Space Change       : {Style.YELLOW}{abs(saved_mb):.2f} MB larger ({abs(reduction_pct):.2f}% increase){Style.RESET}")
            print(f"  {Style.DIM}Note: The source PDF was already heavily compressed or vector-based.{Style.RESET}")
    else:
        print(f"  Space Saved        : 0.00 MB (0.00%)")

    print(f"  Saved To           : {Style.BOLD}{output_path}{Style.RESET}")
    print(f"{Style.BOLD}{'=' * 45}{Style.RESET}\n")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Compress PDF presentations and documents using Ghostscript (cross-platform for macOS and Windows).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  Interactive mode:
    python compress_pdf.py (or python3 compress_pdf.py)

  Direct CLI execution:
    python compress_pdf.py presentation.pdf --dpi 96
    python compress_pdf.py presentation.pdf --dpi 150 --output compressed_pres.pdf
        """,
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Path to the PDF file to compress (optional, prompts if omitted)",
    )
    parser.add_argument(
        "-d",
        "--dpi",
        type=int,
        help="Target DPI for image downsampling (e.g. 72, 96, 150, 300)",
    )
    parser.add_argument(
        "-o",
        "--output",
        help="Custom output file path (optional, default: <name>_compressed_<dpi>dpi.pdf)",
    )
    return parser.parse_args()


def main() -> None:
    # 0. On Windows, enable ANSI color sequence processing in cmd.exe
    if sys.platform == "win32":
        os.system("")

    # 1. Pre-flight check: ensure Ghostscript exists
    gs_bin = check_ghostscript()

    args = parse_args()

    # 2. Determine input PDF file (CLI argument or interactive prompt)
    if args.input:
        input_path = clean_path_input(args.input)
        if not input_path.exists() or not input_path.is_file():
            print(f"{Style.RED}Error: Input file not found at '{input_path}'.{Style.RESET}")
            sys.exit(1)
        if input_path.suffix.lower() != ".pdf":
            print(f"{Style.RED}Error: Input file must have a .pdf extension.{Style.RESET}")
            sys.exit(1)
    else:
        print_banner()
        input_path = prompt_for_pdf_file()

    # 3. Determine DPI (CLI argument or interactive menu)
    if args.dpi:
        dpi = args.dpi
        if dpi < 20 or dpi > 1200:
            print(f"{Style.YELLOW}Warning: Specified DPI {dpi} is unusual. Proceeding anyway.{Style.RESET}")
    else:
        if not args.input:
            # Banner was already printed
            pass
        else:
            print_banner()
        dpi = prompt_for_dpi()

    # 4. Determine output file path
    if args.output:
        output_path = clean_path_input(args.output)
    else:
        output_path = get_default_output_path(input_path, dpi)

    # 5. Execute compression
    success = compress_pdf(input_path, output_path, dpi, gs_executable=gs_bin)
    if not success:
        sys.exit(1)

    # 6. Display detailed summary
    display_summary(input_path, output_path, dpi)


if __name__ == "__main__":
    main()
