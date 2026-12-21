"""Offline tests for cached Graphify visualization and failure handling."""
import importlib.util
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


if __name__ == "__main__":
    unittest.main()
