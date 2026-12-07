#!/usr/bin/env python3
"""
PDF Chomper — A quiet little bookworm that eats oversized PDF megabytes.
Cross-platform (macOS, Windows, Linux) PDF compressor powered by Ghostscript.
Zero external Python dependencies.
"""

import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import threading

__version__ = "1.0.0"

# Preset DPI values for compression: key -> (name, description, dpi)
PRESETS = {
    "1": ("Deep Chomp", "smallest file, email & chat", 72),
    "2": ("Slide Deck", "crisp on screens & projectors", 96),
    "3": ("Everyday", "balanced for reading & sharing", 150),
    "4": ("Light Nibble", "subtle trim, print-safe", 300),
}

DEFAULT_PRESET_KEY = "2"

# Compact pure-ASCII curved bookworm poses (safe across macOS, Linux, Windows cmd.exe)
MASCOT_POSES = {
    "idle": (
        "       .-----.",
        "  __  /  o o  \\",
        " (  \\/   VVV   )",
        "  '---\\-------'",
    ),
    "done": (
        "       .-----.",
        "  __  /  - -  \\",
        " (  \\/   ---   )",
        "  '---\\-------'",
    ),
    "big_meal": (
        "       .-----.",
        "  __  /  ^ ^  \\",
        " (  \\/   ___   )",
        "  '---\\-------'",
    ),
    "tight": (
        "       .-----.",
        "  __  /  o o  \\",
        " (  \\/   ...   )",
        "  '---\\-------'",
    ),
    "error": (
        "       .-----.",
        "  __  /  o o  \\",
        " (  \\/   ___   )",
        "  '---\\-------'",
    ),
}

SPINNER_FRAMES = (
    "~(o o VVV)",
    "~(o o ===)",
    "~(o o vvv)",
    "~(o o ---)",
)


class Style:
    RESET = "\033[0m"
    BOLD = "\033[1m"
    GREEN = "\033[32m"
    CYAN = "\033[36m"
    YELLOW = "\033[33m"
    RED = "\033[31m"
    DIM = "\033[2m"

    @classmethod
    def disable(cls) -> None:
        cls.RESET = ""
        cls.BOLD = ""
        cls.GREEN = ""
        cls.CYAN = ""
        cls.YELLOW = ""
        cls.RED = ""
        cls.DIM = ""


def supports_unicode() -> bool:
    """Return True if stdout encoding appears to support UTF-8."""
    encoding = (sys.stdout.encoding or "").lower()
    return encoding.startswith("utf")


def configure_terminal(plain: bool) -> None:
    """Configure ANSI colors based on --plain, NO_COLOR, and TTY status."""
    use_color = not plain and not os.environ.get("NO_COLOR") and sys.stdout.isatty()
    if not use_color:
        Style.disable()
        return

    if sys.platform == "win32":
        os.system("")


def print_mascot(pose: str, lines: list[str], plain: bool = False) -> None:
    """Print the ASCII bookworm next to short message lines (or plain lines in --plain mode)."""
    if plain:
        print()
        for line in lines:
            print(line)
        print()
        return

    art = MASCOT_POSES.get(pose, MASCOT_POSES["idle"])
    start_row = 0 if len(lines) >= len(art) else 1
    print()
    for idx, art_line in enumerate(art):
        msg_idx = idx - start_row
        text = f"  {lines[msg_idx]}" if 0 <= msg_idx < len(lines) else ""
        print(f"  {Style.DIM}{art_line:<17}{Style.RESET}{text}")
    print()


def print_banner(plain: bool = False) -> None:
    """Print PDF Chomper's understated greeting."""
    sep = "•" if (not plain and supports_unicode()) else "-"
    lines = [
        f"{Style.BOLD}{Style.CYAN}PDF Chomper{Style.RESET}",
        "Quietly eats bloated PDF megabytes.",
        f"{Style.DIM}100% offline {sep} Ghostscript-powered{Style.RESET}",
    ]
    print_mascot("idle", lines, plain=plain)


