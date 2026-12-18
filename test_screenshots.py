import base64
import runpy
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

SCRIPT = Path(__file__).with_name("process-screenshots.py")
module = runpy.run_path(str(SCRIPT))
update = module["update_note"]
name = "Screenshot 2026-04-27 at 10.15.00.png"
ref = "assets/" + name
embed = f"![[{ref}]]"


class Notes(unittest.TestCase):
    def test_section_boundaries(self):
        before = "---\ntitle: Daily\n---\n```\n## Screenshots\n" + embed + "\n```\n"
        after = "## Tasks\n- [ ] Keep this"
        text = before + "## Screenshots\n\nEarlier\n" + after
        result = update(text, ref, "10:15", False)
        self.assertEqual(result, before + "## Screenshots\n\nEarlier\n\n### 10:15\n" + embed + "\n\n" + after)
        self.assertEqual(update(result, ref, "10:15", True), result)

    def test_existing_links(self):
        for link in (embed, f"[[{name}]]", f"![[{ref}|600]]", "![](" + ref.replace(" ", "%20") + ")"):
            self.assertEqual(update(link, ref, None, False), link)

    def test_time(self):
        for suffix, expected in [("1.45.12 PM", "13:45"), ("12.01.01 AM", "00:01"), ("", None)]:
            self.assertEqual(module["capture_time"]("2026-04-27 " + suffix + ".png", "2026-04-27"), expected)

    def test_legacy(self):
        text = "Notes\r\n" + ref + "\r\n"
        self.assertEqual(update(text, ref, None, False), text)
        self.assertEqual(update(text, ref, None, True), "Notes\r\n\r\n## Screenshots\r\n\r\n" + embed + "\r\n")

    def test_note_lookup(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            month = root / "2026" / "04"
            month.mkdir(parents=True)
            date = "2026-04-27"
            lookup = module["daily_note_path"]
            self.assertEqual(lookup(root, date), month / (date + ".md"))
            for folder in (root, month.parent, month):
                note = folder / (date + ".md")
                note.touch()
                self.assertEqual(lookup(root, date), note)

    def test_import_and_repair(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            dest = root / "Daily"
            (dest / "assets").mkdir(parents=True)
            note = dest / "2026-04-27.md"
            src = root / name
            src.write_bytes(base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII="))

            def run(*flags):
                subprocess.run([sys.executable, str(SCRIPT), "--dir", root, "--dest", dest,
                                "--assets", "assets", "--resolution", "10x10", *flags],
                               check=True, stdout=subprocess.DEVNULL)

            nested = dest / "2026" / "04" / note.name
            nested.parent.mkdir(parents=True)
            nested.touch()
            note.write_text("Keep")
            run()
            self.assertIn("![[../../" + ref + "]]", nested.read_text())
            self.assertEqual(note.read_text(), "Keep")
            nested.write_text(embed)
            run("--repair")
            self.assertEqual(nested.read_text(), embed)
            nested.write_text("Meeting")
            run("--repair")
            self.assertIn("![[../../" + ref + "]]", nested.read_text())
            self.assertEqual(note.read_text(), "Keep")
            nested.unlink()
            nested.parent.rmdir()
            nested.parent.parent.rmdir()
            note.unlink()
            (dest / ref).unlink()
            run("--create-missing")
            expected = "## Screenshots\n\n### 10:15\n" + embed + "\n"
            self.assertEqual(note.read_text(), expected)
            run("--overwrite")
            self.assertEqual(note.read_text(), expected)
            note.unlink()
            run("--create-missing")
            self.assertFalse(note.exists())
            src.unlink()
            original = (dest / ref).stat().st_mtime_ns
            run("--repair", "--create-missing", "--dryrun")
            self.assertFalse(note.exists())
            run("--repair", "--create-missing")
            run("--repair")
            self.assertEqual(note.read_text(), expected)
            self.assertEqual((dest / ref).stat().st_mtime_ns, original)


if __name__ == "__main__":
    unittest.main()
