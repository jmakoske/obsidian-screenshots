# Obsidian Screenshot Processor

`process-screenshots.py` matches PNG screenshots to Obsidian daily notes by
the date in each filename. It appends a **plain text path** to the note.
It does not generate an Obsidian embed or a Markdown link.

## Quick start

Run the script from this repository with Python 3.9 or newer on macOS.
Automatic detection requires a built-in display visible to macOS.
Use `--resolution 3024x1964` with your laptop’s actual pixel dimensions
to bypass detection, including during a dry run.

For example, suppose your screenshots are on the Desktop and your vault
has a `Daily` folder containing an `assets` folder. Adjust the paths below
to match your setup. All directories must already exist.

```bash
python3 process-screenshots.py \
  --dir "$HOME/Desktop" \
  --dest "$HOME/Documents/My Vault/Daily" \
  --assets assets \
  --create-missing \
  --dryrun
```

Review the proposed copies and note edits. Remove `--dryrun` to apply them.

For `Screenshot 2026-04-27 at 10.15.00.png`, this command copies the image
into `Daily/assets/` and appends the following text to `Daily/2026-04-27.md`,
creating the note if needed.

```text
assets/Screenshot 2026-04-27 at 10.15.00.png
```

**Repeat runs with `--dest` skip existing images.** If the filename already
exists in the copy directory (including `--assets`), the script leaves the
image alone and skips both note creation and appending for that image.
This applies even if the note is missing the path.

Use `--overwrite` to replace the image and append its path again under the
usual note creation rules. This can duplicate entries. Without `--dest`,
no copy occurs and the script appends paths on every run.

## Options

| Option | Effect |
| --- | --- |
| `--dir DIR` | Scan this directory. Defaults to the current directory. |
| `--dest DIR` | Copy images here and look for daily notes here. If omitted, update notes in the source directory without copying images. |
| `--assets PATH` | Copy images into an existing folder relative to `--dest`. The path must resolve within the destination. |
| `--prefix TEXT` | Match a case-sensitive filename prefix. Defaults to `Screenshot`. |
| `--no_prefix` | Ignore the prefix, including any supplied with `--prefix`. |
| `--create-missing` | Create missing daily notes. By default, the script reports missing notes and leaves them absent. |
| `--resolution WIDTHxHEIGHT` | Set the laptop screen size in pixels and skip `system_profiler`. |
| `--overwrite` | Replace existing destination images and process their note entries again. |
| `--dryrun` | Preview copies, note creation and appends without writing files. |
| `-h`, `--help` | Show command-line help and exit. |

## How files are selected

1. The script scans only the top level of the source directory for
   `*.png` files and processes matching names in sorted order.
2. The script silently skips images wider or taller than the detected
   or supplied laptop resolution. It reads dimensions with Pillow if
   installed, otherwise directly from the PNG header. This size check
   cannot distinguish external screenshots that fit within both limits
   from laptop screenshots, including cropped captures.
3. If you specified `--dest`, the script copies each selected image
   **before** checking the date or note. Even undated images and images
   with missing notes get copied.
4. The first standalone date matching `20YY-MM-DD` selects the note.
   Spaces and hyphens can surround the date, but adjacent letters,
   digits or underscores prevent a match. The script does not validate
   calendar dates or use file timestamps.

## Troubleshooting display detection

If the script reports `No laptop display found in system_profiler output`
or cannot read the resolution, inspect the display data with

```bash
system_profiler -json SPDisplaysDataType
```

The script looks for a display type containing `built-in` or a connection
type containing `internal`, then reads a resolution such as `2560 x 1600`.
Without an override, detection failure stops processing before any files
are copied or edited. External displays do not provide a fallback.
