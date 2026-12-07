#!/usr/bin/env python3
"""
PDF Chomper — A quiet little bookworm that eats oversized PDF megabytes.
Cross-platform (macOS, Windows, Linux) pure-Python PDF compressor powered by pypdf and Pillow.
"""

import argparse
import inspect
import io
import math
import os
from pathlib import Path
import re
import sys
import threading
import zlib

__version__ = "1.0.0"

# Preset DPI values for compression: key -> (name, description, dpi)
PRESETS = {
    "1": ("Deep Chomp", "smallest file, email & chat", 72),
    "2": ("Slide Deck", "crisp on screens & projectors", 96),
    "3": ("Everyday", "balanced for reading & sharing", 150),
    "4": ("Light Nibble", "subtle trim, print-safe", 300),
}

DEFAULT_PRESET_KEY = "2"
DEFAULT_JPEG_QUALITY = 75
MIN_IMAGE_DIMENSION = 16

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
        f"{Style.DIM}100% offline {sep} Pure Python{Style.RESET}",
    ]
    print_mascot("idle", lines, plain=plain)


def check_dependencies(plain: bool = False) -> None:
    """Verify pypdf and Pillow are installed; exit with concise instructions if missing."""
    missing = []
    try:
        import pypdf  # noqa: F401
    except ImportError:
        missing.append("pypdf")

    try:
        from PIL import Image  # noqa: F401
    except ImportError:
        missing.append("Pillow")

    if not missing:
        return

    print_mascot(
        "error",
        [
            f"{Style.RED}{Style.BOLD}Missing Python packages.{Style.RESET}",
            f"Can't chomp without {' and '.join(missing)}.",
        ],
        plain=plain,
    )
    print("Set up a local environment and install dependencies:")
    if sys.platform == "win32":
        print(f"  {Style.BOLD}{Style.GREEN}py -3 -m venv .venv && .venv\\Scripts\\pip install -r requirements.txt{Style.RESET}\n")
    else:
        print(f"  {Style.BOLD}{Style.GREEN}python3 -m venv .venv && .venv/bin/pip install -r requirements.txt{Style.RESET}\n")
    print(f"{Style.DIM}Or install directly: pip install -r requirements.txt{Style.RESET}")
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


def _multiply_ctm(
    m1: tuple[float, float, float, float, float, float],
    m2: tuple[float, float, float, float, float, float],
) -> tuple[float, float, float, float, float, float]:
    """Multiply two 6-element PDF affine matrices (m1 * m2)."""
    a1, b1, c1, d1, e1, f1 = m1
    a2, b2, c2, d2, e2, f2 = m2
    return (
        a1 * a2 + b1 * c2,
        a1 * b2 + b1 * d2,
        c1 * a2 + d1 * c2,
        c1 * b2 + d1 * d2,
        e1 * a2 + f1 * c2 + e2,
        e1 * b2 + f1 * d2 + f2,
    )


def _ref_key(obj: object) -> tuple[int, int] | None:
    """Return stable (idnum, generation) key for an indirect PDF object, or None."""
    ref = getattr(obj, "indirect_reference", None)
    if ref is not None:
        return (ref.idnum, ref.generation)
    return None


def _resolve_object(obj: object) -> object:
    """Dereference IndirectObject if needed."""
    return obj.get_object() if hasattr(obj, "get_object") else obj


