import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.script = self.root / "release.sh"
        shutil.copyfile(Path(__file__).resolve().parents[1] / "release.sh", self.script)
        for module in ["PipePipeClient", "PipePipeExtractor"]:
            (self.root / module).mkdir()
            (self.root / module / ".git").touch()

        self.calls = self.root / "calls"
        self.calls.touch()
        for command in ("git", "vim"):
            stub = self.root / command
            stub.write_text(
                '#!/bin/sh\n'
                'printf "%s %s\\n" "${0##*/}" "$*" >> "$CALLS"\n'
                'if [ "$*" = "$FAIL_ON" ]; then exit 23; fi\n'
            )
            stub.chmod(0o755)

    def release(self, *args, fail_on=""):
        env = dict(os.environ, PATH=f"{self.root}:{os.defpath}",
                   CALLS=str(self.calls), FAIL_ON=fail_on)
        result = subprocess.run(["sh", self.script, *args], cwd=self.root, env=env,
                                capture_output=True, text=True)
        return result.returncode, self.calls.read_text().splitlines()

    def test_failed_pull_stops_before_publish(self):
        pull = "-C PipePipeClient pull --ff-only"
        status, calls = self.release(fail_on=pull)
        self.assertEqual(status, 23)
        self.assertEqual(calls, [f"git {pull}"])

    def test_failed_second_pull_does_not_publish_client(self):
        status, calls = self.release(fail_on="-C PipePipeExtractor pull --ff-only")
        self.assertEqual(status, 23)
        self.assertEqual(calls, ["git -C PipePipeClient pull --ff-only",
                                 "git -C PipePipeExtractor pull --ff-only"])

    def test_empty_submodule_does_not_run_git_in_parent(self):
        (self.root / "PipePipeExtractor" / ".git").unlink()
        status, calls = self.release()
        self.assertNotEqual(status, 0)
        self.assertEqual(calls, [])

    def test_failed_commit_does_not_publish_any_repository(self):
        commit = "commit --only -- PipePipeClient PipePipeExtractor"
        status, calls = self.release(fail_on=commit)
        self.assertEqual(status, 23)
        self.assertEqual(calls[-1], f"git {commit}")
        self.assertFalse(any(" push " in call for call in calls))

    def test_release_only_commits_pins_and_requested_changelog(self):
        status, calls = self.release("1111")
        self.assertEqual(status, 0)
        changelog = "fastlane/metadata/android/en-US/changelogs/1111.txt"
        paths = f"PipePipeClient PipePipeExtractor {changelog}"
        self.assertEqual(calls[2:5], [f"vim {changelog}", f"git add -- {paths}",
                                     f"git commit --only -- {paths}"])
        self.assertEqual(len([call for call in calls if " push " in call]), 4)

    def test_invalid_changelog_path_fails_before_pulling(self):
        status, calls = self.release("../outside")
        self.assertNotEqual(status, 0)
        self.assertEqual(calls, [])
