#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
from pathlib import Path

try:
    from PIL import Image
except ImportError:  # pragma: no cover - optional dependency
    Image = None


def process_png(
    path: Path,
    dest_dir: Path | None,
    create_missing: bool,
    dryrun: bool,
) -> None:
    # Placeholder for actual processing logic.
    date = extract_date(path.name)
    width, height = extract_dimensions(path)
    if date is not None:
        append_filename_to_date_file(path, date, dest_dir, create_missing, dryrun)
    if date is None:
        print(path, width, height)
        return
    if dest_dir is None:
        print(f"{path} {date} {width} {height}")
        return
    print(f"{path} {date} {width} {height} -> {dest_dir}")


def extract_date(filename: str) -> str | None:
    match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", filename)
    if match:
        return match.group(1)
    return None


def extract_dimensions(path: Path) -> tuple[int | None, int | None]:
    if Image is None:
        return None, None
    with Image.open(path) as img:
        return img.size


def append_filename_to_date_file(
    path: Path,
    date: str,
    dest_dir: Path | None,
    create_missing: bool,
    dryrun: bool,
) -> None:
    target_dir = dest_dir if dest_dir is not None else path.parent
    date_file = target_dir / f"{date}.md"
    if not date_file.exists():
        if create_missing:
            if dryrun:
                print(f"DRYRUN: would create {date_file}")
                print(f"DRYRUN: would append {path.name} to {date_file}")
                return
            date_file.touch()
        else:
            print(f"{date_file} does not exist")
            return
    if not date_file.is_file():
        print(f"{date_file} is not a file")
        return
    if dryrun:
        print(f"DRYRUN: would append {path.name} to {date_file}")
        return
    with date_file.open("a", encoding="utf-8") as handle:
        handle.write(f"{path.name}\n")


def iter_pngs(directory: Path) -> list[Path]:
    return sorted(p for p in directory.glob("*.png") if p.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description="Process PNG screenshots in a directory.")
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
        "--create-missing",
        action="store_true",
        help="Create missing daily Markdown files before appending filenames.",
    )
    parser.add_argument(
        "--dryrun",
        action="store_true",
        help="Print file changes that would be made without writing anything.",
    )
    args = parser.parse_args()

    directory = args.dir.expanduser().resolve()
    if not directory.exists():
        raise SystemExit(f"Directory not found: {directory}")
    if not directory.is_dir():
        raise SystemExit(f"Not a directory: {directory}")

    dest_dir = None
    if args.dest is not None:
        dest_dir = args.dest.expanduser().resolve()
        if not dest_dir.exists():
            raise SystemExit(f"Destination directory not found: {dest_dir}")
        if not dest_dir.is_dir():
            raise SystemExit(f"Destination is not a directory: {dest_dir}")

    png_files = iter_pngs(directory)
    if not png_files:
        print(f"No PNG files found in {directory}")
        return 0

    for png_path in png_files:
        process_png(png_path, dest_dir, args.create_missing, args.dryrun)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