def _collect_stream_image_sizes(
    stream_source: object,
    resources: object,
    pdf_doc: object,
    initial_ctm: tuple[float, float, float, float, float, float],
    user_unit: float,
    dpi: int,
    targets: dict[tuple[int, int], tuple[int, int]],
    visited_forms: set[tuple[int, int]],
) -> None:
    """Walk a PDF content stream (recursing into Form XObjects) to record max pixel targets per image."""
    from pypdf.generic import ContentStream

    if stream_source is None:
        return

    try:
        content = ContentStream(stream_source, pdf_doc)
    except Exception:
        return

    res_dict = _resolve_object(resources) if resources is not None else {}
    xobjects = _resolve_object(res_dict.get("/XObject")) if hasattr(res_dict, "get") else None
    if not hasattr(xobjects, "get"):
        return

    ctm = initial_ctm
    stack: list[tuple[float, float, float, float, float, float]] = []

    for operands, operator in content.operations:
        if operator == b"q":
            stack.append(ctm)
        elif operator == b"Q":
            if stack:
                ctm = stack.pop()
        elif operator == b"cm" and len(operands) == 6:
            try:
                m = tuple(float(v) for v in operands)
                ctm = _multiply_ctm(m, ctm)  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue
        elif operator == b"Do" and operands:
            name = operands[0]
            raw_xobj = xobjects.get(name)
            if raw_xobj is None:
                continue

            xobj_key = _ref_key(raw_xobj)
            xobj = _resolve_object(raw_xobj)
            if not hasattr(xobj, "get"):
                continue

            subtype = xobj.get("/Subtype")
            if subtype == "/Image":
                if xobj_key is None:
                    continue
                rendered_w_pt = math.hypot(ctm[0], ctm[1]) * user_unit
                rendered_h_pt = math.hypot(ctm[2], ctm[3]) * user_unit
                req_w = max(1, round((rendered_w_pt / 72.0) * dpi))
                req_h = max(1, round((rendered_h_pt / 72.0) * dpi))
                prev = targets.get(xobj_key)
                if prev is None:
                    targets[xobj_key] = (req_w, req_h)
                else:
                    targets[xobj_key] = (max(prev[0], req_w), max(prev[1], req_h))
            elif subtype == "/Form":
                if xobj_key is not None and xobj_key in visited_forms:
                    continue
                form_ctm = ctm
                form_matrix = _resolve_object(xobj.get("/Matrix"))
                if form_matrix is not None and len(form_matrix) == 6:
                    try:
                        fm = tuple(float(v) for v in form_matrix)
                        form_ctm = _multiply_ctm(fm, ctm)  # type: ignore[arg-type]
                    except (TypeError, ValueError):
                        pass
                form_resources = xobj.get("/Resources") or res_dict
                next_visited = visited_forms | ({xobj_key} if xobj_key is not None else set())
                _collect_stream_image_sizes(
                    xobj,
                    form_resources,
                    pdf_doc,
                    form_ctm,
                    user_unit,
                    dpi,
                    targets,
                    next_visited,
                )


def _collect_image_render_sizes(writer: object, dpi: int) -> dict[tuple[int, int], tuple[int, int]]:
    """Collect maximum target pixel dimensions at `dpi` for every image XObject across all pages."""
    targets: dict[tuple[int, int], tuple[int, int]] = {}
    identity = (1.0, 0.0, 0.0, 1.0, 0.0, 0.0)

    for page in writer.pages:  # type: ignore[attr-defined]
        user_unit = float(page.get("/UserUnit", 1.0))
        _collect_stream_image_sizes(
            page.get_contents(),
            page.get("/Resources"),
            writer,
            identity,
            user_unit,
            dpi,
            targets,
            set(),
        )

    return targets


def _page_fallback_target(page: object, dpi: int) -> tuple[int, int]:
    """Compute fallback max pixel dimensions from a page's visible box at `dpi`."""
    box = getattr(page, "cropbox", None) or getattr(page, "mediabox", None)
    if box is None:
        return (max(1, round(11 * dpi)), max(1, round(11 * dpi)))
    user_unit = float(page.get("/UserUnit", 1.0))  # type: ignore[attr-defined]
    w_pt = abs(float(box.width)) * user_unit
    h_pt = abs(float(box.height)) * user_unit
    return (max(1, round((w_pt / 72.0) * dpi)), max(1, round((h_pt / 72.0) * dpi)))


