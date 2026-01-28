#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
from pathlib import Path


def process_png(path: Path, dest_dir: Path | None) -> None:
    # Placeholder for actual processing logic.
    date = extract_date(path.name)
    if date is None:
        print(path)
        return
    if dest_dir is None:
        print(f"{path} {date}")
        return
    print(f"{path} {date} -> {dest_dir}")


def extract_date(filename: str) -> str | None:
    match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", filename)
    if match:
        return match.group(1)
    return None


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
        process_png(png_path, dest_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
