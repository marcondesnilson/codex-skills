"""Render an offline, bounded, navigable view of Graphify's actual graph."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re

ASSETS = Path(__file__).resolve().parent
BUNDLE = ("render.py", "index.html", "style.css", "map.js", "viewer.js")


def bundle_hash():
    digest = hashlib.sha256()
    for name in BUNDLE:
        digest.update(name.encode("utf-8"))
        digest.update((ASSETS / name).read_bytes())
    return digest.hexdigest()


def source_path(value, root):
    path = str(value or "").replace("\\", "/")
    if not path:
        return "", "Sem arquivo"
    prefix = root.as_posix().rstrip("/") + "/"
    if path.startswith(prefix):
        path = path[len(prefix):]
    elif path.startswith("/") or re.match(r"^[A-Za-z]:/", path):
        path = "[externo]/" + PurePosixPath(path).name
    parts = PurePosixPath(path).parts
    if ".." in parts:
        path = "[externo]/" + PurePosixPath(path).name
        parts = PurePosixPath(path).parts
    directory = "/".join(parts[:min(2, len(parts) - 1)]) if len(parts) > 1 else "Raiz"
    return path, directory


def node_kind(raw, path, label):
    if path and label in (path, PurePosixPath(path).name):
        return "Arquivo"
    if raw.get("_callable") is True:
        return "Chamável"
    return str(raw.get("kind") or raw.get("type") or raw.get("file_type") or "Símbolo")


def build_data(graph, labels, root, page_size=24):
    if not isinstance(graph, dict):
        raise ValueError("Grafo Graphify inválido")
    raw_nodes = graph.get("nodes")
    raw_links = graph.get("links", graph.get("edges", []))
    if not isinstance(raw_nodes, list) or not isinstance(raw_links, list):
        raise ValueError("Grafo Graphify inválido")
    nodes, indexes, links = [], {}, []
    degrees = [0] * len(raw_nodes)
    for raw in raw_nodes:
        if not isinstance(raw, dict) or "id" not in raw:
            raise ValueError("Nó Graphify sem identificador")
        key = str(raw["id"])
        if key in indexes:
            raise ValueError("Identificador Graphify duplicado")
        indexes[key] = len(nodes)
        label = str(raw.get("label") or key)
        path, module = source_path(raw.get("source_file"), root)
        community = str(raw.get("community")) if raw.get("community") is not None else "sem-comunidade"
        nodes.append({
            "label": label, "path": path, "line": str(raw.get("source_location") or ""),
            "module": module, "community": community,
            "kind": node_kind(raw, path, label),
        })
    for raw in raw_links:
        if not isinstance(raw, dict):
            continue
        source, target = indexes.get(str(raw.get("source"))), indexes.get(str(raw.get("target")))
        if source is None or target is None:
            continue
        links.append([source, target, str(raw.get("relation") or "relacionado")])
        degrees[source] += 1
        if target != source:
            degrees[target] += 1
    members = {}
    for i, node in enumerate(nodes):
        members.setdefault(node["community"], []).append(i)
    communities = {}
    for cid, indices in members.items():
        hub = min(indices, key=lambda i: (-degrees[i], nodes[i]["label"], i))
        name = labels.get(cid)
        if not isinstance(name, str) or not name.strip() or name == f"Community {cid}":
            name = nodes[hub]["label"] if cid != "sem-comunidade" else "Sem comunidade"
        communities[cid] = name.removesuffix("()")
    return {"nodes": nodes, "links": links, "communities": communities,
            "pageSize": page_size, "directed": graph.get("directed") is True}


def render(graph_path, labels_path, output_path, root, page_size=24):
    graph = json.loads(graph_path.read_text(encoding="utf-8"))
    try:
        labels = json.loads(labels_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        labels = {}
    if not isinstance(labels, dict):
        labels = {}
    data = build_data(graph, labels, root, page_size)
    # JSON is embedded as data, never inserted as markup or executable code.
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"))
    payload = payload.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    template = (ASSETS / "index.html").read_text(encoding="utf-8")
    page = template.replace("/* VIEWER_STYLE */", (ASSETS / "style.css").read_text(encoding="utf-8"))
    page = page.replace("/* MAP_SCRIPT */", (ASSETS / "map.js").read_text(encoding="utf-8"))
    page = page.replace("/* VIEWER_SCRIPT */", (ASSETS / "viewer.js").read_text(encoding="utf-8"))
    page = page.replace("<!-- GRAPH_DATA -->", payload)
    output_path.write_text(page, encoding="utf-8")