def _encoded_xobj_size(xobj: object) -> int:
    """Estimate current compressed byte size of an image XObject (including any /SMask)."""
    def _single_size(obj: object) -> int:
        raw = getattr(obj, "_data", None)
        if not isinstance(raw, (bytes, bytearray)):
            return 0
        if hasattr(obj, "get") and "/Filter" in obj:
            return len(raw)
        return len(zlib.compress(raw))

    total = _single_size(xobj)
    if hasattr(xobj, "get"):
        smask = xobj.get("/SMask")
        if smask is not None:
            total += _single_size(_resolve_object(smask))
    return total


def _prepare_pil_image(img: object) -> tuple[object, dict[str, object]] | None:
    """
    Normalize PIL image mode so pypdf/Pillow writes clean, compatible PDF XObjects.
    Returns (prepared_image, save_kwargs), or None if the image should be left untouched.
    """
    if img.mode == "1":  # type: ignore[attr-defined]
        return None

    if img.mode == "P":  # type: ignore[attr-defined]
        has_transparency = "transparency" in getattr(img, "info", {})
        img = img.convert("RGBA" if has_transparency else "RGB")  # type: ignore[attr-defined]

    if img.mode == "RGBA":  # type: ignore[attr-defined]
        min_alpha, _ = img.getchannel("A").getextrema()  # type: ignore[attr-defined]
        if min_alpha == 255:
            img = img.convert("RGB")  # type: ignore[attr-defined]
        else:
            return img, {}

    if img.mode == "LA":  # type: ignore[attr-defined]
        min_alpha, _ = img.getchannel("A").getextrema()  # type: ignore[attr-defined]
        if min_alpha == 255:
            img = img.convert("L")  # type: ignore[attr-defined]
        else:
            return img, {}

    if img.mode not in ("RGB", "L", "CMYK"):  # type: ignore[attr-defined]
        img = img.convert("RGB")  # type: ignore[attr-defined]

    return img, {"quality": DEFAULT_JPEG_QUALITY}


def _downsample_and_replace_image(
    img_file: object,
    target_w: int,
    target_h: int,
) -> None:
    """Downsample an ImageFile if oversized or shrinkable without bloating its encoded stream."""
    from PIL import Image
    from pypdf import PdfReader

    ref = getattr(img_file, "indirect_reference", None)
    if ref is None:
        return

    xobj = ref.get_object()
    if hasattr(xobj, "get") and xobj.get("/ImageMask"):
        return

    pil_img = getattr(img_file, "image", None)
    if pil_img is None:
        return

    orig_w, orig_h = pil_img.size
    if orig_w <= MIN_IMAGE_DIMENSION or orig_h <= MIN_IMAGE_DIMENSION:
        return

    prepared = _prepare_pil_image(pil_img)
    if prepared is None:
        return
    work_img, save_kwargs = prepared

    scale = min(1.0, target_w / orig_w, target_h / orig_h)
    needs_resize = scale < 1.0
    if needs_resize:
        new_w = max(1, round(orig_w * scale))
        new_h = max(1, round(orig_h * scale))
        if new_w < orig_w or new_h < orig_h:
            work_img = work_img.resize((new_w, new_h), Image.Resampling.LANCZOS)  # type: ignore[attr-defined]
        else:
            needs_resize = False

    # Measure candidate encoded PDF stream size before mutating the writer
    buf = io.BytesIO()
    work_img.save(buf, "PDF", **save_kwargs)  # type: ignore[attr-defined]
    buf.seek(0)
    candidate_reader = PdfReader(buf)
    candidate_xobj = candidate_reader.pages[0].images[0].indirect_reference.get_object()  # type: ignore[union-attr]
    new_size = _encoded_xobj_size(candidate_xobj)
    orig_size = _encoded_xobj_size(xobj)

    if orig_size > 0 and new_size >= orig_size:
        return

    img_file.replace(work_img, **save_kwargs)  # type: ignore[attr-defined]


