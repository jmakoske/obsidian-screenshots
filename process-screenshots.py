#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any
from urllib.parse import unquote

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
    repair: bool = False,
    overwrite: bool = False,
) -> None:
    width, height = extract_dimensions(path)
    if is_larger_than_screen(width, height, screen_width, screen_height):
        return

    image_path = path if repair else copy_png(path, copy_dir, dryrun, overwrite)
    if image_path is None:
        print(f"Skipping existing file: {copy_dir / path.name}")
        return

    date = extract_date(path.name)
    if date is not None:
        append_filename_to_date_file(path, image_path, date, dest_dir, create_missing, dryrun, repair)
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


def capture_time(name: str, date: str) -> str | None:
    match = re.search(
        r"\b([01]?\d|2[0-3])[.:]([0-5]\d)(?:[.:][0-5]\d)?(?:\s*([AP]M)\b)?",
        name.split(date, 1)[1], re.I,
    )
    if not match:
        return None
    hour, minute, period = match.groups()
    h = int(hour)
    if period:
        h = h % 12 + (12 if period.upper() == "PM" else 0)
    return f"{h:02d}:{minute}"


def markdown_lines(lines: list[str]):
    """Ignore YAML front matter and fenced examples when editing notes."""
    front = bool(lines and lines[0].strip() == "---")
    fence = ""
    for i, raw in enumerate(lines):
        line = raw.rstrip("\r\n")
        if front:
            if i and line.strip() in ("---", "..."):
                front = False
            continue
        if fence:
            if line.strip().startswith(fence) and not line.strip().strip(fence[0]):
                fence = ""
            continue
        opening = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if opening:
            fence = opening[1]
        elif not line.startswith(("    ", "\t")):
            yield i, line


def daily_note_path(root: Path, date: str) -> Path:
    """Prefer existing notes over creating one in a more specific folder."""
    year, month, _ = date.split("-")
    folders = [root]
    for part in (year, month):
        folder = folders[-1] / part
        if folder.is_symlink() or not folder.is_dir():
            break
        folders.append(folder)
    for folder in reversed(folders):
        note = folder / f"{date}.md"
        if note.exists():
            return note
    return folders[-1] / f"{date}.md"


def update_note(
    text: str, reference: str, stamp: str | None, repair: bool,
    root_reference: str | None = None,
) -> str:
    references = {reference, root_reference or reference}
    lines = text.splitlines(keepends=True)
    newline = "\r\n" if "\r\n" in text else "\n"
    section = None
    end = len(lines)
    legacy = []
    for i, line in markdown_lines(lines):
        for link in re.findall(r"\[\[([^\]]+)\]\]", line):
            target = link.split("|", 1)[0].strip().removeprefix("./")
            if target in references or target == Path(reference).name:
                return text
        for link in re.findall(r"\[[^\]]*\]\(([^)]+)\)", line):
            if unquote(link.strip("<>")).removeprefix("./") in references:
                return text
        if line.strip() in references:
            legacy.append(i)
        if section is None and re.fullmatch(r" {0,3}##\s+Screenshots\s*", line):
            section = i
        elif section is not None and end == len(lines) and re.match(r"^ {0,3}#{1,2}\s", line):
            end = i

    if legacy and not repair:
        return text
    for i in legacy:
        lines[i] = ""
    entry = f"![[{reference}]]{newline}"
    if stamp:
        entry = f"### {stamp}{newline}" + entry
    if section is None:
        entry = f"## Screenshots{newline}{newline}" + entry
    before, after = "".join(lines[:end]), "".join(lines[end:])
    if before and not before.endswith("\n"):
        before += newline
    if before and not before.endswith(newline * 2):
        before += newline
    return before + entry + (newline if after else "") + after


def append_filename_to_date_file(
    path: Path,
    image_path: Path,
    date: str,
    dest_dir: Path | None,
    create_missing: bool,
    dryrun: bool,
    repair: bool = False,
) -> None:
    target_dir = dest_dir or path.parent
    note = daily_note_path(target_dir, date)
    reference = Path(os.path.relpath(image_path, note.parent)).as_posix()
    root_reference = image_path.relative_to(target_dir).as_posix()
    exists = note.exists()
    if not exists and not create_missing:
        print(f"{note} does not exist")
        return
    if note.is_symlink() or (exists and not note.is_file()):
        print(f"Skipping non-regular note: {note}")
        return
    original = note.read_bytes() if exists else b""
    text = original.decode("utf-8-sig")
    updated = update_note(text, reference, capture_time(path.name, date), repair, root_reference)
    if updated == text:
        return
    if dryrun:
        action = "update" if exists else "create"
        print(f"DRYRUN: would {action} {note} with ![[{reference}]]")
        return
    data = updated.encode("utf-8-sig" if original.startswith(b"\xef\xbb\xbf") else "utf-8")
    if not exists:
        with note.open("xb") as handle:
            handle.write(data)
        return
    # Stage edits beside the note to avoid truncating it on write failure.
    with NamedTemporaryFile(dir=note.parent, delete=False) as handle:
        temp = Path(handle.name)
    try:
        temp.write_bytes(data)
        shutil.copymode(note, temp)
        if note.read_bytes() != original:
            raise SystemExit(f"Note changed during import, retry with --repair: {note}")
        temp.replace(note)
    finally:
        temp.unlink(missing_ok=True)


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
        help="Create missing daily Markdown files before adding embeds.",
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--repair",
        action="store_true",
        help="Scan stored images for missing embeds and convert legacy paths without copying.",
    )
    mode.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing destination images and add missing embeds.",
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
    if not (args.repair and args.dest) and not directory.exists():
        raise SystemExit(f"Directory not found: {directory}")
    if not (args.repair and args.dest) and not directory.is_dir():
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

    if args.repair and copy_dir is not None:
        directory = copy_dir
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
            repair=args.repair,
            overwrite=args.overwrite,
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
