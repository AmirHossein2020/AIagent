"""FileWriter containment (defect F4)."""

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from remediation.tests.support import ROOT

from agents.file_writer import FileWriterAgent


class FileWriterSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = Path(tempfile.mkdtemp(prefix="writer_")).resolve()
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.outside = Path(tempfile.mkdtemp(prefix="outside_")).resolve()
        self.addCleanup(shutil.rmtree, self.outside, ignore_errors=True)
        self.writer = FileWriterAgent()

    def test_valid_relative_path_is_written_inside(self):
        self.assertTrue(self.writer.write_file(self.temp, "backend/apps/x/models.py", "x = 1"))
        self.assertEqual((self.temp / "backend/apps/x/models.py").read_text(encoding="utf-8"), "x = 1")

    def test_nested_path_creates_directories_inside(self):
        self.assertTrue(
            self.writer.write_file(self.temp, "frontend/src/components/ThingForm.jsx", "export default 1;")
        )
        self.assertTrue((self.temp / "frontend/src/components/ThingForm.jsx").is_file())

    def test_pathlib_workspace_does_not_escape_to_drive_root(self):
        """Regression: `hasattr(Path, "root")` used to redirect writes to C:\\."""
        self.assertTrue(self.writer.write_file(Path(self.temp), "backend/apps/y/models.py", "y = 2"))
        self.assertTrue((self.temp / "backend/apps/y/models.py").is_file())
        self.assertFalse(Path("/backend/apps/y/models.py").exists())

    def test_workspace_object_is_supported(self):
        workspace = SimpleNamespace(root=self.temp)
        self.assertTrue(self.writer.write_file(workspace, "backend/apps/z/models.py", "z = 3"))
        self.assertTrue((self.temp / "backend/apps/z/models.py").is_file())

    def test_absolute_paths_are_rejected(self):
        for path in (
            "/backend/apps/x/models.py",
            "C:/backend/apps/x/models.py",
            "C:\\backend\\apps\\x\\models.py",
            "/tmp/evil.py",
        ):
            self.assertFalse(self.writer.write_file(self.temp, path, "boom"), path)

    def test_unc_path_is_rejected(self):
        self.assertFalse(self.writer.write_file(self.temp, "\\\\server\\share\\backend\\x.py", "boom"))

    def test_traversal_is_rejected(self):
        for path in ("../outside.txt", "backend/../../outside.txt", "backend/./x.py"):
            self.assertFalse(self.writer.write_file(self.temp, path, "boom"), path)
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_symlink_escape_is_rejected(self):
        link = self.temp / "backend"
        try:
            os.symlink(self.outside, link, target_is_directory=True)
        except (OSError, NotImplementedError, AttributeError):
            self.skipTest("symlinks are not available")
        self.assertFalse(self.writer.write_file(self.temp, "backend/escape.py", "boom"))
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_no_file_outside_the_workspace_is_created(self):
        before = set(self.outside.rglob("*"))
        self.writer.write_file(self.temp, "../escape.txt", "boom")
        self.writer.write_file(self.temp, "C:\\backend\\escape.txt", "boom")
        self.assertEqual(set(self.outside.rglob("*")), before)
        self.assertFalse((ROOT.parent / "escape.txt").exists())


if __name__ == "__main__":
    unittest.main()
