from pathlib import Path
import subprocess
import tempfile
import unittest
from urllib.parse import urlsplit


class SubmoduleCheckoutTest(unittest.TestCase):
    def test_public_checkout_initializes_public_urls(self):
        root = Path(__file__).resolve().parents[1]
        entries = subprocess.check_output(["git", "ls-files", "--stage"], cwd=root)
        gitlinks = [line for line in entries.splitlines() if line.startswith(b"160000 ")]
        self.assertTrue(gitlinks)
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
            subprocess.run(
                ["git", "remote", "add", "origin", "https://example.org/user/PipePipe.git"],
                cwd=repo, check=True,
            )
            (repo / ".gitmodules").write_bytes((root / ".gitmodules").read_bytes())
            subprocess.run(["git", "add", ".gitmodules"], cwd=repo, check=True)
            subprocess.run(["git", "update-index", "--index-info"], cwd=repo,
                           input=b"\n".join(gitlinks) + b"\n", check=True)
            subprocess.run(["git", "submodule", "init"], cwd=repo, check=True, capture_output=True)
            registered = subprocess.check_output(
                ["git", "config", "--local", "--get-regexp", r"^submodule\..*\.url$"],
                cwd=repo, text=True,
            ).splitlines()
            self.assertEqual(len(registered), len(gitlinks))
            for entry in registered:
                key, url = entry.split(" ", 1)
                with self.subTest(submodule=key):
                    self.assertEqual(urlsplit(url).scheme, "https", url)
