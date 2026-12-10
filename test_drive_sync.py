import copy
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import build_report
import drive_sync


class DriveSyncTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.snapshot = json.loads(build_report.SNAPSHOT.read_text(encoding="utf-8"))

    def test_prepare_and_local_sync(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            staging = root / "staging"
            target = root / "drive"
            manifest = drive_sync.prepare_export(staging)
            result = drive_sync.sync_local(staging, target, manifest)
            self.assertTrue(result["verified"])
            self.assertTrue(manifest["semantic_match"])
            for name in (*manifest["files"], drive_sync.EXPORT_NAMES["manifest"]):
                self.assertTrue((target / name).is_file())

    def test_json_difference_is_rejected(self) -> None:
        changed = copy.deepcopy(self.snapshot)
        changed["updated_at"] = "different"
        with self.assertRaises(ValueError):
            drive_sync.verify_semantic_match(
                self.snapshot, build_report.build(self.snapshot), changed
            )

    def test_markdown_missing_hold_is_rejected(self) -> None:
        report = build_report.build(self.snapshot).replace("104-image production", "")
        with self.assertRaises(ValueError):
            drive_sync.verify_semantic_match(self.snapshot, report, self.snapshot)

    def test_generated_secret_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            drive_sync.assert_text_sanitized("access_token=abcdefghijk123456")

    def test_configured_drive_directory_is_detected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            with patch.dict(os.environ, {"GOOGLE_DRIVE_SYNC_DIR": directory}):
                self.assertIn(str(Path(directory).resolve()), drive_sync.detect_drive_desktop())


if __name__ == "__main__":
    unittest.main()