def _run_pure_python_compression(input_path: Path, output_path: Path, dpi: int) -> None:
    """Perform pure-Python PDF compression using pypdf and Pillow."""
    from pypdf import PdfReader, PdfWriter

    reader = PdfReader(str(input_path))
    if reader.is_encrypted:
        try:
            decrypt_result = reader.decrypt("")
        except Exception as exc:
            raise PermissionError("This PDF is password-protected. Can't chomp locked files.") from exc
        if decrypt_result == 0:
            raise PermissionError("This PDF is password-protected. Can't chomp locked files.")

    writer = PdfWriter(clone_from=reader)
    render_targets = _collect_image_render_sizes(writer, dpi)
    processed_refs: set[tuple[int, int]] = set()

    for page in writer.pages:
        fallback_w, fallback_h = _page_fallback_target(page, dpi)
        try:
            page_images = list(page.images)
        except Exception:
            page_images = []

        for img_file in page_images:
            ref_key = _ref_key(img_file)
            if ref_key is not None:
                if ref_key in processed_refs:
                    continue
                processed_refs.add(ref_key)
                target_w, target_h = render_targets.get(ref_key, (fallback_w, fallback_h))
            else:
                target_w, target_h = (fallback_w, fallback_h)

            try:
                _downsample_and_replace_image(img_file, target_w, target_h)
            except Exception:
                # Skip unsupported or malformed image objects rather than failing the whole deck
                continue

        try:
            page.compress_content_streams()
        except Exception:
            pass

    try:
        sig_params = inspect.signature(writer.compress_identical_objects).parameters
        if "remove_duplicates" in sig_params:
            writer.compress_identical_objects(remove_duplicates=True, remove_unreferenced=True)
        else:
            writer.compress_identical_objects(remove_identicals=True, remove_orphans=True)
    except Exception:
        pass

    output_path.parent.mkdir(parents=True, exist_ok=True)
    if output_path.resolve() == input_path.resolve():
        tmp_path = output_path.with_name(f".{output_path.name}.chomp.tmp")
        try:
            with open(tmp_path, "wb") as out_file:
                writer.write(out_file)
            os.replace(tmp_path, output_path)
        finally:
            if tmp_path.exists():
                tmp_path.unlink(missing_ok=True)
    else:
        with open(output_path, "wb") as out_file:
            writer.write(out_file)


def compress_pdf(
    input_path: Path,
    output_path: Path,
    dpi: int,
    plain: bool = False,
) -> bool:
    """Compress the PDF in pure Python, with a subtle chomping spinner on TTYs."""
    status_text = f"Chomping '{input_path.name}' at {dpi} DPI..."
    animate = not plain and sys.stdout.isatty()
    error_message: str | None = None

    if not animate:
        print(f"\n{Style.CYAN}{status_text}{Style.RESET}")
        try:
            _run_pure_python_compression(input_path, output_path, dpi)
        except PermissionError as exc:
            error_message = str(exc)
        except Exception as exc:
            error_message = f"Could not process PDF: {exc}"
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
            _run_pure_python_compression(input_path, output_path, dpi)
        except PermissionError as exc:
            error_message = str(exc)
        except Exception as exc:
            error_message = f"Could not process PDF: {exc}"
        finally:
            stop_event.set()
            spinner.join(timeout=0.5)
            sys.stdout.write("\r" + " " * max_line_len + "\r")
            sys.stdout.flush()

    if error_message is not None:
        print(f"{Style.RED}{Style.BOLD}{error_message}{Style.RESET}")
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
        description="PDF Chomper — quietly compress PDF presentations and documents in pure Python.",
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

    check_dependencies(plain=args.plain)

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

        if not compress_pdf(input_path, output_path, dpi, plain=args.plain):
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

        success = compress_pdf(current_pdf, output_path, dpi, plain=args.plain)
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
