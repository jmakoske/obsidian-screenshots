#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional dependency
    Image = None


def process_png(
    path: Path,
    dest_dir: Path | None,
    copy_dir: Path | None,
    create_missing: bool,
    dryrun: bool,
    screen_width: int,
    screen_height: int,
    overwrite: bool = False,
) -> None:
    width, height = extract_dimensions(path)
    if is_larger_than_screen(width, height, screen_width, screen_height):
        return

    image_path = copy_png(path, copy_dir, dryrun, overwrite)
    if image_path is None:
        print(f"Skipping existing file: {copy_dir / path.name}")
        return

    date = extract_date(path.name)
    if date is not None:
        append_filename_to_date_file(path, image_path, date, dest_dir, create_missing, dryrun)
    if date is None:
        print(path, width, height)
        return
    if dest_dir is None:
        print(f"{path} {date} {width} {height}")
        return
    print(f"{path} {date} {width} {height} -> {copy_dir}")


def extract_date(filename: str) -> str | None:
    match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", filename)
    if match:
        return match.group(1)
    return None


def extract_dimensions(path: Path) -> tuple[int, int]:
    if Image is None:
        # PNG stores width and height in the first eight bytes of IHDR.
        with path.open("rb") as handle:
            header = handle.read(24)
        if len(header) != 24 or header[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
            raise SystemExit(f"Invalid PNG header: {path}")
        return struct.unpack(">II", header[16:])
    with Image.open(path) as img:
        return img.size


def is_larger_than_screen(
    width: int,
    height: int,
    screen_width: int,
    screen_height: int,
) -> bool:
    return width > screen_width or height > screen_height


def copy_png(
    path: Path, copy_dir: Path | None, dryrun: bool, overwrite: bool = False
) -> Path | None:
    if copy_dir is None:
        return path

    target = copy_dir / path.name
    if not overwrite and (target.exists() or target.is_symlink()):
        return None
    if path.resolve() == target.resolve():
        return target
    if dryrun:
        print(f"DRYRUN: would copy {path} to {target}")
        return target
    if overwrite:
        shutil.copy2(path, target)
    else:
        # Exclusive creation also protects files created after the initial check.
        with path.open("rb") as source:
            try:
                output = target.open("xb")
            except FileExistsError:
                return None
            try:
                with output:
                    shutil.copyfileobj(source, output)
                shutil.copystat(path, target)
            except OSError:
                target.unlink(missing_ok=True)
                raise
    return target


def extract_laptop_screen_resolution() -> tuple[int, int]:
    try:
        result = subprocess.run(
            ["system_profiler", "-json", "SPDisplaysDataType"],
            check=True,
            capture_output=True,
            text=True,
        )
    except subprocess.CalledProcessError as error:
        raise SystemExit("system_profiler failed to read display information") from error

    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise SystemExit("system_profiler returned invalid JSON") from error

    for display in iter_display_entries(data):
        if not is_laptop_display(display):
            continue
        resolution = extract_resolution(display)
        if resolution is None:
            display_name = display.get("_name", "unknown display")
            raise SystemExit(f"No resolution found for laptop display: {display_name}")
        return resolution

    raise SystemExit("No laptop display found in system_profiler output")


def iter_display_entries(value: Any) -> list[dict[str, Any]]:
    displays: list[dict[str, Any]] = []
    if isinstance(value, dict):
        if is_display_entry(value):
            displays.append(value)
        for child in value.values():
            displays.extend(iter_display_entries(child))
    elif isinstance(value, list):
        for child in value:
            displays.extend(iter_display_entries(child))
    return displays


def is_display_entry(value: dict[str, Any]) -> bool:
    return any(
        key in value
        for key in (
            "_spdisplays_pixels",
            "_spdisplays_resolution",
            "spdisplays_connection_type",
            "spdisplays_display_type",
        )
    )


def is_laptop_display(display: dict[str, Any]) -> bool:
    display_type = str(display.get("spdisplays_display_type", "")).lower()
    connection_type = str(display.get("spdisplays_connection_type", "")).lower()
    return "built-in" in display_type or "internal" in connection_type


def extract_resolution(display: dict[str, Any]) -> tuple[int, int] | None:
    for key in (
        "_spdisplays_pixels",
        "spdisplays_pixels",
        "spdisplays_pixelresolution",
        "_spdisplays_resolution",
        "spdisplays_resolution",
    ):
        value = display.get(key)
        if value is None:
            continue
        match = re.search(r"(\d+)\s*x\s*(\d+)", str(value), re.IGNORECASE)
        if match:
            return int(match.group(1)), int(match.group(2))
    return None


def append_filename_to_date_file(
    path: Path,
    image_path: Path,
    date: str,
    dest_dir: Path | None,
    create_missing: bool,
    dryrun: bool,
) -> None:
    target_dir = dest_dir if dest_dir is not None else path.parent
    date_file = target_dir / f"{date}.md"
    image_reference = image_path_reference(image_path, target_dir)
    if not date_file.exists():
        if create_missing:
            if dryrun:
                print(f"DRYRUN: would create {date_file}")
                print(f"DRYRUN: would append {image_reference} to {date_file}")
                return
            date_file.touch()
        else:
            print(f"{date_file} does not exist")
            return
    if not date_file.is_file():
        print(f"{date_file} is not a file")
        return
    if dryrun:
        print(f"DRYRUN: would append {image_reference} to {date_file}")
        return
    with date_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{image_reference}\n")


def image_path_reference(image_path: Path, note_dir: Path) -> str:
    try:
        return image_path.relative_to(note_dir).as_posix()
    except ValueError:
        return str(image_path)


def iter_pngs(directory: Path, prefix: str | None) -> list[Path]:
    return sorted(
        p
        for p in directory.glob("*.png")
        if p.is_file() and (prefix is None or p.name.startswith(prefix))
    )


def parse_resolution(value: str) -> tuple[int, int]:
    match = re.fullmatch(r"([1-9][0-9]*)[xX]([1-9][0-9]*)", value)
    if not match:
        raise argparse.ArgumentTypeError("expected WIDTHxHEIGHT in pixels, e.g. 3024x1964")
    return int(match[1]), int(match[2])


def main() -> int:
    parser = argparse.ArgumentParser(description="Process PNG screenshots in a directory.")
    parser.add_argument(
        "--resolution",
        type=parse_resolution,
        metavar="WIDTHxHEIGHT",
        help="Use the laptop's pixel dimensions instead of detecting them (e.g. 3024x1964).",
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path.cwd(),
        help="Directory containing PNG files (default: current directory).",
    )
    parser.add_argument(
        "--dest",
        type=Path,
        default=None,
        help="Destination directory for output (optional).",
    )
    parser.add_argument(
        "--assets",
        type=Path,
        default=None,
        help="Existing subdirectory of --dest for copied PNG files (optional).",
    )
    parser.add_argument(
        "--prefix",
        default="Screenshot",
        help="Only process PNG files whose filename starts with this prefix.",
    )
    parser.add_argument(
        "--no_prefix",
        action="store_true",
        help="Process all PNG files without checking the filename prefix.",
    )
    parser.add_argument(
        "--create-missing",
        action="store_true",
        help="Create missing daily Markdown files before appending filenames.",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing destination images and append their paths again.",
    )
    parser.add_argument(
        "--dryrun",
        action="store_true",
        help="Print file changes that would be made without writing anything.",
    )
    args = parser.parse_args()

    print(f"Current date and time: {datetime.now().astimezone().isoformat(timespec='seconds')}")

    screen_width, screen_height = args.resolution or extract_laptop_screen_resolution()
    print(f"Laptop display resolution: {screen_width} {screen_height}")

    directory = args.dir.expanduser().resolve()
    if not directory.exists():
        raise SystemExit(f"Directory not found: {directory}")
    if not directory.is_dir():
        raise SystemExit(f"Not a directory: {directory}")

    dest_dir = None
    copy_dir = None
    if args.dest is not None:
        dest_dir = args.dest.expanduser().resolve()
        if not dest_dir.exists():
            raise SystemExit(f"Destination directory not found: {dest_dir}")
        if not dest_dir.is_dir():
            raise SystemExit(f"Destination is not a directory: {dest_dir}")
        copy_dir = dest_dir

    if args.assets is not None:
        if dest_dir is None:
            raise SystemExit("--assets requires --dest")
        if args.assets.is_absolute():
            raise SystemExit("--assets must be a subdirectory path relative to --dest")
        copy_dir = (dest_dir / args.assets).resolve()
        if not copy_dir.is_relative_to(dest_dir):
            raise SystemExit(f"Assets directory is outside destination: {copy_dir}")
        if not copy_dir.exists():
            raise SystemExit(f"Assets directory not found: {copy_dir}")
        if not copy_dir.is_dir():
            raise SystemExit(f"Assets path is not a directory: {copy_dir}")

    prefix = None if args.no_prefix else args.prefix
    png_files = iter_pngs(directory, prefix)
    if not png_files:
        if prefix is None:
            print(f"No PNG files found in {directory}")
        else:
            print(f"No PNG files found in {directory} matching prefix {prefix!r}")
        return 0

    for png_path in png_files:
        process_png(
            png_path,
            dest_dir,
            copy_dir,
            args.create_missing,
            args.dryrun,
            screen_width,
            screen_height,
            overwrite=args.overwrite,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
