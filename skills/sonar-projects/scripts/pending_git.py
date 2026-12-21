"""Inventory local pending Git paths; does not read file contents or alter the index."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys


def git(cwd, *args, check=True):
    result = subprocess.run(
        ["git", "--no-optional-locks", "--literal-pathspecs", "-c", "core.fsmonitor=false",
         "-C", str(cwd), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        check=check, timeout=30)
    return result.stdout if result.returncode == 0 else None


def text(raw):
    return os.fsdecode(raw).rstrip("\n") if raw else None


def inventory(project):
    scope = project.expanduser().resolve(strict=True)
    if not scope.is_dir():
        raise ValueError("Informe uma pasta")
    root = Path(text(git(scope, "rev-parse", "--show-toplevel"))).resolve()
    relative = scope.relative_to(root).as_posix()
    head = text(git(root, "rev-parse", "--verify", "HEAD", check=False))
    branch = text(git(root, "symbolic-ref", "--short", "-q", "HEAD", check=False))
    output = git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all",
                 "--no-renames", "--", relative)
    entries = []
    for item in output.split(b"\0"):
        if not item:
            continue
        if len(item) < 4 or item[2:3] != b" ":
            raise ValueError("Formato git status inesperado")
        x, y = chr(item[0]), chr(item[1])
        path = os.fsdecode(item[3:])
        entries.append({"path": path, "status": x + y, "index": x, "worktree": y,
                        "untracked": x == y == "?",
                        "conflict": x + y in {"DD", "AU", "UD", "UA", "DU", "AA", "UU"}})
    return {"root": str(root), "scope": relative, "head": head, "branch": branch,
            "pending_count": len(entries), "entries": entries,
            "note": "Renomes apresentados como origem excluída e destino adicionado; "
                    "inspecione Git diff --find-renames quando necessário."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args()
    try:
        print(json.dumps(inventory(args.project), indent=2))
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f"Inventário Git indisponível: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