def check_ghostscript(plain: bool = False) -> str:
    """
    Verify that Ghostscript is installed and available.
    Supports macOS, Linux, and Windows (gswin64c, gswin32c, gs).
    Exits with platform-specific installation instructions if not found.
    """
    candidates = ["gswin64c", "gswin32c", "gs"] if sys.platform == "win32" else ["gs"]

    for name in candidates:
        found = shutil.which(name)
        if found:
            return found

    if sys.platform == "win32":
        for program_files in [
            os.environ.get("ProgramFiles", r"C:\Program Files"),
            os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        ]:
            gs_dir = Path(program_files) / "gs"
            if gs_dir.is_dir():
                for exe_name in ["gswin64c.exe", "gswin32c.exe"]:
                    matches = sorted(gs_dir.glob(f"*/bin/{exe_name}"))
                    if matches:
                        return str(matches[-1])

    print_mascot(
        "error",
        [
            f"{Style.RED}{Style.BOLD}Missing Ghostscript.{Style.RESET}",
            "Can't chomp without it.",
        ],
        plain=plain,
    )

    if sys.platform == "darwin":
        print("Install on macOS via Homebrew:")
        print(f"  {Style.BOLD}{Style.GREEN}brew install ghostscript{Style.RESET}\n")
        print(f"{Style.DIM}No Homebrew yet? Visit https://brew.sh{Style.RESET}")
    elif sys.platform == "win32":
        print("Install on Windows via winget:")
        print(f"  {Style.BOLD}{Style.GREEN}winget install ArtifexSoftware.GhostScript{Style.RESET}\n")
        print("Or download the installer from:")
        print("  https://ghostscript.com/releases.html")
    else:
        print("Install on Linux:")
        print(f"  {Style.BOLD}{Style.GREEN}sudo apt install ghostscript{Style.RESET}  (Debian/Ubuntu)")
        print(f"  {Style.BOLD}{Style.GREEN}sudo dnf install ghostscript{Style.RESET}  (Fedora/RHEL)")
    sys.exit(1)


def clean_path_input(raw_input: str) -> Path:
    """
    Clean raw input string from terminal, handling quotes and drag-and-drop escapes.
    """
    cleaned = raw_input.strip()

    if (cleaned.startswith('"') and cleaned.endswith('"')) or (
        cleaned.startswith("'") and cleaned.endswith("'")
    ):
        cleaned = cleaned[1:-1].strip()

    expanded = os.path.expanduser(cleaned)
    target_path = Path(expanded)

    if sys.platform != "win32" and not target_path.exists() and "\\" in cleaned:
        unescaped = re.sub(r"\\(.)", r"\1", cleaned)
        unescaped_expanded = Path(os.path.expanduser(unescaped))
        if unescaped_expanded.exists():
            return unescaped_expanded.resolve()

    return target_path.resolve()


def prompt_for_pdf_file() -> Path | None:
    """
    Prompt the user to enter or drag-and-drop a PDF file path.
    Validates existence and .pdf extension.
    """
    while True:
        try:
            user_input = input(
                f"{Style.BOLD}Drop a PDF here (or 'q' to quit): {Style.RESET}"
            ).strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Style.YELLOW}Cancelled.{Style.RESET}")
            return None

        if user_input.lower() in ("q", "quit", "exit"):
            return None

        if not user_input:
            print(f"{Style.RED}Need a file path (or 'q' to quit).{Style.RESET}\n")
            continue

        pdf_path = clean_path_input(user_input)

        if not pdf_path.exists():
            print(f"{Style.RED}Not found: {pdf_path}{Style.RESET}")
            print(f"{Style.DIM}Check the path or drag the file straight into this window.{Style.RESET}\n")
            continue

        if not pdf_path.is_file():
            print(f"{Style.RED}That's a folder, not a file.{Style.RESET}\n")
            continue

        if pdf_path.suffix.lower() != ".pdf":
            print(f"{Style.RED}Expected a .pdf file, got '{pdf_path.suffix}'.{Style.RESET}\n")
            continue

        return pdf_path


