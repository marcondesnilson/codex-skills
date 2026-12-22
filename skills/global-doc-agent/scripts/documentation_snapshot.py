"""Bounded, read-only Git and Markdown inventories for the documentation hooks."""
import hashlib
import os
from pathlib import Path
import re
import subprocess
import time

DOCS = ("docs", "documentation")
MARKDOWN = {".md", ".mdx", ".rst"}
SKIP_NOTES = {"archive", "archives", "history", "graphify-out", "node_modules", "vendor"}
MAX_NOTE_BYTES = 2 * 1024 * 1024
ERRORS = (OSError, ValueError, subprocess.SubprocessError)


def check_time(deadline):
    if time.monotonic() >= deadline:
        raise TimeoutError("tempo de inventário esgotado")


def git(root, deadline, *args, allowed=(0,)):
    check_time(deadline)
    result = subprocess.run(
        ["git", "--no-optional-locks", "-c", "core.fsmonitor=false", *args],
        cwd=root, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        timeout=min(3, max(0.05, deadline - time.monotonic())))
    if result.returncode not in allowed:
        raise subprocess.CalledProcessError(result.returncode, args)
    return result.stdout, result.returncode


def repo_root(path, deadline):
    output, rc = git(path, deadline, "rev-parse", "--show-toplevel", allowed=(0, 128))
    return Path(os.fsdecode(output.rstrip(b"\n"))).resolve() if rc == 0 else None


def children(root, deadline):
    """Only immediate repositories and declared, initialized submodules; never scan deps."""
    candidates = []
    for child in root.iterdir():
        check_time(deadline)
        if (not child.name.startswith(".") and child.is_dir() and not child.is_symlink()
                and (child / ".git").exists()):
            candidates.append(child)
    modules = root / ".gitmodules"
    if modules.is_file() and not modules.is_symlink():
        output, _ = git(root, deadline, "config", "--file", str(modules), "--null",
                        "--get-regexp", r"^submodule\..*\.path$", allowed=(0, 1))
        for entry in output.split(b"\0"):
            if b"\n" not in entry:
                continue
            target = root / os.fsdecode(entry.split(b"\n", 1)[1])
            if (target.resolve().is_relative_to(root) and target.resolve() != root
                    and not target.is_symlink() and (target / ".git").exists()):
                candidates.append(target)
    return sorted(set(candidates))


def discover(cwd, deadline):
    """Resolve Git workspace or a directory containing independent Git repositories."""
    scope = repo_root(cwd, deadline) or cwd.resolve()
    if scope in (Path.home().resolve(), Path(scope.anchor)):
        return scope, [], []
    roots, pending, warnings = [], [], []
    if (scope / ".git").exists():
        pending.append(scope)
    else:
        pending.extend(children(scope, deadline))
    seen = set()
    while pending:
        candidate = pending.pop(0).resolve()
        if candidate in seen:
            continue
        seen.add(candidate)
        try:
            check_time(deadline)
            if repo_root(candidate, deadline) != candidate:
                continue
            roots.append(candidate)
            pending.extend(children(candidate, deadline))
        except ERRORS as exc:
            warnings.append(f"{candidate}: {type(exc).__name__}")
    return scope, roots, warnings


def nested_paths(root, roots):
    return [other.relative_to(root).as_posix() for other in roots
            if other != root and other.is_relative_to(root)]


def code_path(root, name, nested):
    parts = Path(name).parts
    if not parts or parts[0] in DOCS or "graphify-out" in parts:
        return False
    if Path(name).suffix.lower() in MARKDOWN:
        return False
    if any(name == child or name.startswith(child + "/") for child in nested):
        return False
    path = root / name
    return not (path.is_dir() and not path.is_symlink())


def code_snapshot(root, roots, deadline):
    nested = nested_paths(root, roots)
    head, rc = git(root, deadline, "rev-parse", "--verify", "HEAD", allowed=(0, 128))
    raw, _ = git(root, deadline, "status", "--porcelain=v1", "--no-renames", "-z",
                 "-uall", "--ignore-submodules=all")
    files = {}
    for entry in raw.split(b"\0"):
        check_time(deadline)
        if not entry:
            continue
        name = os.fsdecode(entry[3:]).rstrip("/")
        if not code_path(root, name, nested):
            continue
        status = os.fsdecode(entry[:2])
        try:
            stat = (root / name).lstat()
            files[name] = [status, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_size]
        except FileNotFoundError:
            files[name] = [status]
    return {"head": head.decode().strip() if rc == 0 else None, "files": files}


