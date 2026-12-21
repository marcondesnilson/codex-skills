"""Offline test of Sonar command dispatch; never calls an agent or server."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("check_sonar", ROOT / "scripts/check-sonar.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class SonarCommandTest(unittest.TestCase):
    def test_codex(self):
        cmd = runner.command("codex", branch="feature/test")
        self.assertEqual(cmd[:4], ["codex", "exec", "--sandbox", "read-only"])
        self.assertIn("sonar-projects", cmd[-1])
        self.assertIn("feature/test", cmd[-1])
        self.assertIn("não execute scanner", cmd[-1])
        self.assertIn("Modo --pending", cmd[-1])

    def test_claude(self):
        cmd = runner.command("claude", pr="123")
        self.assertEqual(cmd[:2], ["claude", "-p"])
        self.assertIn("pull request", cmd[-1])
        self.assertNotIn("--dangerously-skip-permissions", cmd)

    def test_remote_modes(self):
        for mode in ("new-code", "all"):
            for agent in ("codex", "claude"):
                cmd = runner.command(agent, mode=mode)
                self.assertIn("Modo --" + mode, cmd[-1])
                self.assertNotIn("Modo --pending", cmd[-1])

    def test_scope_and_exit(self):
        with tempfile.TemporaryDirectory(prefix="sonar project ") as temp:
            with patch("sys.argv", ["check-sonar.py", "--agent", "claude", "--project", temp]), \
                    patch.object(runner.shutil, "which", return_value="/bin/claude"), \
                    patch.object(runner.subprocess, "run") as run:
                run.return_value.returncode = 7
                self.assertEqual(runner.main(), 7)
                self.assertEqual(run.call_args.kwargs["cwd"], Path(temp).resolve())
                self.assertEqual(run.call_args.args[0][0], "claude")

    def test_branch_and_pr_exclusive(self):
        with patch("sys.argv", ["check-sonar.py", "--project", ".", "--branch", "main", "--pr", "1"]), \
                patch.object(runner.subprocess, "run") as run:
            with self.assertRaises(SystemExit) as raised:
                runner.main()
            self.assertEqual(raised.exception.code, 2)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
