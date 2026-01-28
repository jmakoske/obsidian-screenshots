#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path


def process_png(path: Path) -> None:
    # Placeholder for actual processing logic.
    print(path)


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
    args = parser.parse_args()

    directory = args.dir.expanduser().resolve()
    if not directory.exists():
        raise SystemExit(f"Directory not found: {directory}")
    if not directory.is_dir():
        raise SystemExit(f"Not a directory: {directory}")

    png_files = iter_pngs(directory)
    if not png_files:
        print(f"No PNG files found in {directory}")
        return 0

    for png_path in png_files:
        process_png(png_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
