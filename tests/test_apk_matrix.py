import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / '.github/scripts/apk-matrix.py'


class ApkMatrixTest(unittest.TestCase):
    def test_only_apk_files_are_listed(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            for name in ('x86_64.apk', 'arm debug.apk', 'output-metadata.json'):
                (output / name).touch()
            (output / 'baselineProfiles').mkdir()
            (output / 'directory.apk').mkdir()

            result = subprocess.run([sys.executable, SCRIPT], cwd=output, capture_output=True,
                                    text=True, check=True)

            self.assertEqual(json.loads(result.stdout), ['arm debug.apk', 'x86_64.apk'])

    def test_metadata_alone_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            (Path(directory) / 'output-metadata.json').touch()
            result = subprocess.run([sys.executable, SCRIPT], cwd=directory, capture_output=True)

            self.assertNotEqual(result.returncode, 0)
            self.assertFalse(result.stdout)


if __name__ == '__main__':
    unittest.main()
