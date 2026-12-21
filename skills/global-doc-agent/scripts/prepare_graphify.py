"""Prepare shared Graphify skills and versionable code graph artifacts. Run with python3 -I."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

PACKAGE = "graphifyy==0.9.131"
HOME = Path.home()
ENV = dict(os.environ, GRAPHIFY_BACKEND="none", GRAPHIFY_NO_AUTO_REFRESH="1",
           UV_NO_CONFIG="1", PIP_REQUIRE_VIRTUALENV="1")


def run(*args, cwd=HOME, env=ENV, timeout=240):
    subprocess.run(args, check=True, cwd=cwd, env=env, timeout=timeout)


def cli():
    suffix = "graphify.exe" if os.name == "nt" else "graphify"
    found = shutil.which("graphify")
    local = HOME / ".local/bin" / suffix
    if found or local.is_file():
        return Path(found) if found else local
    if shutil.which("uv"):
        dest = Path(subprocess.check_output(
            ["uv", "tool", "dir", "--bin"], cwd=HOME, env=ENV, text=True, timeout=15
        ).strip()) / suffix
        if not dest.exists():
            run("uv", "tool", "install", PACKAGE)
        return dest
    prefix = HOME / ".local/share/global-doc-agent/venv"
    binary = prefix / ("Scripts" if os.name == "nt" else "bin")
    if not (binary / suffix).exists():
        run(sys.executable, "-I", "-m", "venv", prefix)
        python = binary / ("python.exe" if os.name == "nt" else "python")
        run(python, "-I", "-m", "pip", "--isolated", "install", PACKAGE)
    return binary / suffix


def register(exe, platform, config):
    target = config / "skills/graphify"
    if (target / "SKILL.md").is_file():
        return
    if target.exists() or target.is_symlink():
        raise FileExistsError(f"Instalação incompleta preservada em {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        stage = Path(tmp)
        env = dict(ENV, HOME=tmp, USERPROFILE=tmp, CODEX_HOME=str(stage / ".codex"),
                   CLAUDE_CONFIG_DIR=str(stage / ".claude"), XDG_CACHE_HOME=str(stage / ".cache"))
        run(exe, "install", "--platform", platform, cwd=stage, env=env)
        source = stage / ("." + platform) / "skills/graphify"
        if not (source / "SKILL.md").is_file():
            raise FileNotFoundError(source)
        source.rename(target)
        print("Skill instalada em", target)


SHARED_ARTIFACTS = ("graph.json", "GRAPH_REPORT.md", "graph.html")
# Keep the directory traversable by Git; ignore its contents except the shared files.
IGNORE_RULES = (
    "# codex-skills: Graphify - versionar somente os artefatos compartilhados",
    "/graphify-out/*",
    *("!/graphify-out/" + name for name in SHARED_ARTIFACTS),
)


def configure_ignore(ignore):
    """Migrate the exact legacy rule; preserve other project-specific rules."""
    if ignore.is_symlink():
        raise ValueError(f"Destino simbólico preservado: {ignore}")
    data = ignore.read_bytes() if ignore.exists() else b""
    # Byte-level editing keeps existing encoding, comments and line endings.
    newline = b"\r\n" if b"\r\n" in data else b"\n"
    block = newline.join(rule.encode("ascii") for rule in IGNORE_RULES) + newline
    migrated = b"".join(line for line in data.splitlines(keepends=True)
                        if line.rstrip(b"\r\n") != b"/graphify-out/")
    if block not in migrated:
        # Prepend defaults so explicit rules later in this file retain precedence.
        migrated = block + migrated
    if migrated != data:
        ignore.write_bytes(migrated)


def report_sharing(root, out):
    """Warn about remaining explicit Git exclusions or large artifacts; never stage."""
    paths = [out / name for name in SHARED_ARTIFACTS if (out / name).is_file()]
    if not paths:
        return
    for path in paths:
        if path.stat().st_size > 50 * 1024 * 1024:
            print("Artefato Graphify grande (>50 MiB); revisar antes de versionar:",
                  path, file=sys.stderr)
    try:
        result = subprocess.run(
            ["git", "check-ignore", "--no-index", "--",
             *(str(path.relative_to(root)) for path in paths)],
            cwd=root, capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return
    if result.returncode == 0:
        print("Artefatos Graphify ainda ignorados por regras do Git; "
              "preserve exclusões explícitas e revise a política do projeto:\n" +
              result.stdout.rstrip(), file=sys.stderr)


def extract(exe, root, docs, refresh_visual=False):
    folder = root / docs
    out = folder / "graphify-out"
    if any(p.is_symlink() for p in (folder, out, folder / ".gitignore")):
        raise ValueError("Destino simbólico ignorado")
    folder.mkdir(exist_ok=True)
    configure_ignore(folder / ".gitignore")
    env = dict(ENV, GRAPHIFY_OUT=str(out))
    run(exe, "extract", ".", "--code-only", "--exclude", f"{docs}/graphify-out/**",
        cwd=root, env=env, timeout=600)
    if not (out / "graph.json").is_file():
        raise FileNotFoundError(out / "graph.json")
    print("Grafo local:", out / "graph.json")
    try:
        render_visual(exe, root, out, env, force=refresh_visual)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Visualização pendente; grafo JSON preservado:", exc, file=sys.stderr)
        if (out / "graph.html").exists():
            print("A visualização anterior pode estar desatualizada.", file=sys.stderr)
        if refresh_visual:
            raise SystemExit(2)
    finally:
        report_sharing(root, out)


def nonempty(path):
    return path.is_file() and path.stat().st_size > 0


def load_viewer():
    path = Path(__file__).resolve().with_name("graphify_view") / "render.py"
    spec = importlib.util.spec_from_file_location("graphify_view", path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Exportador Graphify indisponível: {path}")
    viewer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(viewer)
    return viewer


def render_visual(exe, root, out, env, force=False):
    """Build generated views in staging; never rewrite the extraction graph."""
    graph = out / "graph.json"
    report = out / "GRAPH_REPORT.md"
    html = out / "graph.html"
    state = out / ".visual-state.json"
    for path in (graph, report, html, state):
        if path.is_symlink():
            raise ValueError(f"Destino simbólico preservado: {path}")
    signature = hashlib.sha256(graph.read_bytes()).hexdigest()
    viewer = load_viewer()
    key = {"schema": 2, "graph_sha256": signature,
           "viewer_sha256": viewer.bundle_hash(),
           "node_limit": env.get("GRAPHIFY_VIZ_NODE_LIMIT", "")}
    try:
        previous = json.loads(state.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        previous = {}
    if not isinstance(previous, dict):
        previous = {}
    if (not force and previous.get("key") == key and nonempty(report)
            and previous.get("html") is True and nonempty(html)):
        print("Visualização já atualizada:", html)
        return

    state.unlink(missing_ok=True)
    try:
        limit = int(env.get("GRAPHIFY_VIZ_NODE_LIMIT", "24"))
    except ValueError:
        limit = 24
    if limit <= 0:
        raise ValueError("GRAPHIFY_VIZ_NODE_LIMIT desabilita a visualização")
    with tempfile.TemporaryDirectory(prefix=".visual-", dir=out) as tmp:
        stage = Path(tmp)
        staged_graph = stage / "graph.json"
        shutil.copyfile(graph, staged_graph)
        # Native report uses local hub labels; no model/API is configured.
        # Our offline viewer progressively renders details rather than dropping
        # all members when the graph exceeds the native HTML node limit.
        run(exe, "cluster-only", ".", "--no-viz", "--graph", str(staged_graph),
            cwd=root, env=dict(env, GRAPHIFY_OUT=str(stage), GRAPHIFY_BACKEND="none"),
            timeout=600)
        staged_report = stage / report.name
        staged_html = stage / html.name
        if not nonempty(staged_report):
            raise ValueError("Graphify não gerou GRAPH_REPORT.md")
        viewer.render(staged_graph, stage / ".graphify_labels.json", staged_html,
                      root, page_size=min(24, limit))
        if not nonempty(staged_html):
            raise ValueError("Exportador não gerou graph.html")
        os.replace(staged_report, report)
        print("Relatório local:", report)
        os.replace(staged_html, html)
        staged_state = stage / state.name
        staged_state.write_text(json.dumps({"key": key, "html": True}) + "\n", encoding="utf-8")
        os.replace(staged_state, state)
        print("Visualização local:", html)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--docs", choices=["docs", "documentation"])
    parser.add_argument("--refresh-visual", action="store_true", help="Regenerate HTML even if the graph is unchanged")
    args = parser.parse_args()
    root = Path.cwd().resolve()
    if root in (HOME, Path(root.anchor)):
        raise ValueError("Execute na raiz do projeto")
    docs = args.docs or ("documentation" if (root / "documentation").is_dir() else "docs")
    # Serialize Codex and Claude preparation on Unix. Closing releases the lock.
    if os.name == "posix":
        import fcntl
        lockdir = HOME / ".cache/global-doc-agent"
        lockdir.mkdir(parents=True, exist_ok=True)
        lock = (lockdir / "prepare.lock").open("a")
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    exe = cli()
    run(exe, "--version")
    print("CLI:", exe, flush=True)
    errors = (OSError, ValueError, subprocess.SubprocessError)
    for platform, key in (("codex", "CODEX_HOME"), ("claude", "CLAUDE_CONFIG_DIR")):
        try:
            register(exe, platform, Path(os.environ.get(key) or HOME / ("." + platform)))
        except errors as exc:
            print("Integração pendente:", platform, exc, file=sys.stderr)
    extract(exe, root, docs, refresh_visual=args.refresh_visual)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print("Graphify indisponível. Usar busca direta:", exc, file=sys.stderr)
        sys.exit(1)