def prompt_for_dpi(pdf_path: Path | None = None, plain: bool = False) -> int:
    """Present human-first compression presets with [Enter] defaulting to 96 DPI."""
    dash = "—" if (not plain and supports_unicode()) else "--"

    if pdf_path is not None and pdf_path.exists():
        size_mb = pdf_path.stat().st_size / (1024 * 1024)
        print(f"\n{Style.BOLD}{pdf_path.name}{Style.RESET} {Style.DIM}({size_mb:.2f} MB){Style.RESET}")

    print(f"\n{Style.BOLD}How hungry?{Style.RESET}")
    for key, (name, desc, dpi) in PRESETS.items():
        default_tag = f"  {Style.DIM}[default]{Style.RESET}" if key == DEFAULT_PRESET_KEY else ""
        print(f"  {Style.CYAN}{key}){Style.RESET} {name:<13} {dash} {desc:<31} ({dpi} DPI){default_tag}")
    print(f"  {Style.CYAN}5){Style.RESET} {'Custom DPI':<13} {dash} enter your own number\n")

    while True:
        try:
            choice = input(f"{Style.BOLD}Pick [1-5] (Enter for {DEFAULT_PRESET_KEY}): {Style.RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Style.YELLOW}Cancelled.{Style.RESET}")
            sys.exit(0)

        if not choice:
            return PRESETS[DEFAULT_PRESET_KEY][2]

        if choice in PRESETS:
            return PRESETS[choice][2]

        if choice == "5":
            while True:
                try:
                    custom_input = input(f"{Style.BOLD}Custom DPI (e.g. 120): {Style.RESET}").strip()
                    dpi_val = int(custom_input)
                    if dpi_val < 20 or dpi_val > 1200:
                        print(f"{Style.YELLOW}Keep DPI between 20 and 1200.{Style.RESET}")
                        continue
                    return dpi_val
                except ValueError:
                    print(f"{Style.RED}Enter a whole number for DPI.{Style.RESET}")
                except (KeyboardInterrupt, EOFError):
                    print(f"\n{Style.YELLOW}Cancelled.{Style.RESET}")
                    sys.exit(0)
        else:
            print(f"{Style.RED}Enter 1-5, or press [Enter] for {DEFAULT_PRESET_KEY}.{Style.RESET}")


def prompt_next_action(previous_path: Path) -> Path | None:
    """Prompt the user for the next action after a compression run."""
    print(f"\n{Style.BOLD}Next?{Style.RESET}")
    print(f"  {Style.CYAN}1){Style.RESET} Feed another PDF")
    print(f"  {Style.CYAN}2){Style.RESET} Try '{previous_path.name}' at a different DPI")
    print(f"  {Style.CYAN}3){Style.RESET} Quit (or press [Enter])\n")

    while True:
        try:
            choice = input(f"{Style.BOLD}Pick [1-3] (or drop a PDF): {Style.RESET}").strip()
        except (KeyboardInterrupt, EOFError):
            print(f"\n{Style.YELLOW}Cancelled.{Style.RESET}")
            return None

        if not choice or choice.lower() in ("3", "q", "quit", "exit"):
            return None

        if choice == "1":
            print()
            return prompt_for_pdf_file()

        if choice.lower() in ("2", "r", "retry"):
            if not previous_path.exists():
                print(f"{Style.RED}File '{previous_path.name}' no longer exists.{Style.RESET}")
                return prompt_for_pdf_file()
            return previous_path

        candidate_path = clean_path_input(choice)
        if candidate_path.exists() and candidate_path.is_file() and candidate_path.suffix.lower() == ".pdf":
            return candidate_path

        print(f"{Style.RED}Enter 1, 2, 3, or drop a .pdf file.{Style.RESET}")


def get_default_output_path(input_path: Path, dpi: int) -> Path:
    """Generate output path with _compressed_<DPI>dpi.pdf in the same directory."""
    output_filename = f"{input_path.stem}_compressed_{dpi}dpi.pdf"
    return input_path.parent / output_filename


