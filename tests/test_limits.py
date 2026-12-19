"""Limit and safety tests for Faro's read-only duplicate finder.

Run with: python -m unittest discover -s tests
Rich is stubbed so the core logic can be tested without the TUI dependency.
"""
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path

for name in ("rich", "rich.console", "rich.table"):
    sys.modules.setdefault(name, types.ModuleType(name))
sys.modules["rich.console"].Console = object
sys.modules["rich.table"].Table = object

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from faro import cli


class WalkTests(unittest.TestCase):
    def test_min_size_exclude_symlink_and_missing_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "big.bin").write_bytes(b"x" * 100)
            (root / "small.bin").write_bytes(b"x" * 10)
            (root / "skip.tmp").write_bytes(b"x" * 100)
            (root / "link.bin").symlink_to(root / "big.bin")
            files, warnings = cli.walk_files(
                [root, root / "missing"], min_size=50, exclude=["*.tmp"])
            self.assertEqual([Path(f.path).name for f in files], ["big.bin"])
            self.assertTrue(any("ausente" in w for w in warnings))

    def test_same_root_twice_is_deduplicated_by_inode(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.bin").write_bytes(b"data")
            files, _ = cli.walk_files([root, root], min_size=1, exclude=[])
            self.assertEqual(len(files), 1)


class ExactGroupTests(unittest.TestCase):
    def test_groups_by_content_not_name_and_counts_reclaimable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "one.txt").write_bytes(b"same-content")
            (root / "two.md").write_bytes(b"same-content")
            (root / "three.txt").write_bytes(b"same-size!!!")
            report = cli.make_report([root], 1, [], images=False, threshold=5)
            self.assertEqual(len(report["exact"]), 1)
            self.assertEqual(report["bytes_reclaimable_exact"], len(b"same-content"))
            # Read-only promise: nothing was altered.
            self.assertEqual((root / "one.txt").read_bytes(), b"same-content")

    def test_unique_files_form_no_groups(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.txt").write_bytes(b"aaaa")
            (root / "b.txt").write_bytes(b"bbbb")
            report = cli.make_report([root], 1, [], images=False, threshold=5)
            self.assertEqual(report["exact"], [])
            self.assertEqual(report["bytes_reclaimable_exact"], 0)


class ExportTests(unittest.TestCase):
    def _report(self, root):
        (root / "a.txt").write_bytes(b"dup")
        (root / "b.txt").write_bytes(b"dup")
        return cli.make_report([root], 1, [], images=False, threshold=5)

    def test_json_and_csv_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            report = self._report(root)
            cli.export(report, root / "r.json")
            data = json.loads((root / "r.json").read_text(encoding="utf-8"))
            self.assertEqual(data["files_scanned"], 2)
            cli.export(report, root / "r.csv")
            rows = (root / "r.csv").read_text(encoding="utf-8").splitlines()
            self.assertEqual(rows[0], "tipo,grupo,caminho,bytes")
            self.assertEqual(len(rows), 3)

    def test_unknown_extension_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                cli.export({}, Path(tmp) / "r.xml")


class SimilarImageTests(unittest.TestCase):
    def test_identical_images_cluster_and_broken_image_warns(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gradient = Image.linear_gradient("L").resize((64, 64))
            gradient.save(root / "a.png")
            gradient.save(root / "b.png")
            (root / "broken.png").write_bytes(b"not an image")
            (root / "notes.txt").write_bytes(b"ignored")
            files, _ = cli.walk_files([root], 1, [])
            groups, warnings = cli.similar_images(files, threshold=5)
            self.assertEqual(len(groups), 1)
            self.assertEqual(len(groups[0]), 2)
            self.assertTrue(any("broken.png" in w for w in warnings))


if __name__ == "__main__":
    unittest.main()
