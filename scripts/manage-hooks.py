"""Manage only the documentation commands owned by this installation."""
import argparse
import json
import os
from pathlib import Path
import shlex
import tempfile

EVENTS = ("SessionStart", "UserPromptSubmit", "Stop")


def atomic(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    os.replace(tmp.name, path)


def manage(action, agent, dest):
    codex = agent == "codex"
    base = os.environ.get("CODEX_HOME" if codex else "CLAUDE_CONFIG_DIR")
    config = Path(base or Path.home() / ("." + agent)).expanduser().resolve()
    path = config / ("hooks.json" if codex else "settings.json")
    if path.is_symlink():
        raise ValueError(f"Configuração simbólica preservada: {path}")
    script = dest.expanduser().resolve() / "global-doc-agent/scripts/documentation_hook.py"
    command = shlex.join(["python3", "-I", str(script)])
    handler = {"type": "command", "command": command, "timeout": 10}
    if action == "install" and not script.is_file():
        raise ValueError(f"Sincronize primeiro: {script}")
    raw = path.read_bytes() if path.exists() else None
    data = json.loads(raw) if raw is not None else {}
    original = json.dumps(data)
    if action == "remove" and not data.get("hooks"):
        return
    hooks = data.setdefault("hooks", {})
    for event in EVENTS:
        groups = hooks.get(event, [])
        kept = []
        hits = 0
        for group in groups:
            others = []
            for item in group["hooks"]:
                if item.get("type") == "command" and item.get("command") == command:
                    hits += 1
                else:
                    others.append(item)
            if others or not group["hooks"]:
                kept.append(dict(group, hooks=others))
        if action == "status":
            print(agent, event, "registros:", hits, "script:", script.is_file())
            continue
        if action == "install":
            kept.append({"hooks": [handler]})
        if kept:
            hooks[event] = kept
        elif hits:
            del hooks[event]
    if action == "status":
        return
    if not hooks and action == "remove":
        data.pop("hooks", None)
    if json.dumps(data) == original or (action == "remove" and not raw):
        print(agent, "sem mudanças")
        return
    if raw is not None:
        with tempfile.NamedTemporaryFile(dir=config, prefix=path.name + ".bak-",
                                         delete=False) as backup:
            backup.write(raw)
            print("Backup:", backup.name)
    if (path.read_bytes() if path.exists() else None) != raw:
        raise ValueError("Configuração alterada durante a operação. Tente novamente.")
    atomic(path, (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode())
    print(agent, action, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["install", "remove", "status"])
    parser.add_argument("agent", choices=["codex", "claude"])
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    try:
        manage(args.action, args.agent, args.dest)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.error(str(exc))
