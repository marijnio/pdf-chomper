#!/usr/bin/env python3
"""
Build, smoke-test, and package standalone PDF Chomper release executables.

Used by GitHub Actions (.github/workflows/release.yml) and runnable locally.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 fallback
    tomllib = None  # type: ignore[assignment]

ROOT_DIR = Path(__file__).resolve().parent.parent
APP_SCRIPT = ROOT_DIR / "pdf_chomper.py"
PYPROJECT_FILE = ROOT_DIR / "pyproject.toml"
MASCOT_PNG = ROOT_DIR / "assets" / "pdf-chomper-mascot.png"
BUILD_DIR = ROOT_DIR / "build"
DIST_DIR = ROOT_DIR / "dist"


def read_app_version() -> str:
    """Read __version__ from pdf_chomper.py."""
    content = APP_SCRIPT.read_text(encoding="utf-8")
    match = re.search(r'^__version__\s*=\s*"([^"]+)"', content, re.MULTILINE)
    if not match:
        raise RuntimeError(f"Could not find __version__ in {APP_SCRIPT}")
    return match.group(1)


def read_pyproject_version() -> str:
    """Read [project].version from pyproject.toml."""
    content = PYPROJECT_FILE.read_text(encoding="utf-8")
    if tomllib is not None:
        data = tomllib.loads(content)
        version = data.get("project", {}).get("version")
        if isinstance(version, str) and version:
            return version
        raise RuntimeError(f"Could not find [project].version in {PYPROJECT_FILE}")

    in_project = False
    for line in content.splitlines():
        stripped = line.strip()
        if stripped.startswith("["):
            in_project = stripped == "[project]"
            continue
        if in_project:
            match = re.match(r'^version\s*=\s*"([^"]+)"', stripped)
            if match:
                return match.group(1)
    raise RuntimeError(f"Could not find [project].version in {PYPROJECT_FILE}")


def verify_versions(tag: str | None = None) -> str:
    """Verify pdf_chomper.py, pyproject.toml, and optional git tag match."""
    app_version = read_app_version()
    pyproject_version = read_pyproject_version()

    if app_version != pyproject_version:
        raise RuntimeError(
            f"Version mismatch: pdf_chomper.py has '{app_version}' "
            f"but pyproject.toml has '{pyproject_version}'."
        )

    if tag is not None:
        normalized = tag.removeprefix("v")
        if normalized != app_version and not normalized.startswith(f"{app_version}-"):
            raise RuntimeError(
                f"Git tag '{tag}' does not match project version '{app_version}'."
            )

    print(f"Version check passed: {app_version}" + (f" (tag {tag})" if tag else ""))
    return app_version


def make_windows_icon(src_png: Path, dst_ico: Path) -> Path:
    """Pad mascot PNG onto a square white RGB canvas and save multi-resolution .ico."""
    from PIL import Image

    with Image.open(src_png) as img:
        rgb = img.convert("RGB")
        side = max(rgb.width, rgb.height)
        canvas = Image.new("RGB", (side, side), (255, 255, 255))
        offset = ((side - rgb.width) // 2, (side - rgb.height) // 2)
        canvas.paste(rgb, offset)

        dst_ico.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(
            dst_ico,
            format="ICO",
            sizes=[(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
        )
    return dst_ico


def _create_sample_pdf(dst_pdf: Path) -> None:
    """Create a deterministic 1600x1200 image-backed PDF that shrinks cleanly at 72 DPI."""
    from PIL import Image, ImageDraw

    width, height = 1600, 1200
    grad_x = Image.linear_gradient("L").resize((width, height))
    grad_y = Image.linear_gradient("L").rotate(90, expand=True).resize((width, height))
    blue = Image.new("L", (width, height), 140)
    img = Image.merge("RGB", (grad_x, grad_y, blue))

    draw = ImageDraw.Draw(img)
    for idx in range(0, width, 80):
        draw.rectangle([idx, 120, idx + 40, height - 120], fill=(230, 95, 70))
    for idx in range(0, height, 80):
        draw.line([(0, idx), (width, idx)], fill=(45, 75, 95), width=6)

    img.save(dst_pdf, "PDF", resolution=300.0)


def smoke_test_executable(cmd_prefix: list[str], expected_version: str) -> None:
    """Verify --version, --help, and real end-to-end PDF compression."""
    from pypdf import PdfReader

    ver_res = subprocess.run(
        [*cmd_prefix, "--version"],
        capture_output=True,
        text=True,
        check=False,
    )
    if ver_res.returncode != 0:
        raise RuntimeError(
            f"--version failed (exit {ver_res.returncode}): {ver_res.stderr or ver_res.stdout}"
        )
    if f"PDF Chomper {expected_version}" not in ver_res.stdout:
        raise RuntimeError(
            f"Expected 'PDF Chomper {expected_version}' in --version output, got: {ver_res.stdout!r}"
        )

    help_res = subprocess.run(
        [*cmd_prefix, "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    if help_res.returncode != 0:
        raise RuntimeError(
            f"--help failed (exit {help_res.returncode}): {help_res.stderr or help_res.stdout}"
        )

    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        src_pdf = tmp / "sample.pdf"
        out_pdf = tmp / "sample_out.pdf"
        _create_sample_pdf(src_pdf)

        comp_res = subprocess.run(
            [*cmd_prefix, str(src_pdf), "--dpi", "72", "--plain", "--output", str(out_pdf)],
            capture_output=True,
            text=True,
            check=False,
        )
        if comp_res.returncode != 0:
            raise RuntimeError(
                f"Compression failed (exit {comp_res.returncode}):\n"
                f"STDOUT:\n{comp_res.stdout}\nSTDERR:\n{comp_res.stderr}"
            )

        if not out_pdf.exists():
            raise RuntimeError(f"Expected output PDF was not created: {out_pdf}")

        orig_size = src_pdf.stat().st_size
        new_size = out_pdf.stat().st_size
        if new_size <= 0:
            raise RuntimeError("Output PDF is empty")
        if new_size >= orig_size:
            raise RuntimeError(
                f"Expected output PDF to shrink, but got {new_size} >= {orig_size} bytes"
            )

        reader = PdfReader(out_pdf)
        if len(reader.pages) != 1:
            raise RuntimeError(f"Expected 1 page in output PDF, found {len(reader.pages)}")

        print(
            f"Smoke test passed: {orig_size:,} -> {new_size:,} bytes "
            f"({((orig_size - new_size) / orig_size) * 100:.1f}% smaller)"
        )


def build_pyinstaller_binary(binary_name: str) -> Path:
    """Build a standalone onefile console executable using PyInstaller."""
    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--onefile",
        "--console",
        "--clean",
        "--noconfirm",
        "--name",
        binary_name,
        "--collect-submodules",
        "pypdf",
    ]

    if sys.platform == "win32":
        ico_path = make_windows_icon(MASCOT_PNG, BUILD_DIR / "pdf-chomper.ico")
        cmd.extend(["--icon", str(ico_path)])

    cmd.append(str(APP_SCRIPT))

    print("Running:", " ".join(cmd))
    subprocess.run(cmd, cwd=ROOT_DIR, check=True)

    exe_name = f"{binary_name}.exe" if sys.platform == "win32" else binary_name
    binary_path = DIST_DIR / exe_name
    if not binary_path.is_file():
        raise RuntimeError(f"Built binary not found at {binary_path}")

    return binary_path


def package_binary(binary_path: Path, archive_path: Path, archive_format: str) -> Path:
    """Package the built executable into a top-level .zip or .tar.gz archive."""
    archive_path.parent.mkdir(parents=True, exist_ok=True)

    if archive_format == "zip":
        with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            if sys.platform != "win32":
                info = zipfile.ZipInfo(binary_path.name)
                info.create_system = 3  # Unix
                info.external_attr = 0o100755 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(info, binary_path.read_bytes())
            else:
                zf.write(binary_path, arcname=binary_path.name)
    elif archive_format == "tar.gz":
        with tarfile.open(archive_path, "w:gz") as tf:
            tarinfo = tf.gettarinfo(str(binary_path), arcname=binary_path.name)
            tarinfo.mode = 0o755
            with binary_path.open("rb") as fh:
                tf.addfile(tarinfo, fh)
    else:
        raise ValueError(f"Unsupported archive format: {archive_format}")

    size_mb = archive_path.stat().st_size / (1024 * 1024)
    print(f"Packaged {archive_path} ({size_mb:.2f} MB)")
    return archive_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Build, smoke-test, and package PDF Chomper release executables."
    )
    parser.add_argument(
        "--check-version",
        action="store_true",
        help="Verify pdf_chomper.py and pyproject.toml versions match (and optionally --tag) then exit.",
    )
    parser.add_argument(
        "--tag",
        help="Git tag name (e.g. v1.0.0) to validate against project version.",
    )
    parser.add_argument(
        "--smoke-test-source",
        action="store_true",
        help="Run the end-to-end smoke test against pdf_chomper.py directly without building.",
    )
    parser.add_argument(
        "--binary-name",
        help="Output executable name (without .exe suffix).",
    )
    parser.add_argument(
        "--archive-name",
        help="Output archive filename inside dist/.",
    )
    parser.add_argument(
        "--archive-format",
        choices=("zip", "tar.gz"),
        help="Archive format to produce.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    version = verify_versions(tag=args.tag)

    if args.check_version:
        return 0

    if args.smoke_test_source:
        smoke_test_executable([sys.executable, str(APP_SCRIPT)], version)
        return 0

    if not args.binary_name or not args.archive_name or not args.archive_format:
        raise SystemExit(
            "Building requires --binary-name, --archive-name, and --archive-format "
            "(or pass --check-version / --smoke-test-source)."
        )

    binary_path = build_pyinstaller_binary(args.binary_name)
    smoke_test_executable([str(binary_path)], version)
    package_binary(binary_path, DIST_DIR / args.archive_name, args.archive_format)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
