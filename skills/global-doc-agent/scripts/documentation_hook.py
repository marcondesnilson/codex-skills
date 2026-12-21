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
    "Graphify ausente e atualiza o grafo local sem API paga. Ele também gera o relatório "
    "GRAPH_REPORT.md e a visualização graph.html em graphify-out. Execute você mesmo durante "
    "a tarefa, sem transferir o comando ou make ao usuário. Confirme graph.json, GRAPH_REPORT.md "
    "e graph.html atualizados na mesma pasta documental e disponíveis para versionamento. "
    "O preparador migra a regra de ignore antiga para compartilhar apenas esses três artefatos; "
    "não versione caches ou arquivos auxiliares. Respeite exclusões explícitas, revise dados internos, "
    "segredos e tamanho antes de incluir o grafo no commit. Não use git add -f nem faça commit/push implicitamente. "
    "Se a execução falhar ou for vedada, informe o motivo concreto e "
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
    latest = 0
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        path = root / os.fsdecode(entry[3:])
        if (path.suffix.lower() in {".md", ".mdx", ".rst", ".txt"}
                or path.relative_to(root).parts[0] in {"docs", "documentation"}):
            continue
        try:
            stat = path.lstat()
            items.append((entry, stat.st_mtime_ns, stat.st_size))
            latest = max(latest, stat.st_mtime_ns)
        except FileNotFoundError:
            items.append((entry, None))
    return hashlib.sha256(repr(items).encode()).hexdigest(), latest


def nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def graph_versions(root):
    versions = {}
    for name in ("docs", "documentation"):
        graph = root / name / "graphify-out/graph.json"
        if nonempty(graph):
            versions[name] = graph.stat().st_mtime_ns
    return versions


def graph_digest(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def visual_issue(folder, previous_versions, latest):
    out = folder / "graphify-out"
    graph = out / "graph.json"
    if not nonempty(graph):
        return "Falta graphify-out/graph.json."
    if not nonempty(out / "GRAPH_REPORT.md") or not nonempty(out / "graph.html"):
        return "Falta graphify-out/GRAPH_REPORT.md ou graphify-out/graph.html."
    try:
        state = json.loads((out / ".visual-state.json").read_text(encoding="utf-8"))
        key = state.get("key", {})
        current = state.get("html") is True and key.get("graph_sha256") == graph_digest(graph)
    except (OSError, ValueError, TypeError, AttributeError):
        current = False
    if not current:
        return "A visualização do Graphify está sem confirmação de atualização."
    if graph.stat().st_mtime_ns == previous_versions.get(folder.name):
        return "O grafo existente não foi atualizado durante esta alteração."
    if graph.stat().st_mtime_ns < latest:
        return "O grafo é anterior à última alteração detectada no código."
    return None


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
        baseline = {"snapshot": snapshot(root)[0], "graphs": graph_versions(root)}
        with tempfile.NamedTemporaryFile(dir=cache, delete=False, mode="w") as tmp:
            json.dump(baseline, tmp)
        os.replace(tmp.name, state)
    elif state.is_file():
        raw = state.read_text()
        state.unlink(missing_ok=True)
        try:
            before = json.loads(raw)
        except ValueError:
            before = {"snapshot": raw, "graphs": {}}
        if not isinstance(before, dict):
            before = {"snapshot": raw, "graphs": {}}
        digest, latest = snapshot(root)
        if before["snapshot"] == digest:
            return
        folders = [root / name for name in ("docs", "documentation")
                   if (root / name).is_dir()]
        issues = []
        if not any(p.is_file() and p.stat().st_size for folder in folders
                   for p in folder.rglob("*.[mM][dD]")
                   if "graphify-out" not in p.relative_to(folder).parts):
            issues.append("Não encontrei Markdown documental. Inicialize ou atualize as notas pertinentes.")
        # Preserve the project's chosen docs folder; require the three artifacts together.
        choices = folders or [root / "docs"]
        results = [(folder, visual_issue(folder, before.get("graphs", {}), latest)) for folder in choices]
        if all(issue for _, issue in results):
            details = " ".join(f"{folder.name}/: {issue}" for folder, issue in results)
            issues.append(details + " Execute você mesmo na raiz do projeto: " +
                          PREPARE + " --docs docs (ou --docs documentation conforme a pasta existente). "
                          "Não solicite ao usuário que execute make ou o preparador.")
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
