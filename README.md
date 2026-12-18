# Obsidian Screenshot Processor

`process-screenshots.py` matches PNG screenshots to Obsidian daily notes by
the date in each filename. It embeds each image under a timestamp in
the daily note’s `## Screenshots` section.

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
into `Daily/assets/` and adds the following Markdown to `Daily/2026-04-27.md`,
creating the note if needed.

```markdown
## Screenshots

### 10:15
![[assets/Screenshot 2026-04-27 at 10.15.00.png]]
```

**Repeat runs with `--dest` skip existing images.** If the filename already
exists in the copy directory (including `--assets`), the script leaves the
image alone and skips both note creation and appending for that image.
This applies even if the note is missing the path.

Use `--overwrite` to replace images. The script checks for existing links
even when overwriting or running without a destination. It recognises
Obsidian links and embeds (including width settings), simple Markdown
links to the relative path and standalone paths from earlier versions.

New entries go at the end of the first `## Screenshots` section, before
the next level-one or level-two heading. If needed, the script adds the
section at the end of the note. Times come from the filename after the
date, including 12-hour times with AM or PM. Images without a recognised
time get an embed without a time heading.

## Daily note folders

Imports and `--repair` look for the first existing note in this order,
relative to `--dest` (or `--dir` when importing in place).

1. `2026/04/2026-04-27.md`
2. `2026/2026-04-27.md`
3. `2026-04-27.md`

If none exists, `--create-missing` uses the most specific existing folder
in that list. The script does not create folders or follow symlinked year
or month directories. Images stay in the configured copy directory.
For example, the April note links to a shared image using
`![[../../assets/Screenshot 2026-04-27 at 10.15.00.png]]`.

## Repair existing notes

Preview repairs against the stored screenshots, even if the original
Desktop files are gone.

```bash
python3 process-screenshots.py --dest "$HOME/Documents/My Vault/Daily" \
  --assets assets --repair --create-missing --dryrun
```

Remove `--dryrun` to apply the changes. Repair scans the assets folder,
falling back to `--dest` or, without a destination, `--dir`. The usual
prefix, resolution and date filters apply. It adds missing embeds and
converts standalone legacy paths into entries in the Screenshots section.
It leaves existing links in place, including any pre-existing duplicates.
It never copies images and cannot be combined with `--overwrite`.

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
| `--overwrite` | Replace destination images and add missing references. |
| `--repair` | Restore missing embeds from stored images and migrate standalone paths. |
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