def compress_pdf(
    input_path: Path,
    output_path: Path,
    dpi: int,
    gs_executable: str = "gs",
    plain: bool = False,
) -> bool:
    """Execute Ghostscript to compress the PDF, with a subtle chomping spinner on TTYs."""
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

    status_text = f"Chomping '{input_path.name}' at {dpi} DPI..."
    animate = not plain and sys.stdout.isatty()

    if not animate:
        print(f"\n{Style.CYAN}{status_text}{Style.RESET}")
        result = subprocess.run(cmd, capture_output=True, text=True)
    else:
        stop_event = threading.Event()
        max_line_len = len(max(SPINNER_FRAMES, key=len)) + 1 + len(status_text) + 4

        def spin() -> None:
            idx = 0
            while not stop_event.is_set():
                frame = SPINNER_FRAMES[idx % len(SPINNER_FRAMES)]
                sys.stdout.write(f"\r  {Style.CYAN}{frame}{Style.RESET} {status_text}")
                sys.stdout.flush()
                idx += 1
                stop_event.wait(0.18)

        print()
        spinner = threading.Thread(target=spin, daemon=True)
        spinner.start()
        try:
            result = subprocess.run(cmd, capture_output=True, text=True)
        finally:
            stop_event.set()
            spinner.join(timeout=0.5)
            sys.stdout.write("\r" + " " * max_line_len + "\r")
            sys.stdout.flush()

    if result.returncode != 0:
        print(f"{Style.RED}{Style.BOLD}Ghostscript failed (exit code {result.returncode}).{Style.RESET}")
        if result.stderr:
            print(f"{Style.DIM}{result.stderr.strip()}{Style.RESET}")
        return False

    return True


def display_summary(
    input_path: Path,
    output_path: Path,
    dpi: int,
    plain: bool = False,
) -> tuple[int, int]:
    """Display PDF Chomper's reaction, visual size bar, and file details. Returns (orig_bytes, new_bytes)."""
    orig_bytes = input_path.stat().st_size
    new_bytes = output_path.stat().st_size

    orig_mb = orig_bytes / (1024 * 1024)
    new_mb = new_bytes / (1024 * 1024)
    saved_mb = orig_mb - new_mb

    reduction_pct = ((orig_bytes - new_bytes) / orig_bytes) * 100 if orig_bytes > 0 else 0.0

    if orig_bytes > 0 and reduction_pct >= 70:
        pose = "big_meal"
        reaction = f"{Style.GREEN}{Style.BOLD}Good meal.{Style.RESET} {saved_mb:.2f} MB gone ({reduction_pct:.1f}% smaller)."
    elif orig_bytes > 0 and reduction_pct >= 30:
        pose = "done"
        reaction = f"{Style.GREEN}{Style.BOLD}Done.{Style.RESET} {saved_mb:.2f} MB gone ({reduction_pct:.1f}% smaller)."
    elif orig_bytes > 0 and reduction_pct > 0:
        pose = "done"
        reaction = f"{Style.GREEN}{Style.BOLD}Light trim.{Style.RESET} {saved_mb:.2f} MB gone ({reduction_pct:.1f}% smaller)."
    else:
        pose = "tight"
        reaction = f"{Style.YELLOW}{Style.BOLD}Nothing left to chew.{Style.RESET} Already compact."

    print_mascot(pose, [reaction], plain=plain)

    fill_char, empty_char = ("█", "░") if (not plain and supports_unicode()) else ("#", ".")
    bar_width = 20
    max_bytes = max(orig_bytes, new_bytes, 1)
    before_fill = max(1, round((orig_bytes / max_bytes) * bar_width)) if orig_bytes > 0 else 0
    after_fill = max(1, round((new_bytes / max_bytes) * bar_width)) if new_bytes > 0 else 0

    before_bar = fill_char * before_fill + empty_char * (bar_width - before_fill)
    after_bar = fill_char * after_fill + empty_char * (bar_width - after_fill)

    print(f"  Before  {Style.DIM}{before_bar}{Style.RESET}  {orig_mb:6.2f} MB  {Style.DIM}({orig_bytes:,} bytes){Style.RESET}")
    after_color = Style.GREEN if new_bytes < orig_bytes else Style.YELLOW
    print(f"  After   {after_color}{after_bar}{Style.RESET}  {new_mb:6.2f} MB  {Style.DIM}({new_bytes:,} bytes){Style.RESET}")
    print(f"  DPI     {dpi}")
    print(f"  Saved   {Style.BOLD}{output_path}{Style.RESET}")

    if new_bytes > orig_bytes:
        print(
            f"  {Style.DIM}Note: output grew by {abs(saved_mb):.2f} MB "
            f"(source is already compact or vector-based).{Style.RESET}"
        )
    print()

    return orig_bytes, new_bytes


