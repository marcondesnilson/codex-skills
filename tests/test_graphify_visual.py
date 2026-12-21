"""Offline tests for cached Graphify visualization and failure handling."""
import contextlib
import importlib.util
import io
import os
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "skills/global-doc-agent/scripts/prepare_graphify.py"
spec = importlib.util.spec_from_file_location("prepare_graphify", SCRIPT)
prepare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare)


class GraphifyVisualTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.out = self.root / "docs/graphify-out"
        self.out.mkdir(parents=True)
        self.graph = self.out / "graph.json"
        self.graph.write_text('{"nodes": [{"id": "app"}], "links": []}')
        self.env = dict(prepare.ENV, GRAPHIFY_OUT=str(self.out))

    def fake_renderer(self, *args, **kwargs):
        stage = Path(kwargs["env"]["GRAPHIFY_OUT"])
        self.assertNotEqual(stage, self.out)
        self.assertIn("--no-label", args)
        self.assertEqual(kwargs["env"]["GRAPHIFY_BACKEND"], "none")
        self.assertEqual((stage / "graph.json").read_bytes(), self.graph.read_bytes())
        (stage / "graph.json").write_text("staged graph modification")
        (stage / "GRAPH_REPORT.md").write_text("# Graph report")
        (stage / "graph.html").write_text("<html>graph</html>")

    def render(self, force=False):
        return prepare.render_visual("graphify", self.root, self.out, self.env, force=force)

    def test_generation_reuse_and_changed_graph(self):
        before = self.graph.read_bytes()
        with patch.object(prepare, "run", side_effect=self.fake_renderer) as run:
            self.render()
            self.assertEqual(self.graph.read_bytes(), before)
            self.assertTrue((self.out / "graph.html").is_file())
            self.assertTrue((self.out / "GRAPH_REPORT.md").is_file())
            self.render()
            self.assertEqual(run.call_count, 1)
            self.graph.write_text('{"nodes": [{"id": "app2"}], "links": []}')
            self.render()
            self.assertEqual(run.call_count, 2)
            self.render(force=True)
            self.assertEqual(run.call_count, 3)

    def test_failure_preserves_graph_and_old_html(self):
        with patch.object(prepare, "run", side_effect=self.fake_renderer):
            self.render()
        before = self.graph.read_bytes()
        old = (self.out / "graph.html").read_bytes()
        with patch.object(prepare, "run", side_effect=subprocess.TimeoutExpired("graphify", 1)):
            with self.assertRaises(subprocess.TimeoutExpired):
                self.render(force=True)
        self.assertEqual(self.graph.read_bytes(), before)
        self.assertEqual((self.out / "graph.html").read_bytes(), old)
        self.assertFalse((self.out / ".visual-state.json").exists())
        self.assertFalse(list(self.out.glob(".visual-*")))

    def test_report_only_does_not_claim_html(self):
        def report_only(*args, **kwargs):
            (Path(kwargs["env"]["GRAPHIFY_OUT"]) / "GRAPH_REPORT.md").write_text("# Report")
        with patch.object(prepare, "run", side_effect=report_only):
            with self.assertRaisesRegex(ValueError, "graph.html"):
                self.render()
        self.assertTrue((self.out / "GRAPH_REPORT.md").is_file())
        self.assertFalse((self.out / "graph.html").exists())
        self.assertFalse((self.out / ".visual-state.json").exists())


class GraphifySharingTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.root = self.base / "project"
        self.root.mkdir()
        self.git_env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q")
        self.folder = self.root / "docs"
        self.out = self.folder / "graphify-out"
        self.out.mkdir(parents=True)
        self.ignore = self.folder / ".gitignore"

    def git(self, *args, cwd=None):
        return subprocess.check_output(["git", *args], cwd=cwd or self.root,
                                       env=self.git_env, text=True).strip()

    def populate(self):
        files = [*prepare.SHARED_ARTIFACTS, "manifest.json", ".visual-state.json",
                 ".graphify_root", ".graphify_analysis.json", "unknown.txt",
                 "cache/stat-index.json", ".visual-tmp/graph.html", "nested/graph.json"]
        for name in files:
            path = self.out / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(name, encoding="utf-8")

    def expected_shared(self):
        return {"docs/.gitignore",
                *(f"docs/graphify-out/{name}" for name in prepare.SHARED_ARTIFACTS)}

    def test_fresh_project_and_other_machine_clone(self):
        self.populate()
        prepare.configure_ignore(self.ignore)
        self.assertEqual(set(self.git("ls-files", "--others", "--exclude-standard").splitlines()),
                         self.expected_shared())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")
        self.git("add", ".")
        self.assertEqual(set(self.git("ls-files").splitlines()), self.expected_shared())
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                 "commit", "-qm", "Shared docs")
        clone = self.base / "another-machine"
        self.git("clone", "-q", str(self.root), str(clone), cwd=self.base)
        self.assertEqual(set(self.git("ls-files", cwd=clone).splitlines()), self.expected_shared())
        for name in prepare.SHARED_ARTIFACTS:
            self.assertEqual((clone / "docs/graphify-out" / name).read_text(), name)
        self.assertFalse((clone / "docs/graphify-out/cache").exists())
        self.assertFalse((clone / "docs/graphify-out/.visual-state.json").exists())

    def test_migrate_legacy_ignore_and_preserve_custom_rules(self):
        other = "# configuração do projeto\r\n*.local\r\n/private/".encode("utf-8")
        self.ignore.write_bytes(other.replace(b"*.local\r\n", b"*.local\r\n/graphify-out/\r\n"))
        self.populate()
        prepare.configure_ignore(self.ignore)
        content = self.ignore.read_bytes()
        self.assertTrue(content.endswith(other))
        self.assertNotIn(b"/graphify-out/", content.splitlines())
        self.assertEqual(set(self.git("ls-files", "--others", "--exclude-standard").splitlines()),
                         self.expected_shared())
        before_mtime = self.ignore.stat().st_mtime_ns
        prepare.configure_ignore(self.ignore)
        self.assertEqual(self.ignore.read_bytes(), content)
        self.assertEqual(self.ignore.stat().st_mtime_ns, before_mtime)

    def test_explicit_restriction_remains_and_warning_is_emitted(self):
        self.populate()
        self.ignore.write_text("/graphify-out/graph.html\n", encoding="utf-8")
        prepare.configure_ignore(self.ignore)
        self.assertNotIn("docs/graphify-out/graph.html",
                         self.git("ls-files", "--others", "--exclude-standard").splitlines())
        with contextlib.redirect_stderr(io.StringIO()) as output:
            prepare.report_sharing(self.root, self.out)
        self.assertIn("ainda ignorados", output.getvalue())
        self.assertIn("docs/graphify-out/graph.html", output.getvalue())

    def test_already_tracked_auxiliary_is_not_removed(self):
        self.populate()
        self.git("add", "docs/graphify-out/manifest.json")
        before = self.git("ls-files")
        prepare.configure_ignore(self.ignore)
        self.assertEqual(self.git("ls-files"), before)
        self.assertTrue((self.out / "manifest.json").is_file())

    def test_extraction_automatically_migrates_ignore(self):
        self.ignore.write_text("/graphify-out/\n")
        def fake_graphify(*args, **kwargs):
            stage = Path(kwargs["env"]["GRAPHIFY_OUT"])
            if "extract" in args:
                self.assertIn("docs/graphify-out/**", args)
                self.populate()
            else:
                (stage / "GRAPH_REPORT.md").write_text("# Report")
                (stage / "graph.html").write_text("<html>Graph</html>")
        with patch.object(prepare, "run", side_effect=fake_graphify):
            prepare.extract("graphify", self.root, "docs")
        self.assertEqual(set(self.git("ls-files", "--others", "--exclude-standard").splitlines()),
                         self.expected_shared())
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "")


if __name__ == "__main__":
    unittest.main()
