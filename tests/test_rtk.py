"""Offline tests for RTK guardrails and hook configuration."""
import importlib.util
import json
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hook = load("rtk_hook", "skills/global-doc-agent/scripts/rtk_hook.py")
manager = load("manage_rtk", "scripts/manage-rtk.py")


class RTKTest(unittest.TestCase):
    def test_raw_output_preserved(self):
        for command in (
            "git status --porcelain=v1 -z", "git diff", "git -C repo diff",
            "git diff --binary", "git diff --stat --patch", "git status | head",
            "docker ps --format '{{.ID}}'", "kubectl get pods -ojson",
            "cat app.py", "rg needle .", "rtk bypass git status"
        ):
            with self.subTest(command=command):
                self.assertFalse(hook.eligible(command))
        self.assertTrue(hook.eligible("git status"))
        self.assertTrue(hook.eligible("pytest -q"))

    def test_rewrite_keeps_original_input_and_absolute_path(self):
        with tempfile.TemporaryDirectory(prefix="rtk test ") as temp:
            binary = Path(temp) / "rtk"
            binary.touch()
            data = {"tool_name": "Bash", "tool_input": {"command": "git status", "timeout": 30}}
            native = {"hookSpecificOutput": {"hookEventName": "PreToolUse",
                                            "updatedInput": {"command": "rtk git status"}}}
            with patch.object(hook.subprocess, "run",
                              return_value=subprocess.CompletedProcess([], 0, json.dumps(native), "")):
                result = hook.rewrite(data, "codex", binary)["hookSpecificOutput"]["updatedInput"]
                self.assertEqual(result["timeout"], 30)
                self.assertEqual(shlex.split(result["command"]), [str(binary), "git", "status"])

    def test_install_remove_preserves_documentation_and_external_hooks(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            dest = root / "skills"
            script = dest / "global-doc-agent/scripts/rtk_hook.py"
            script.parent.mkdir(parents=True)
            script.touch()
            cfg = root / "hooks.json"
            other = {"type": "command", "command": "echo third-party"}
            before = {"hooks": {"SessionStart": [{"hooks": [other]}],
                                "PreToolUse": [{"matcher": "Bash", "hooks": [other]}]}}
            cfg.write_text(json.dumps(before))
            with patch.object(manager, "config_path", return_value=cfg), \
                 patch.object(manager, "prepare", return_value=root / "rtk"):
                manager.manage("install", "codex", dest)
                first = cfg.read_bytes()
                manager.manage("install", "codex", dest)
                self.assertEqual(cfg.read_bytes(), first)
                current = json.loads(first)
                self.assertEqual(current["hooks"]["SessionStart"], before["hooks"]["SessionStart"])
                self.assertEqual(len(current["hooks"]["PreToolUse"]), 2)
                manager.manage("remove", "codex", dest)
                self.assertEqual(json.loads(cfg.read_bytes()), before)
                external = {"type": "command", "command": "rtk hook codex"}
                before["hooks"]["PreToolUse"][0]["hooks"].append(external)
                cfg.write_text(json.dumps(before))
                manager.manage("install", "codex", dest)
                self.assertEqual(json.loads(cfg.read_bytes()), before)


if __name__ == "__main__":
    unittest.main()