def maybe_cleanup_larger_output(input_path: Path, output_path: Path) -> None:
    """In interactive mode, offer to remove an output file that did not shrink."""
    if not output_path.exists() or output_path.resolve() == input_path.resolve():
        return

    try:
        answer = input("Remove the larger copy and keep only your original? [Y/n]: ").strip().lower()
    except (KeyboardInterrupt, EOFError):
        print()
        return

    if answer in ("", "y", "yes"):
        output_path.unlink()
        print(f"{Style.DIM}Removed. Original kept intact.{Style.RESET}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="PDF Chomper — quietly compress PDF presentations and documents using Ghostscript.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  Interactive mode:
    python3 pdf_chomper.py

  Direct CLI execution:
    python3 pdf_chomper.py presentation.pdf --dpi 96
    python3 pdf_chomper.py presentation.pdf --dpi 150 --output compressed_pres.pdf
    python3 pdf_chomper.py presentation.pdf --dpi 96 --plain
        """,
    )
    parser.add_argument(
        "input",
        nargs="?",
        help="Path to the PDF file to compress (prompts interactively if omitted)",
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
        help="Custom output file path (default: <name>_compressed_<dpi>dpi.pdf)",
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="Disable mascot art, colors, and spinner animation",
    )
    parser.add_argument(
        "-v",
        "--version",
        action="version",
        version=f"PDF Chomper {__version__}",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    configure_terminal(plain=args.plain)

    gs_bin = check_ghostscript(plain=args.plain)

    # One-shot CLI execution mode when input file is passed
    if args.input:
        input_path = clean_path_input(args.input)
        if not input_path.exists() or not input_path.is_file():
            print(f"{Style.RED}Error: File not found at '{input_path}'.{Style.RESET}")
            sys.exit(1)
        if input_path.suffix.lower() != ".pdf":
            print(f"{Style.RED}Error: Input file must be a .pdf.{Style.RESET}")
            sys.exit(1)

        dpi = args.dpi if args.dpi else prompt_for_dpi(input_path, plain=args.plain)
        output_path = clean_path_input(args.output) if args.output else get_default_output_path(input_path, dpi)

        if not compress_pdf(input_path, output_path, dpi, gs_executable=gs_bin, plain=args.plain):
            sys.exit(1)
        display_summary(input_path, output_path, dpi, plain=args.plain)
        return

    # Interactive loop mode
    print_banner(plain=args.plain)
    current_pdf = prompt_for_pdf_file()

    files_chomped = 0
    total_bytes_saved = 0

    while current_pdf is not None:
        dpi = args.dpi if args.dpi else prompt_for_dpi(current_pdf, plain=args.plain)
        output_path = clean_path_input(args.output) if args.output else get_default_output_path(current_pdf, dpi)

        success = compress_pdf(current_pdf, output_path, dpi, gs_executable=gs_bin, plain=args.plain)
        if success:
            orig_bytes, new_bytes = display_summary(current_pdf, output_path, dpi, plain=args.plain)
            if new_bytes < orig_bytes:
                files_chomped += 1
                total_bytes_saved += orig_bytes - new_bytes
            else:
                maybe_cleanup_larger_output(current_pdf, output_path)
        else:
            print(f"{Style.YELLOW}Didn't work. Try another DPI or another PDF.{Style.RESET}\n")

        current_pdf = prompt_next_action(current_pdf)

    total_mb = total_bytes_saved / (1024 * 1024)
    if files_chomped == 0:
        print(f"\n{Style.DIM}Later.{Style.RESET}\n")
    elif files_chomped == 1:
        print(f"\n{Style.GREEN}1 PDF trimmed ({total_mb:.2f} MB freed). Later.{Style.RESET}\n")
    else:
        print(f"\n{Style.GREEN}{files_chomped} PDFs trimmed ({total_mb:.2f} MB freed). Later.{Style.RESET}\n")


if __name__ == "__main__":
    main()
