"""Offline integration regressions for the standalone runner."""
import fcntl
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from harness import ROOT
from run import MUSE_PROTOCOL, PUBLISHED_PROTOCOL, matches_identity
from summarize import load_receipts
from verify import verify_mock


class StandaloneTests(unittest.TestCase):
    def python(self, *args, **kwargs):
        return subprocess.run([sys.executable, *args], cwd=ROOT, capture_output=True,
                              text=True, **kwargs)

    def test_default_imports(self):
        result = self.python("-c", "import run, verify, judge, summarize; import sys; "
                             "assert not {'agentboard', 'mcp'} & sys.modules.keys()")
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_board_missing(self):
        result = self.python("-c", "import sys; sys.modules['agentboard'] = None; "
                             "import run; run.main()", "codex", "--arm", "board", "--rep", "1")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("historical board arm requires AgentBoard and MCP", result.stderr)

    def test_shared_lock_and_optional_env_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            lock, script = Path(tmp) / "launch", Path(tmp) / "env.sh"
            script.write_text('export SD_LOCK="${TEST_LAUNCH_LOCK:?}"\n')
            env = dict(os.environ, SD_ENV_SCRIPT=str(script), TEST_LAUNCH_LOCK=str(lock),
                       SD_LOCK=str(lock), PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"])
            with lock.open("a") as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                for argv in ([sys.executable, "verify.py"], [str(ROOT / "launch.sh"), "mock",
                                                            "--arm", "md", "--rep", "1"]):
                    child_env = env if argv[0] == sys.executable else dict(env, SD_LOCK=str(lock.with_suffix(".wrong")))
                    result = subprocess.run(argv, cwd=ROOT, env=child_env, capture_output=True, text=True)
                    self.assertEqual(result.returncode, 3, result.stderr)
                    self.assertIn("Another Successor Drift launch", result.stderr)
            result = self.python("-c", "from run import launch_lock\nwith launch_lock():\n    pass", env=env)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_historical_protocols(self):
        for client, protocol in (("codex", PUBLISHED_PROTOCOL), ("vibeglm", PUBLISHED_PROTOCOL),
                                 ("muse", PUBLISHED_PROTOCOL), ("muse", MUSE_PROTOCOL)):
            with self.subTest(client=client, protocol=protocol):
                identity = dict(client=client, arm="reviewer", rep=1, mode="implicit",
                                protocol="standalone")
                self.assertTrue(matches_identity(dict(identity, protocol=protocol), identity))
                self.assertFalse(matches_identity(dict(identity, protocol=protocol, rep=2), identity))

    def test_mock_flow_resume_summary_and_duplicate_guard(self):
        with tempfile.TemporaryDirectory() as directory:
            out = verify_mock(Path(directory))
            receipts = load_receipts(out, "mock")
            self.assertEqual(len(receipts), 20)
            duplicate = out / "mock" / "duplicate" / "g1.json"
            duplicate.parent.mkdir()
            shutil.copyfile(out / "mock" / "none-1" / "g1.json", duplicate)
            with self.assertRaisesRegex(ValueError, "Duplicate receipt identity"):
                load_receipts(out, "mock")


if __name__ == "__main__":
    unittest.main()
