"""Real Git fixtures for the pending-only inventory."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "pending_git", ROOT / "skills/sonar-projects/scripts/pending_git.py")
pending = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pending)


class PendingGitTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="sonar git ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True)

    def write(self, path, content):
        file = self.root / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(content)
        return file

    def initial(self):
        for path in ("app.py", "delete.py", "rename.py", "sub/a.py", "other/b.py"):
            self.write(path, "initial")
        self.write(".gitignore", "*.ignored\n")
        self.git("add", ".")
        self.git("commit", "-qm", "initial")

    def test_clean_and_local_changes(self):
        self.initial()
        self.assertEqual(pending.inventory(self.root)["pending_count"], 0)
        self.write("app.py", "stage")
        self.git("add", "app.py")
        self.write("app.py", "unstaged")
        self.write("new file.py", "untracked")
        self.write("secret.ignored", "ignore")
        (self.root / "delete.py").unlink()
        self.git("mv", "rename.py", "renamed.py")
        result = pending.inventory(self.root)
        entries = {e["path"]: e for e in result["entries"]}
        self.assertEqual(entries["app.py"]["status"], "MM")
        self.assertEqual(entries["delete.py"]["status"], " D")
        self.assertEqual(entries["rename.py"]["status"], "D ")
        self.assertEqual(entries["renamed.py"]["status"], "A ")
        self.assertTrue(entries["new file.py"]["untracked"])
        self.assertNotIn("secret.ignored", entries)
        self.assertEqual(result["head"], self.git("rev-parse", "HEAD").strip())
        self.assertEqual(result["pending_count"], 5)

    def test_unborn_and_subdirectory_scope(self):
        self.write("sub/new.py", "stage")
        self.git("add", "sub/new.py")
        self.write("sub/new.py", "unstaged")
        self.write("other/new.py", "untracked other")
        result = pending.inventory(self.root / "sub")
        self.assertIsNone(result["head"])
        self.assertEqual(result["scope"], "sub")
        self.assertEqual([e["path"] for e in result["entries"]], ["sub/new.py"])
        self.assertEqual(result["entries"][0]["status"], "AM")

    def test_index_and_worktree_reverted(self):
        self.initial()
        self.write("app.py", "stage")
        self.git("add", "app.py")
        self.write("app.py", "initial")
        result = pending.inventory(self.root)
        self.assertEqual(result["entries"][0]["status"], "MM")
        self.assertEqual(result["pending_count"], 1)


if __name__ == "__main__":
    unittest.main()
