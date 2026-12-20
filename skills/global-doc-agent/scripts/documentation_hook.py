"""Shared documentation policy. No writes in the working tree."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

RULE = (
    "Aplique global-doc-agent. Consulte o índice, contexto e estado relevantes em docs/ "
    "ou documentation/, preservando a estrutura existente. Em tarefa de escrita com "
    "mudança de código, inicialize a documentação ausente (index.md, context.md e "
    "current-state.md) ou atualize as notas afetadas e valide os links. "
    "Respeite restrições explícitas. Não altere AGENTS.md ou CLAUDE.md para instalar "
    "esta regra. Em consultas somente leitura não crie arquivos."
)


def git(cwd, *args):
    return subprocess.check_output(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        cwd=cwd, stderr=subprocess.DEVNULL, timeout=3)


def snapshot(root):
    raw = git(root, "status", "--porcelain=v1", "--no-renames", "-z", "-uall")
    items = []
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        path = root / os.fsdecode(entry[3:])
        if path.suffix.lower() in {".md", ".mdx", ".rst", ".txt"}:
            continue
        try:
            stat = path.lstat()
            items.append((entry, stat.st_mtime_ns, stat.st_size))
        except FileNotFoundError:
            items.append((entry, None))
    return hashlib.sha256(repr(items).encode()).hexdigest()


def main(data):
    event = data["hook_event_name"]
    if event in ("SessionStart", "UserPromptSubmit"):
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": event, "additionalContext": RULE}}), flush=True)
    if event not in ("UserPromptSubmit", "Stop") or data.get("stop_hook_active"):
        return
    cwd = Path(data["cwd"])
    root = Path(os.fsdecode(git(cwd, "rev-parse", "--show-toplevel").rstrip(b"\n")))
    if root == Path.home() or not data.get("session_id"):
        return
    key = hashlib.sha256(repr((str(root), data["session_id"])).encode()).hexdigest()
    cache = Path.home() / ".cache/codex-skills/doc-hooks"
    state = cache / key
    if event == "UserPromptSubmit":
        cache.mkdir(parents=True, exist_ok=True, mode=0o700)
        state.unlink(missing_ok=True)
        digest = snapshot(root)
        with tempfile.NamedTemporaryFile(dir=cache, delete=False, mode="w") as tmp:
            tmp.write(digest)
        os.replace(tmp.name, state)
    elif state.is_file():
        before = state.read_text()
        state.unlink(missing_ok=True)
        if before == snapshot(root):
            return
        for directory in ("docs", "documentation"):
            folder = root / directory
            if folder.is_dir() and any(p.is_file() and p.stat().st_size
                                       for p in folder.rglob("*.[mM][dD]")):
                return
        print(json.dumps({"decision": "block", "reason":
            "Há mudanças na árvore Git e não encontrei Markdown em docs/ ou documentation/. "
            "Confira se são suas e se a tarefa permite documentação. Se aplicável, "
            "inicialize as notas conforme global-doc-agent. Caso contrário, explique a restrição."}))


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass  # Outside Git or unavailable snapshot: keep the session usable.
