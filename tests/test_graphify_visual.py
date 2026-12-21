"""Offline tests for cached Graphify visualization and failure handling."""
import contextlib
import importlib.util
import io
import os
import shutil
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
        self.assertIn("--no-viz", args)
        self.assertNotIn("--no-label", args)
        self.assertEqual(kwargs["env"]["GRAPHIFY_BACKEND"], "none")
        self.assertEqual((stage / "graph.json").read_bytes(), self.graph.read_bytes())
        graph = json.loads(self.graph.read_text())
        for node in graph["nodes"]:
            node.update(community=0, label="AppController", source_file="app/Http/AppController.php")
        (stage / "graph.json").write_text(json.dumps(graph))
        (stage / ".graphify_labels.json").write_text('{"0":"AppController"}')
        (stage / "GRAPH_REPORT.md").write_text("# Graph report")

    def render(self, force=False):
        return prepare.render_visual("graphify", self.root, self.out, self.env, force=force)

    def test_generation_reuse_and_changed_graph(self):
        before = self.graph.read_bytes()
        with patch.object(prepare, "run", side_effect=self.fake_renderer) as run:
            self.render()
            self.assertEqual(self.graph.read_bytes(), before)
            self.assertTrue((self.out / "graph.html").is_file())
            self.assertTrue((self.out / "GRAPH_REPORT.md").is_file())
            self.assertIn("AppController", (self.out / "graph.html").read_text())
            self.assertEqual(json.loads((self.out / ".visual-state.json").read_text())["key"]["schema"], 2)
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

    def test_report_without_native_html_builds_offline_view(self):
        def report_only(*args, **kwargs):
            (Path(kwargs["env"]["GRAPHIFY_OUT"]) / "GRAPH_REPORT.md").write_text("# Report")
        with patch.object(prepare, "run", side_effect=report_only):
            self.render()
        self.assertTrue((self.out / "GRAPH_REPORT.md").is_file())
        self.assertIn("graph-data", (self.out / "graph.html").read_text())
        self.assertTrue((self.out / ".visual-state.json").exists())

    def test_invalid_staged_graph_preserves_previous_outputs(self):
        with patch.object(prepare, "run", side_effect=self.fake_renderer):
            self.render()
        previous = [(self.out / name).read_bytes()
                    for name in ("graph.json", "GRAPH_REPORT.md", "graph.html")]
        def invalid_graph(*args, **kwargs):
            stage = Path(kwargs["env"]["GRAPHIFY_OUT"])
            (stage / "GRAPH_REPORT.md").write_text("# New report")
            (stage / "graph.json").write_text("[]")
        with patch.object(prepare, "run", side_effect=invalid_graph):
            with self.assertRaises(ValueError):
                self.render(force=True)
        self.assertEqual(previous, [(self.out / name).read_bytes()
                                   for name in ("graph.json", "GRAPH_REPORT.md", "graph.html")])
        self.assertFalse((self.out / ".visual-state.json").exists())

    def test_old_signature_requires_viewer_migration(self):
        with patch.object(prepare, "run", side_effect=self.fake_renderer) as run:
            self.render()
            state = self.out / ".visual-state.json"
            old = json.loads(state.read_text())
            old["key"]["schema"] = 1
            old["key"].pop("viewer_sha256")
            state.write_text(json.dumps(old))
            self.render()
            self.assertEqual(run.call_count, 2)

    def test_explicitly_disabled_visual_is_not_generated(self):
        self.env["GRAPHIFY_VIZ_NODE_LIMIT"] = "0"
        with patch.object(prepare, "run") as run:
            with self.assertRaisesRegex(ValueError, "desabilita"):
                self.render()
        run.assert_not_called()
        self.assertFalse((self.out / "graph.html").exists())

    def test_large_view_keeps_symbol_data_and_escapes_markup(self):
        viewer = prepare.load_viewer()
        raw = {"nodes": [{"id": i, "label": f"Service {i}", "community": i % 1355,
                          "source_file": f"app/module{i % 30}/file{i}.py", "_callable": True}
                         for i in range(6500)],
               "links": [{"source": i, "target": i + 1, "relation": "calls"} for i in range(6499)]}
        raw["nodes"][0]["label"] = "</script><script>alert(1)</script>"
        raw["nodes"][0]["source_file"] = "/private/home/user/secret.py"
        self.graph.write_text(json.dumps(raw))
        html = self.out / "graph.html"
        viewer.render(self.graph, self.out / "missing-labels.json", html, self.root)
        page = html.read_text()
        self.assertNotIn("</script><script>alert(1)", page)
        self.assertNotIn("/private/home/user/", page)
        embedded = page.split('<script id="graph-data" type="application/json">')[1].split("</script>")[0]
        data = json.loads(embedded)
        self.assertEqual(len(data["nodes"]), 6500)
        self.assertEqual(len(data["links"]), 6499)
        self.assertEqual(len(data["communities"]), 1355)
        self.assertEqual(data["pageSize"], 24)
        self.assertEqual(data["nodes"][0]["label"], raw["nodes"][0]["label"])
        self.assertEqual(data["nodes"][0]["path"], "[externo]/secret.py")
        if shutil.which("node"):
            subprocess.run(["node", str(Path(__file__).with_name("graphify_viewer_interactions.js")),
                            str(html)], check=True)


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
        (self.out / "graph.json").write_text('{"nodes":[{"id":"app","label":"App","community":0}],"links":[]}',
                                               encoding="utf-8")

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
            self.assertEqual((clone / "docs/graphify-out" / name).read_text(),
                             (self.out / name).read_text())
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
