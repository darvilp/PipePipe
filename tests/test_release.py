import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class ReleaseTest(unittest.TestCase):
    def test_failed_pull_stops_before_publish(self):
        script = Path(__file__).resolve().parents[1] / "release.sh"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "PipePipeClient").mkdir()
            (root / "PipePipeExtractor").mkdir()
            git = root / "git"
            git.write_text(
                '#!/bin/sh\nprintf "%s\\n" "$*" >> "$GIT_CALLS"\n'
                'if [ "$1" = pull ]; then exit 23; fi\n'
            )
            git.chmod(0o755)
            calls = root / "git-calls"
            env = dict(os.environ, PATH=f"{root}:{os.defpath}", GIT_CALLS=str(calls))
            result = subprocess.run(["sh", script], cwd=root, env=env, capture_output=True)
            self.assertEqual(calls.read_text().splitlines(), ["pull"])
            self.assertEqual(result.returncode, 23)
