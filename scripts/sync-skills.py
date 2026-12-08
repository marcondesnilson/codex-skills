#!/usr/bin/env python3
"""Sync complete agent skill directories (Codex or Claude Code) from the canonical Git repository.

Default mode is dry-run. --apply writes only managed/unmodified files and never
deletes local files. Existing unmanaged differences are reported as conflicts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

SOURCE = "https://github.com/marcondesnilson/skills.git"
STATE_NAME = ".codex-skills-sync.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def is_python_cache(path):
    return "__pycache__" in path.parts or path.suffix.lower() in {".pyc", ".pyo"}


def load_state(path):
    if not path.exists():
        return {"files": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data.get("files"), dict):
        raise ValueError("Invalid state manifest")
    return data


def write_atomic(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as staging:
        staging.write(data)
        staging_name = staging.name
    os.replace(staging_name, target)


def has_symlink_parent(target, dest):
    return any(p.is_symlink() for p in target.parents if p != dest and dest in p.parents)


def sync_file(origin, key, target, dest, prior, updated, apply):
    """Synchronize one file and return its outcome: add, update, same or conflict."""
    if has_symlink_parent(target, dest):
        print("CONFLICT symlink parent:", key)
        return "conflict"
    if target.is_symlink() or (target.exists() and not target.is_file()):
        print("CONFLICT non-regular target:", key)
        return "conflict"
    upstream = digest(origin)
    current = digest(target) if target.exists() else None
    if current == upstream:
        if apply:
            updated[key] = upstream
        return "same"
    if current is not None and current != prior.get(key):
        print("CONFLICT local modification/unmanaged file:", key)
        return "conflict"
    operation = "update" if current is not None else "add"
    print(operation.upper(), key)
    if apply:
        write_atomic(target, origin.read_bytes())
        updated[key] = upstream
    return operation


def distributable_files(skills):
    for skill in sorted(skills.iterdir()):
        if not skill.is_dir() or skill.is_symlink() or not (skill / "SKILL.md").is_file():
            continue
        for origin in sorted(skill.rglob("*")):
            if not origin.is_file() or origin.is_symlink() or ".git" in origin.parts:
                continue
            relative = origin.relative_to(skills)
            if not is_python_cache(relative):
                yield origin, relative


def sync_skills(skills, dest, apply):
    state_path = dest / STATE_NAME
    prior = load_state(state_path)["files"]
    updated = dict(prior)
    counts = {"add": 0, "update": 0, "same": 0, "conflict": 0}
    for origin, relative in distributable_files(skills):
        outcome = sync_file(origin, relative.as_posix(), dest / relative, dest, prior, updated, apply)
        counts[outcome] += 1
    if apply:
        manifest = json.dumps({"files": updated}, indent=2, sort_keys=True) + "\n"
        write_atomic(state_path, manifest.encode("utf-8"))
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destination", required=True, type=Path,
                        help="Directory containing installed skill folders "
                             "(e.g. ~/.agents/skills for Codex or ~/.claude/skills for Claude Code)")
    parser.add_argument("--ref", default="main", help="Source branch or tag (default: main)")
    parser.add_argument("--apply", action="store_true", help="Apply safe changes; default is dry-run")
    parser.add_argument("--source", type=Path, help="Existing trusted local skills checkout (offline)")
    args = parser.parse_args()
    dest = args.destination.expanduser().resolve()
    if dest.is_symlink():
        parser.error("Destination must not be a symlink")
    if args.apply:
        dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="skills-sync-") as tmp:
        if args.source:
            source = args.source.expanduser().resolve()
        else:
            source = Path(tmp) / "source"
            subprocess.run(["git", "clone", "--quiet", "--depth", "1",
                            "--branch", args.ref, SOURCE, str(source)], check=True)
        skills = source / "skills"
        if not skills.is_dir():
            parser.error("Source does not contain skills/")
        counts = sync_skills(skills, dest, args.apply)
    print("Summary:", ", ".join(f"{k}={v}" for k, v in counts.items()))
    print("Mode:", "applied" if args.apply else "dry-run")
    return 2 if counts["conflict"] else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"Sync failed: {error}", file=sys.stderr)
        sys.exit(1)
