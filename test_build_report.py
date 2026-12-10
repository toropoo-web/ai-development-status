import copy
import json
import tempfile
import unittest
from pathlib import Path

import build_report


class ReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.data = json.loads(build_report.SNAPSHOT.read_text(encoding="utf-8"))

    def test_snapshot_is_sanitized(self) -> None:
        build_report.assert_sanitized(self.data)

    def test_report_contains_all_systems(self) -> None:
        report = build_report.build(self.data)
        for system in self.data["systems"]:
            self.assertIn(system["name"], report)
        self.assertIn("Grok", report)
        self.assertIn("excluded", report.lower())

    def test_secret_is_rejected(self) -> None:
        unsafe = copy.deepcopy(self.data)
        unsafe["unresolved"].append("api_key=abcdefghijk123456")
        with self.assertRaises(ValueError):
            build_report.assert_sanitized(unsafe)

    def test_utf8_output_can_be_written(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "latest.md"
            output.write_text(build_report.build(self.data), encoding="utf-8")
            self.assertGreater(output.stat().st_size, 100)


if __name__ == "__main__":
    unittest.main()
