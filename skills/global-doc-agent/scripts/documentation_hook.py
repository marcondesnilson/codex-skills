"""Shared documentation policy. No writes in the working tree."""
import hashlib
import json
import os
import shlex
from pathlib import Path
import subprocess
import sys
import tempfile

PREPARE = shlex.join(["python3", "-I", str(Path(__file__).resolve().with_name("prepare_graphify.py"))])
RULE = (
    "Aplique global-doc-agent. Consulte o índice, contexto e estado relevantes em docs/ "
    "ou documentation/, preservando a estrutura existente. Em tarefa de escrita com "
    "mudança de código, inicialize a documentação ausente (index.md, context.md e "
    "current-state.md) ou atualize as notas afetadas e valide os links. "
    "Respeite restrições explícitas. Não altere AGENTS.md ou CLAUDE.md para instalar "
    "esta regra. Em consultas somente leitura não crie arquivos. "
    "Em tarefa com alteração de código e indexação permitida, leia a global-doc-agent e "
    "execute o preparador na raiz de cada projeto afetado, antes da implementação quando útil "
    "e após a última alteração de código: " + PREPARE + " --docs docs. "
    "Substitua docs por documentation se essa for a pasta do projeto. O preparador instala "
    "Graphify ausente e atualiza o grafo local sem API paga. Confirme graphify-out/graph.json "
    "na pasta escolhida. Se a execução falhar ou for vedada, informe o motivo concreto e "
    "continue com busca direta; não presuma que o grafo existe. "
    "Se RTK estiver ativo, use saída integral para evidências críticas, diffs de revisão, "
    "resultados estruturados e diagnóstico de falhas. Use rtk bypass quando necessário; "
    "o caminho do binário pode ser ~/.local/bin/rtk."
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
        folders = [root / name for name in ("docs", "documentation")
                   if (root / name).is_dir()]
        issues = []
        if not any(p.is_file() and p.stat().st_size for folder in folders
                   for p in folder.rglob("*.[mM][dD]")
                   if "graphify-out" not in p.relative_to(folder).parts):
            issues.append("Não encontrei Markdown documental. Inicialize ou atualize as notas pertinentes.")
        if not any((folder / "graphify-out/graph.json").is_file() and
                   (folder / "graphify-out/graph.json").stat().st_size for folder in folders):
            issues.append("Não encontrei graphify-out/graph.json. Execute na raiz do projeto: " +
                          PREPARE + " --docs docs (ou --docs documentation, conforme a pasta existente).")
        if issues:
            print(json.dumps({"decision": "block", "reason":
                "Há mudanças na árvore Git. Confira se são suas e se a tarefa permite escrita e indexação. " +
                " ".join(issues) + " Se a execução já falhou ou foi vedada, informe a causa e conclua com "
                "busca direta. Esta revisão ocorre uma vez por solicitação."}))


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except (OSError, ValueError, KeyError, subprocess.SubprocessError):
        pass  # Outside Git or unavailable snapshot: keep the session usable.
