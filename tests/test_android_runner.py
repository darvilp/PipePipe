import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / ".github/scripts/test-android.sh"


class AndroidRunnerTest(unittest.TestCase):
    def run_emulator(self, *, booted="1", network="none"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            client = root / "PipePipeClient"
            output = client / "app/build/outputs/apk/debug"
            output.mkdir(parents=True)
            (output / "output-metadata.json").write_text('{"applicationId": "example.app"}')

            def stub(path, script):
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("#!/bin/sh\n" + script + "\n")
                path.chmod(0o755)

            for command in ("sudo", "avdmanager", "sleep"):
                stub(root / command, "exit 0")
            stub(root / "emulator/emulator", "exec /bin/sleep 30")
            stub(client / "tools/test-offline-cold-start.sh", 'echo "cold start $1"')
            stub(root / "adb", '''
                case "$*" in
                    "shell getprop sys.boot_completed") echo "$BOOTED" ;;
                    "shell dumpsys connectivity") echo "Active default network: $NETWORK" ;;
                    "shell am instrument "*) echo "OK (10 tests)" ;;
                esac
            ''')
            env = dict(os.environ, PATH=f"{root}:{os.defpath}", ANDROID_HOME=str(root),
                       ANDROID_AVD_HOME=str(root / "avd"), RUNNER_TEMP=str(root),
                       BOOTED=booted, NETWORK=network, USER="test")
            return subprocess.run(["bash", SCRIPT], env=env, cwd=root,
                                  text=True, capture_output=True, timeout=10)

    def test_cold_start_only_runs_after_offline_confirmation(self):
        result = self.run_emulator()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("cold start example.app", result.stdout)

    def test_still_connected_fails_before_cold_start(self):
        result = self.run_emulator(network="100")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("offline", result.stderr)
        self.assertNotIn("cold start", result.stdout)

    def test_boot_timeout_fails_before_cold_start(self):
        result = self.run_emulator(booted="0")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("booting", result.stderr)
        self.assertNotIn("cold start", result.stdout)
