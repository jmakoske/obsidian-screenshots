# Obsidian Screenshot Processor

`process-screenshots.py` scans a directory for PNG files and prints basic metadata for each screenshot. It can also append screenshot image paths to existing daily Markdown notes.

## What it does

- Finds all `.png` files in the selected directory.
- Skips PNG files whose filename does not start with the configured prefix.
- Prints the current date and time as the first output line.
- Reads and prints the built-in laptop display resolution using `system_profiler`.
- Sorts the PNG files by filename before processing.
- Extracts a date from each filename when it contains a `YYYY-MM-DD` value.
- Reads the image width and height when Pillow is installed.
- Skips images whose width or height is larger than the built-in laptop display.
- Copies processed PNG files to `--dest`, or to the `--assets` subdirectory when provided.
- Prints the file path, extracted date, and dimensions.
- Appends the copied PNG path to a daily `{date}.md` file when a date is found.

## Usage

```bash
python3 process-screenshots.py --dir /path/to/screenshots
```

Use `--dest` to copy PNG files and use daily Markdown files in another directory:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --dest /path/to/notes
```

Use `--assets` to copy PNG files into an existing subdirectory of `--dest`:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --dest /path/to/notes --assets assets
```

Use `--create-missing` to create daily Markdown files that do not already exist:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --dest /path/to/notes --create-missing
```

Use `--dryrun` to preview Markdown file changes without writing anything:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --dest /path/to/notes --create-missing --dryrun
```

Use `--prefix` to process a different filename prefix:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --prefix "Screen Shot"
```

Use `--no_prefix` to process all PNG files regardless of filename:

```bash
python3 process-screenshots.py --dir /path/to/screenshots --no_prefix
```

## Command-line options

- `--dir`: Directory containing PNG files. Defaults to the current directory.
- `--dest`: Optional destination directory for copied PNG files and daily Markdown files.
- `--assets`: Existing subdirectory of `--dest` where PNG files should be copied.
- `--prefix`: Only process PNG files whose filename starts with this value. Defaults to `Screenshot`.
- `--no_prefix`: Process all PNG files without checking the filename prefix.
- `--create-missing`: Create missing daily Markdown files before appending PNG image paths.
- `--dryrun`: Print the files that would be copied, created, or appended without changing files.

## Filename prefix

By default, the script only processes PNG files whose filename starts with `Screenshot`. Files with other names are skipped with no copy, Markdown update, or metadata output.

Use `--no_prefix` to disable the prefix check and process every PNG file in the selected directory.

## Laptop display resolution

At startup, the script runs:

```bash
system_profiler -json SPDisplaysDataType
```

It scans the JSON for a display marked as built-in or internal, then prints that display's width and height. External displays are ignored.

## Date matching

The script looks for dates in this format:

```text
YYYY-MM-DD
```

For example, this filename contains an extractable date:

```text
Screenshot 2026-04-27 at 10.15.00.png
```

The extracted date is:

```text
2026-04-27
```

## Markdown note updates

When a PNG filename contains a date, the script checks for a matching Markdown file:

```text
{date}.md
```

For a screenshot dated `2026-04-27`, it looks for:

```text
2026-04-27.md
```

If that file exists, the script appends the PNG image path to it. If `--create-missing` is used, the script creates the Markdown file first when it does not exist.

If `--dest` is provided, the script looks for the Markdown file in the destination directory. Otherwise, it looks in the same directory as the PNG file.

When `--dest` is provided, the appended image path points to the copied PNG location relative to the daily Markdown file directory. For example, `--assets assets` appends `assets/example.png`.

With `--dryrun`, the script only prints the Markdown file changes it would make. It does not create files or append image paths.

## PNG copying

When `--dest` is provided, each processed PNG file is copied to the destination directory. When `--assets` is provided, the PNG file is copied to that existing subdirectory inside `--dest` instead.

The script quits if `--assets` is provided without `--dest`, points outside `--dest`, or does not already exist.

With `--dryrun`, the script prints the copy operations it would perform without copying files.

## Image dimensions

Image width and height are read with Pillow:

```bash
python3 -m pip install Pillow
```

If Pillow is not installed, dimensions are printed as `None None`.

Images can only be skipped by screen size when Pillow is installed, because the script needs Pillow to read PNG dimensions.
