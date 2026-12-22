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

    def event(self, name, active=False, cwd=None):
        cwd = cwd or self.project
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPT)],
            input=json.dumps(dict(cwd=str(cwd), hook_event_name=name,
                                  session_id="test", stop_hook_active=active)),
            env=dict(os.environ, HOME=str(self.home)), cwd=cwd,
            check=True, capture_output=True, text=True,
        )
        return json.loads(result.stdout or "{}")

    def write(self, relative, content, root=None):
        path = (root or self.project) / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def visual(self, folder="documentation", root=None):
        prefix = f"{folder}/graphify-out"
        graph = '{"nodes": [], "edges": []}'
        self.write(f"{prefix}/graph.json", graph, root)
        self.write(f"{prefix}/GRAPH_REPORT.md", "# Report", root)
        self.write(f"{prefix}/graph.html", "<html>graph</html>", root)
        self.write(f"{prefix}/.visual-state.json", json.dumps({
            "key": {"graph_sha256": hashlib.sha256(graph.encode()).hexdigest()}, "html": True
        }), root)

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
        self.write("documentation/context.md", "# Context")
        self.write("documentation/current-state.md", "# State")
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
        self.write("documentation/index.md", "# Index\nNew behavior")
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


    def commit(self, root, *paths):
        subprocess.run(["git", "-C", str(root), "add", *paths], check=True)
        subprocess.run(["git", "-C", str(root), "-c", "user.name=Test",
                        "-c", "user.email=test@example.invalid", "commit", "-qm", "Test"],
                       check=True)

    def child_repo(self, name="systems-front"):
        root = self.project / name
        root.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", str(root)], check=True)
        self.write("src/app.ts", "export const old = 1;", root)
        self.write("documentation/index.md", "# Legacy design system", root)
        self.commit(root, ".")
        return root

    def test_legacy_notes_and_missing_graph_both_reported(self):
        self.write("docs/index.md", "# Legacy documentation")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new behavior')")
        reason = self.event("Stop")["reason"]
        self.assertIn("sem mudança no conteúdo normativo", reason)
        self.assertIn("Falta graphify-out/graph.json", reason)
        self.assertIn(str(self.project), reason)

    def test_fresh_graph_does_not_prove_markdown_updated(self):
        self.write("documentation/index.md", "# Old content")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.visual()
        reason = self.event("Stop")["reason"]
        self.assertIn("sem mudança no conteúdo normativo", reason)
        self.assertNotIn("Falta graphify", reason)

    def test_metadata_date_and_archive_are_not_updates(self):
        body = "---\ntitle: Test\nupdated: 2026-12-01\n---\n# Design\nAtualizado: 2026-12-01\nOld contract\n"
        self.write("docs/current/design.md", body)
        self.event("UserPromptSubmit")
        self.write("app.py", "print('changed')")
        self.write("docs/current/design.md", body.replace("2026-12-01", "2026-12-22").replace("Old contract", "Old   contract"))
        self.write("docs/archive/history.md", "# Historical changes")
        self.visual("docs")
        reason = self.event("Stop")["reason"]
        self.assertIn("sem mudança no conteúdo normativo", reason)

    def test_renamed_note_is_not_new_content(self):
        self.write("docs/current/old.md", "# Old contract")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('changed')")
        (self.project / "docs/current/old.md").rename(self.project / "docs/current/renamed.md")
        self.visual("docs")
        self.assertIn("sem mudança no conteúdo normativo", self.event("Stop")["reason"])

    def test_updated_markdown_and_graph_in_same_folder(self):
        self.write("documentation/index.md", "# Old")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.write("documentation/index.md", "# New behavior")
        self.visual()
        self.assertEqual(self.event("Stop"), {})

    def test_new_docs_need_memory_basics(self):
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.write("docs/index.md", "# Index")
        self.visual("docs")
        self.assertIn("Nova pasta documental incompleta", self.event("Stop")["reason"])

    def test_root_does_not_mask_child_without_graphify(self):
        child = self.child_repo()
        self.write("documentation/index.md", "# Root docs")
        self.visual()
        self.event("UserPromptSubmit")
        self.write("src/app.ts", "export const next = 2;", child)
        reason = self.event("Stop")["reason"]
        self.assertIn(f"Projeto {child}", reason)
        self.assertIn("Falta graphify-out/graph.json", reason)
        self.assertIn("sem mudança no conteúdo normativo", reason)
        self.assertNotIn(f"Projeto {self.project} (", reason)

    def test_child_already_dirty_then_edited(self):
        child = self.child_repo()
        self.write("src/app.ts", "export const pending = 2;", child)
        self.event("UserPromptSubmit")
        self.write("src/app.ts", "export const pending = 3;", child)
        reason = self.event("Stop", cwd=child)["reason"]
        self.assertIn(f"Projeto {child}", reason)

    def test_independent_children_from_non_git_workspace(self):
        workspace = Path(self.temp.name) / "workspace"
        workspace.mkdir()
        for name in ("api", "front"):
            root = workspace / name
            root.mkdir()
            subprocess.run(["git", "init", "-q", str(root)], check=True)
            self.write("app.py", "print('old')", root)
            self.write("docs/index.md", "# Old", root)
            self.commit(root, ".")
        self.event("UserPromptSubmit", cwd=workspace)
        for name in ("api", "front"):
            self.write("app.py", "print('new')", workspace / name)
        reason = self.event("Stop", cwd=workspace)["reason"]
        for name in ("api", "front"):
            self.assertIn(f"Projeto {workspace / name}", reason)

    def test_child_scope_correctly_updated(self):
        child = self.child_repo()
        self.event("UserPromptSubmit")
        self.write("src/app.ts", "export const next = 2;", child)
        self.write("documentation/index.md", "# New design contract", child)
        self.visual(root=child)
        self.assertEqual(self.event("Stop"), {})

    def test_commit_inside_task_does_not_hide_code_change(self):
        self.write("app.py", "print('old')")
        self.write("docs/index.md", "# Old")
        self.commit(self.project, ".")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.commit(self.project, "app.py")
        reason = self.event("Stop")["reason"]
        self.assertIn("app.py", reason)
        self.assertIn("Falta graphify-out/graph.json", reason)

    def test_documentation_only_commit_not_blocked(self):
        self.write("app.py", "print('old')")
        self.write("docs/index.md", "# Old")
        self.commit(self.project, ".")
        self.event("UserPromptSubmit")
        self.write("docs/index.md", "# New explanation")
        self.commit(self.project, "docs/index.md")
        self.assertEqual(self.event("Stop"), {})

    def test_new_repo_initialized_during_task(self):
        workspace = Path(self.temp.name) / "workspace"
        workspace.mkdir()
        self.event("UserPromptSubmit", cwd=workspace)
        subprocess.run(["git", "init", "-q", str(workspace)], check=True)
        self.write("app.py", "print('new')", workspace)
        self.assertIn("Falta graphify-out/graph.json", self.event("Stop", cwd=workspace)["reason"])

    def test_two_doc_folders_cannot_mask_inconsistency(self):
        self.write("docs/index.md", "# Old")
        self.write("documentation/index.md", "# Current")
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')")
        self.write("documentation/index.md", "# New contract")
        self.visual("docs")
        reason = self.event("Stop")["reason"]
        self.assertIn("docs/: Documentação existente", reason)
        self.assertIn("documentation/: Falta graphify-out/graph.json", reason)

    def test_nested_registered_submodule(self):
        source = Path(self.temp.name) / "source"
        source.mkdir()
        subprocess.run(["git", "init", "-q", str(source)], check=True)
        self.write("app.py", "print('old')", source)
        self.write("docs/index.md", "# Legacy", source)
        self.commit(source, ".")
        subprocess.run(["git", "-C", str(self.project), "-c", "protocol.file.allow=always",
                        "submodule", "add", "-q", str(source), "apps/nested"], check=True)
        self.commit(self.project, ".")
        child = self.project / "apps/nested"
        self.write("app.py", "print('already dirty')", child)
        self.event("UserPromptSubmit")
        self.write("app.py", "print('new')", child)
        reason = self.event("Stop")["reason"]
        self.assertIn(f"Projeto {child}", reason)
        self.assertNotIn(f"Projeto {self.project} (", reason)


if __name__ == "__main__":
    unittest.main()
