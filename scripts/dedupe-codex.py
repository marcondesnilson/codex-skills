"""Archive duplicate legacy Codex folders only after verifying the active copy."""
import argparse
import os
from pathlib import Path
import tempfile


def snapshot(folder):
    files = {}
    for path in sorted(folder.iterdir()):
        if path.is_symlink():
            raise ValueError(f"link simbólico em {path}")
        if path.is_dir():
            if path.name != "__pycache__":
                files[path.name] = snapshot(path)
        elif not path.is_file():
            raise ValueError(f"arquivo especial em {path}")
        elif path.suffix not in (".pyc", ".pyo"):
            files[path.name] = path.read_bytes()
    return files


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    home = Path.home().resolve()
    active = home / ".agents/skills"
    legacy = home / ".codex/skills"
    archive = home / ".local/state/codex-skills/backups"
    source = Path(__file__).resolve().parents[1] / "skills"
    if Path(os.environ.get("CODEX_HOME") or home / ".codex").resolve() != home / ".codex":
        parser.error("CODEX_HOME personalizado. Confira os destinos manualmente.")
    for root in (active, legacy, archive):
        if root.resolve() != root:
            parser.error(f"Caminho redirecionado: {root}")
    if not active.is_dir():
        parser.error("Execute make update-codex primeiro")
    backup = None
    blocked = False
    count = 0
    for ref in sorted(source.iterdir()):
        keep, old = active / ref.name, legacy / ref.name
        if not (ref / "SKILL.md").is_file() or not (old / "SKILL.md").is_file():
            continue
        try:
            if any(p.is_symlink() for p in (ref, keep, old)):
                raise ValueError("pasta simbólica")
            expected = snapshot(ref)
            if snapshot(keep) != expected:
                raise ValueError("cópia em .agents difere do checkout")
            state = "idêntica" if snapshot(old) == expected else "divergente"
            if args.apply:
                if backup is None:
                    archive.mkdir(parents=True, exist_ok=True)
                    backup = Path(tempfile.mkdtemp(prefix="legacy-", dir=archive))
                    print("Backup:", backup)
                old.rename(backup / ref.name)
            print("Arquivada" if args.apply else "Simulação", old, state)
            count += 1
        except (OSError, ValueError) as exc:
            print("Preservada:", old, exc)
            blocked = True
    print("Total:", count)
    return int(blocked)


if __name__ == "__main__":
    raise SystemExit(main())
