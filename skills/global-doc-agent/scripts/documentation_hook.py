"""Shared documentation policy. No writes in the working tree."""
import hashlib
import importlib.util
import json
import os
import shlex
from pathlib import Path
import subprocess
import sys
import tempfile
import time

PREPARE = shlex.join(["python3", "-I", str(Path(__file__).resolve().with_name("prepare_graphify.py"))])
RULE = (
    "Aplique global-doc-agent. Consulte o índice, contexto e estado relevantes em docs/ "
    "ou documentation/, preservando a estrutura existente. Em tarefa de escrita com "
    "mudança de código, inicialize a documentação ausente (index.md, context.md e "
    "current-state.md) ou reconcilie as notas normativas existentes com o código e valide os links. "
    "Documentação antiga não comprova atualização. Compare conteúdo antes/depois em cada repositório "
    "afetado, inclusive filhos e submódulos. Consulte MOCs, contratos e notas locais; atualize "
    "o conteúdo efetivamente impactado e o estado pertinente. Não altere só datas, metadados, "
    "formatação, históricos ou saídas geradas para satisfazer a verificação. Quando não houver "
    "impacto nas notas, justifique na entrega com fatos do diff e documentos consultados; não invente alterações. "
    "Respeite restrições explícitas. Não altere AGENTS.md ou CLAUDE.md para instalar "
    "esta regra. Em consultas somente leitura não crie arquivos. "
    "Em tarefa com alteração de código ou pedido explícito de inicialização/regularização documental "
    "com escrita e indexação permitidas, leia a global-doc-agent e execute o preparador na raiz "
    "de cada repositório afetado, não apenas na raiz do workspace. Faça isso antes da implementação "
    "quando útil e após a última alteração de código: " + PREPARE + " --docs docs. "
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


def load_snapshot():
    path = Path(__file__).resolve().with_name("documentation_snapshot.py")
    spec = importlib.util.spec_from_file_location("documentation_snapshot", path)
    if spec is None or spec.loader is None:
        raise ValueError("Inventário documental indisponível")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def nonempty(path):
    return not path.is_symlink() and path.is_file() and path.stat().st_size > 0


def graph_digest(path, deadline, inventory):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            inventory.check_time(deadline)
            digest.update(chunk)
    return digest.hexdigest()


def visual_issue(folder, previous, latest, deadline, inventory):
    out = folder / "graphify-out"
    graph = out / "graph.json"
    if folder.is_symlink() or out.is_symlink() or not nonempty(graph):
        return "Falta graphify-out/graph.json."
    if not nonempty(out / "GRAPH_REPORT.md") or not nonempty(out / "graph.html"):
        return "Falta graphify-out/GRAPH_REPORT.md ou graphify-out/graph.html."
    try:
        state_file = out / ".visual-state.json"
        if state_file.is_symlink():
            return "Assinatura visual simbólica não verificada."
        state = json.loads(state_file.read_text(encoding="utf-8"))
        key = state.get("key", {})
        current = state.get("html") is True and key.get("graph_sha256") == graph_digest(
            graph, deadline, inventory)
    except (OSError, ValueError, TypeError, AttributeError):
        current = False
    if not current:
        return "A visualização do Graphify está sem confirmação de atualização."
    if graph.stat().st_mtime_ns == previous:
        return "O grafo existente não foi atualizado durante esta alteração."
    if graph.stat().st_mtime_ns < latest:
        return "O grafo é anterior à última alteração detectada no código."
    return None


def baseline(cwd, deadline, inventory):
    scope, roots, warnings = inventory.discover(cwd, deadline)
    projects = {}
    # Capture Git state for all roots before spending the remaining budget on Markdown.
    for root in roots:
        try:
            code = inventory.code_snapshot(root, roots, deadline)
            projects[str(root)] = {"code": code, "docs": {}, "docs_complete": False}
        except inventory.ERRORS as exc:
            warnings.append(f"{root}: inventário inicial indisponível ({type(exc).__name__})")
    for root in roots:
        if str(root) not in projects:
            continue
        try:
            inventory.check_time(deadline)
            docs, errors = inventory.document_snapshot(root, deadline)
            projects[str(root)].update(docs=docs, docs_complete=not errors)
            warnings.extend(f"{root}: {error}" for error in errors)
        except inventory.ERRORS as exc:
            warnings.append(f"{root}: notas iniciais não verificadas ({type(exc).__name__})")
    return {"schema": 2, "scope": str(scope), "roots": list(map(str, roots)),
            "projects": projects, "warnings": warnings}


def review_project(root, before, after, latest, deadline, inventory):
    previous = before["docs"]
    choices = list(after) or ["docs"]
    issues, results = [], []
    # Markdown and fresh Graphify should belong to the same documentary scope.
    for name in choices:
        current = after.get(name, {})
        old = previous.get(name, {})
        note_issue = None
        if not current.get("notes"):
            note_issue = "Não encontrei Markdown documental atual (fora de archive e graphify-out)."
        elif (not before.get("docs_complete", True) or not current.get("complete", True)
              or not old.get("complete", True)):
            note_issue = "Inventário de Markdown parcial; confira manualmente as notas afetadas."
        elif not previous and not {"index.md", "context.md", "current-state.md"}.issubset(current["notes"]):
            note_issue = ("Nova pasta documental incompleta: inicialize index.md, context.md e current-state.md, "
                          "ou confirme os equivalentes exigidos pela estrutura local e os respectivos links.")
        elif not inventory.content_changed(old, current):
            note_issue = ("Documentação existente sem mudança no conteúdo normativo durante esta tarefa "
                          "(datas, metadados, formatação e relatórios gerados não bastam). "
                          "Reconcilie as notas com o diff ou justifique concretamente a ausência de impacto.")
        graph_issue = visual_issue(root / name, old.get("graph"), latest, deadline, inventory)
        results.append((name, note_issue, graph_issue))
    if any(not note and not graph for _, note, graph in results):
        return []
    for name, note, graph in results:
        if note or graph:
            issues.append(f"{name}/: " + " ".join(x for x in (note, graph) if x))
    if any(graph for _, _, graph in results):
        issues.append("Execute você mesmo na raiz deste projeto, com a pasta documental correta: " +
                      PREPARE + " --docs docs (ou --docs documentation conforme a estrutura). "
                      "Não solicite ao usuário que execute make ou o preparador.")
    return issues


def review(data, deadline, inventory):
    scope = Path(data["scope"])
    try:
        _, roots, warnings = inventory.discover(scope, deadline)
    except inventory.ERRORS as exc:
        roots, warnings = [], [f"{scope}: descoberta final incompleta ({type(exc).__name__})"]
    projects = data["projects"]
    initial_roots = set(data.get("roots", projects))
    root_set = set(roots)
    for name in projects:
        path = Path(name)
        if path.is_dir() and (path / ".git").exists() and path not in root_set:
            roots.append(path)
    groups, affected = [], []
    # Identify every changed repository before reading large documentation/graphs.
    for root in roots:
        try:
            current = inventory.code_snapshot(root, roots, deadline)
            before = projects.get(str(root))
            if before is None:
                if str(root) not in initial_roots and current["files"]:
                    # Newly initialized/discovered repo with pending code: ask for review,
                    # but never attribute a clean clone or uninspected baseline to the task.
                    before = {"code": {"head": current["head"], "files": {}},
                              "docs": {}, "docs_complete": False}
                else:
                    warnings.append(f"{root}: sem inventário inicial; confira manualmente")
                    continue
            changed, latest = inventory.changed_code(root, roots, before["code"], current, deadline)
            if changed:
                affected.append((root, before, changed, latest))
        except inventory.ERRORS as exc:
            warnings.append(f"{root}: revisão Git incompleta ({type(exc).__name__})")
    for root, before, changed, latest in affected:
        short = ", ".join(changed[:5])
        if len(changed) > 5:
            short += f" e mais {len(changed) - 5}"
        try:
            docs, errors = inventory.document_snapshot(root, deadline)
            warnings.extend(f"{root}: {error}" for error in errors)
            issues = review_project(root, before, docs, latest, deadline, inventory)
        except inventory.ERRORS as exc:
            issues = [f"Revisão documental incompleta ({type(exc).__name__}); confira manualmente "
                      "Markdown e os três artefatos Graphify deste projeto."]
        if issues:
            groups.append(f"Projeto {root} (código alterado: {short}): " + " ".join(issues))
    if groups or (affected and warnings):
        return ("Há alterações de código detectadas. Confira se são da tarefa e se a escrita/indexação "
                "é permitida. " + " | ".join(groups + warnings) +
                " Em caso de falha ou restrição real, informe o projeto, o motivo concreto e as "
                "validações alternativas. Se não houver impacto documental, justifique com "
                "evidências; não crie conteúdo artificial. Esta revisão ocorre uma vez por solicitação.")
    return None


def context(event, message):
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": event, "additionalContext": message}}), flush=True)


def main(data):
    event = data["hook_event_name"]
    if event == "SessionStart":
        context(event, RULE)
        return
    if event not in ("UserPromptSubmit", "Stop") or data.get("stop_hook_active"):
        return
    session = data.get("session_id")
    if not session:
        if event == "UserPromptSubmit":
            context(event, RULE)
        return
    # Stable for the task even when the agent changes cwd into a child repository.
    key = hashlib.sha256(repr((str(Path(__file__).resolve()), session)).encode()).hexdigest()
    cache = Path.home() / ".cache/codex-skills/doc-hooks"
    state = cache / key
    deadline = time.monotonic() + 8
    inventory = load_snapshot()
    if event == "UserPromptSubmit":
        message = RULE
        try:
            cache.mkdir(parents=True, exist_ok=True, mode=0o700)
            state.unlink(missing_ok=True)
            initial = baseline(Path(data["cwd"]), deadline, inventory)
            if initial["warnings"]:
                message += " Inventário inicial parcial: " + " | ".join(initial["warnings"][:8])
                message += ". Confira manualmente os escopos não inventariados."
            with tempfile.NamedTemporaryFile(dir=cache, delete=False, mode="w") as tmp:
                json.dump(initial, tmp)
            os.replace(tmp.name, state)
        except inventory.ERRORS as exc:
            message += f" Inventário inicial indisponível ({type(exc).__name__}); faça a conferência direta dos projetos afetados."
        context(event, message)
    elif state.is_file():
        raw = state.read_text()
        state.unlink(missing_ok=True)
        before = json.loads(raw)
        if not isinstance(before, dict) or before.get("schema") != 2:
            return
        reason = review(before, deadline, inventory)
        if reason:
            print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    try:
        main(json.load(sys.stdin))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        pass  # Outside Git or unavailable snapshot: keep the session usable.
