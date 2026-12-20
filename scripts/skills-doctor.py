"""Read-only inventory of duplicate skill names, grouped by agent."""
import hashlib
import os
from pathlib import Path
import re
import sys


def skill_name(path):
    text = path.read_text(encoding="utf-8-sig")
    parts = re.split(r"(?m)^---[ \t]*$", text, maxsplit=2)
    if len(parts) == 3 and not parts[0].strip():
        match = re.search(r"(?m)^name:[ \t]*([^\n#]+)", parts[1])
        if match:
            return match.group(1).strip().strip("'\"")
    return path.parent.name


def inspect(agent, roots):
    groups = {}
    seen = set()
    for root in roots:
        root = root.expanduser().absolute()
        if root in seen or not root.is_dir():
            continue
        seen.add(root)
        for child in sorted(root.iterdir()):
            path = child / "SKILL.md"
            if not path.is_file():
                continue
            groups.setdefault(skill_name(path), []).append(path)
    print(f"{agent} — {len(groups)} nomes encontrados")
    for name, paths in sorted(groups.items()):
        if len(paths) < 2:
            continue
        if len({p.resolve() for p in paths}) == 1:
            status = "mesmo arquivo por caminhos diferentes"
        elif len({hashlib.sha256(p.read_bytes()).digest() for p in paths}) == 1:
            status = "SKILL.md idêntico"
        else:
            status = "SKILL.md divergente"
        print(f"  {name} ({status})")
        for path in paths:
            print(f"    {path}")


if __name__ == "__main__":
    home = Path.home()
    project = Path(sys.argv[1]).expanduser().resolve(strict=True)
    if not project.is_dir():
        sys.exit("PROJECT precisa ser uma pasta")
    scopes = []
    for folder in (project, *project.parents):
        scopes.append(folder)
        if (folder / ".git").exists() or folder == home:
            break
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    inspect("Codex", [Path(sys.argv[2]), home / ".agents/skills", codex / "skills",
                      *(p / ".agents/skills" for p in scopes)])
    inspect("Claude Code", [Path(sys.argv[3]), *(p / ".claude/skills" for p in scopes)])
