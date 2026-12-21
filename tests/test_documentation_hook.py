"""Exercise the hook in disposable Git repositories, without agent credentials."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/global-doc-agent/scripts/documentation_hook.py"


class DocumentationHookTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name) / "home"
        self.project = Path(self.temp.name) / "project"
        self.home.mkdir()
        self.project.mkdir()
        subprocess.run(["git", "init", "-q", str(self.project)], check=True)

    def event(self, name, active=False):
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT)],
            input=json.dumps(dict(cwd=str(self.project), hook_event_name=name,
                                  session_id="test", stop_hook_active=active)),
            env=dict(os.environ, HOME=str(self.home)), cwd=self.project,
            check=True, capture_output=True, text=True,
        )
        return json.loads(result.stdout or "{}")

    def write(self, relative, content):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def visual(self, folder="documentation"):
        prefix = f"{folder}/graphify-out"
        graph = '{"nodes": [], "edges": []}'
        self.write(f"{prefix}/graph.json", graph)
        self.write(f"{prefix}/GRAPH_REPORT.md", "# Report")
        self.write(f"{prefix}/graph.html", "<html>graph</html>")
        self.write(f"{prefix}/.visual-state.json", json.dumps({
            "key": {"graph_sha256": hashlib.sha256(graph.encode()).hexdigest()}, "html": True
        }))

    def test_instruction_has_real_preparer_path(self):
        for event in ("SessionStart", "UserPromptSubmit"):
            rule = self.event(event)["hookSpecificOutput"]["additionalContext"]
            self.assertIn(str(SCRIPT.with_name("prepare_graphify.py")), rule)
            self.assertIn("graph.html", rule)
            self.assertIn("disponíveis para versionamento", rule)
            self.assertIn("Não use git add -f", rule)
        self.assertEqual(self.event("Stop"), {})
        self.assertFalse((self.project / "docs").exists())

    def test_new_code_with_docs_but_no_graph_requests_review_once(self):
        self.event("UserPromptSubmit")
        self.write("app.py", "print('hello')")
        self.write("docs/index.md", "# Index")
        review = self.event("Stop")
        self.assertEqual(review["decision"], "block")
        self.assertIn("prepare_graphify.py", review["reason"])
        self.assertEqual(self.event("Stop", True), {})
        self.assertEqual(self.event("Stop"), {})

    def test_existing_graph_and_documentation_pass(self):
        self.event("UserPromptSubmit")
        self.write("app.py", "print('hello')")
        self.write("documentation/index.md", "# Index")
        self.visual()
        self.assertEqual(self.event("Stop"), {})

    def test_existing_graph_without_html_requires_agent_action(self):
        self.write("docs/index.md", "# Index")
        self.write("docs/graphify-out/graph.json", '{"nodes": [], "edges": []}')
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        review = self.event("Stop")
        self.assertEqual(review["decision"], "block")
        self.assertIn("graph.html", review["reason"])
        self.assertIn("Não solicite ao usuário", review["reason"])

    def test_stale_visual_requires_review(self):
        self.write("documentation/index.md", "# Index")
        self.visual()
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.write("documentation/graphify-out/graph.json", '{"nodes": [{"id": "new"}]}')
        self.assertIn("sem confirmação", self.event("Stop")["reason"])

    def test_unchanged_graph_requires_preparation(self):
        self.write("documentation/index.md", "# Index")
        self.visual()
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.assertIn("não foi atualizado", self.event("Stop")["reason"])

    def test_same_graph_content_reprocessed_can_reuse_html(self):
        self.write("documentation/index.md", "# Index")
        self.visual()
        path = self.project / "documentation/graphify-out/graph.json"
        old = path.stat().st_mtime_ns
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        os.utime(path, ns=(old + 1000000000, old + 1000000000))
        self.assertEqual(self.event("Stop"), {})

    def test_graph_generated_before_final_code_edit(self):
        self.write("docs/index.md", "# Index")
        self.event("UserPromptSubmit")
        self.visual("docs")
        graph = self.project / "docs/graphify-out/graph.json"
        self.write("app.py", "print('new')")
        app = self.project / "app.py"
        latest = graph.stat().st_mtime_ns + 1000000000
        os.utime(app, ns=(latest, latest))
        self.assertIn("anterior à última alteração", self.event("Stop")["reason"])

    def test_only_documentation_edit_does_not_force_graph(self):
        self.event("UserPromptSubmit")
        self.write("docs/index.md", "# Index")
        self.write("docs/.gitignore", "/graphify-out/")
        self.assertEqual(self.event("Stop"), {})

    def test_missing_both_reported_together(self):
        self.event("UserPromptSubmit")
        self.write("app.py", "print('hello')")
        review = self.event("Stop")
        self.assertIn("Markdown", review["reason"])
        self.assertIn("graphify-out/graph.json", review["reason"])

    def test_read_only_with_preexisting_code(self):
        self.write("app.py", "print('hello')")
        self.event("UserPromptSubmit")
        self.assertEqual(self.event("Stop"), {})
        self.assertFalse((self.project / "docs").exists())


if __name__ == "__main__":
    unittest.main()
