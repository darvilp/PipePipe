import re
import unittest
from pathlib import Path


class ReadmeScreenshotTest(unittest.TestCase):
    def test_screenshots_open_existing_images(self):
        root = Path(__file__).resolve().parents[1]
        readme = (root / "README.md").read_text(encoding="utf-8")
        targets = re.findall(r'\[<img\b[^>]+>\]\((fastlane/[^)]+)\)', readme)
        self.assertTrue(targets, "Expected screenshot links in the README")
        for target in targets:
            with self.subTest(target=target):
                self.assertTrue((root / target).is_file(), target)
