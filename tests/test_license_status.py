import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ct_workstation.license_status import has_saved_license, local_license_home


class LicenseStatusTests(unittest.TestCase):
    def test_status_is_local_to_each_user_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            first, second = Path(directory) / "user_one", Path(directory) / "user_two"
            first.mkdir()
            second.mkdir()
            (first / "config.json").write_text(json.dumps({"license_number": "example-only"}), encoding="utf-8")
            self.assertTrue(has_saved_license(first))
            self.assertFalse(has_saved_license(second))

    def test_missing_malformed_and_empty_configuration(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            self.assertFalse(has_saved_license(directory))
            for content in ("{bad json", "null", "[]", '{"license_number": "  "}', '{"license_number": 123}'):
                with self.subTest(content=content):
                    config.write_text(content, encoding="utf-8")
                    self.assertFalse(has_saved_license(directory))

    def test_license_home_uses_user_data_directory(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict("os.environ", {"LOCALAPPDATA": directory}):
            self.assertEqual(local_license_home(), Path(directory) / "CTWorkstation" / "TotalSegmentator")


if __name__ == "__main__":
    unittest.main()