def changed_code(root, roots, before, after, deadline):
    """Detect edits, unstaged reversions and committed code, not gitlink-only changes."""
    prior, current = before["files"], after["files"]
    changed = {name for name in set(prior) | set(current) if prior.get(name) != current.get(name)}
    if before["head"] != after["head"] and after["head"]:
        if before["head"]:
            output, _ = git(root, deadline, "diff", "--name-only", "--no-renames", "-z",
                            "--ignore-submodules=all", before["head"], after["head"], "--")
        else:
            output, _ = git(root, deadline, "ls-tree", "-r", "--name-only", "-z", after["head"])
        nested = nested_paths(root, roots)
        changed.update(name for name in map(os.fsdecode, output.split(b"\0"))
                       if name and code_path(root, name, nested))
    latest = 0
    for name in changed:
        try:
            latest = max(latest, (root / name).lstat().st_mtime_ns)
        except FileNotFoundError:
            pass
    return sorted(changed), latest


# Metadata changes or a standalone revision date are not evidence of a body update.
FRONTMATTER = re.compile(r"\A\ufeff?---[^\S\n]*\n.*?\n(?:---|\.\.\.)[^\S\n]*(?:\n|\Z)", re.S)
DATE_LINE = re.compile(
    r"(?im)^[ \t]*(?:[-*>][ \t]*)?(?:\*\*|__)?(?:updated|last updated|last modified|modified|date|"
    r"atualizado(?: em)?|última atualização|ultima atualizacao|data(?: de atualização)?)"
    r"(?:\*\*|__)?[ \t]*:[ \t]*(?:\*\*|__)?[ \t]*(?:\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})"
    r"(?:[T ][\d:.+Z-]+)?[ \t]*(?:\*\*|__)?[ \t]*$"
)


def note_hash(raw):
    body = raw.decode("utf-8-sig", errors="replace").replace("\r\n", "\n")
    body = FRONTMATTER.sub("", body, count=1)
    body = DATE_LINE.sub("", body)
    body = re.sub(r"<!--.*?-->", "", body, flags=re.S)
    normalized = " ".join(body.split())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest() if normalized else None


def document_snapshot(root, deadline):
    """Fingerprint actual Markdown bodies; skip archives, generated outputs, and symlinks."""
    folders, warnings = {}, []
    for name in DOCS:
        check_time(deadline)
        folder = root / name
        if not folder.is_dir() or folder.is_symlink():
            continue
        entry = {"notes": {}, "graph": None, "complete": True}
        folders[name] = entry
        out = folder / "graphify-out"
        graph = out / "graph.json"
        if not out.is_symlink() and not graph.is_symlink() and graph.is_file():
            entry["graph"] = graph.stat().st_mtime_ns
        def walk_error(exc):
            entry["complete"] = False
            warnings.append(f"{name}/: diretório não acessível ({type(exc).__name__})")
        try:
            for directory, dirs, files in os.walk(folder, followlinks=False, onerror=walk_error):
                check_time(deadline)
                base = Path(directory)
                dirs[:] = sorted(d for d in dirs if not d.startswith(".")
                                 and d.lower() not in SKIP_NOTES and not (base / d).is_symlink())
                for file in sorted(files):
                    check_time(deadline)
                    path = base / file
                    if (file.startswith(".") or path.suffix.lower() not in MARKDOWN
                            or path.is_symlink() or not path.is_file()):
                        continue
                    try:
                        with path.open("rb") as stream:
                            raw = stream.read(MAX_NOTE_BYTES + 1)
                        if len(raw) > MAX_NOTE_BYTES:
                            entry["complete"] = False
                            warnings.append(f"{path.relative_to(root)}: nota acima do limite de inventário")
                            continue
                        digest = note_hash(raw)
                        if digest:
                            entry["notes"][path.relative_to(folder).as_posix()] = digest
                    except OSError:
                        entry["complete"] = False
                        warnings.append(f"{path.relative_to(root)}: leitura indisponível")
        except TimeoutError:
            entry["complete"] = False
            warnings.append(f"{name}/: tempo de inventário esgotado")
            break
    return folders, warnings


def content_changed(before, after):
    # A renamed/copied note with unchanged body is not a substantive update.
    previous = set(before.get("notes", {}).values())
    return any(value not in previous for value in after.get("notes", {}).values())
