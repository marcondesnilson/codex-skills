"use strict";
(() => {
  const $ = id => document.getElementById(id);
  const graph = JSON.parse($("graph-data").textContent);
  const { nodes, links, communities } = graph;
  const count = value => value.toLocaleString("pt-BR");
  const state = { mode: "modules", community: null, page: 0, selected: null };
  const adj = nodes.map(() => []);
  links.forEach(([a, b, relation]) => {
    adj[a].push({ node: b, relation, direction: "saída" });
    if (a !== b) adj[b].push({ node: a, relation, direction: "entrada" });
  });
  const map = $("map");
  const modes = { modules: "módulos", communities: "comunidades", symbols: "símbolos" };
  const palette = ["#5275ce","#299b8b","#a36ac3","#dc8e40","#cf647f","#4c8ab0","#7b9d43","#9b7e68"];
  const pageSize = Math.max(1, Math.min(24, Number(graph.pageSize) || 24));

  function element(tag, text, className) {
    const el = document.createElement(tag);
    if (text !== undefined) el.textContent = text;
    if (className) el.className = className;
    return el;
  }
  function button(label, handler, cls) {
    const el = element("button", label, cls);
    el.type = "button";
    el.addEventListener("click", handler);
    return el;
  }
  function color(key) {
    let hash = 0;
    for (const ch of String(key)) hash = (Math.imul(31, hash) + ch.charCodeAt(0)) | 0;
    return palette[(hash >>> 0) % palette.length];
  }
  function normalize(value) {
    return String(value).normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("pt-BR");
  }
  const terms = nodes.map(n => normalize([n.label, n.path, n.kind, n.module, communities[n.community], n.community].join(" ")));
  const moduleNames = [...new Set(nodes.map(n => n.module))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  const kinds = [...new Set(nodes.map(n => n.kind))].sort((a, b) => a.localeCompare(b, "pt-BR"));
  for (const [id, names] of [["module", moduleNames], ["kind", kinds]]) {
    names.forEach(name => {
      const opt = element("option", name);
      opt.value = name;
      $(id).append(opt);
    });
  }
  [
    ["Símbolos e arquivos", nodes.length],
    ["Relações", links.length],
    ["Comunidades", Object.keys(communities).length],
    ["Módulos por caminho", moduleNames.length],
  ].forEach(([label, value]) => {
    const stat = element("div", undefined, "stat");
    stat.append(element("strong", count(value)), element("span", label));
    $("stats").append(stat);
  });

  function itemKey(i) {
    const n = nodes[i];
    return state.mode === "modules" ? n.module : state.mode === "communities" ? n.community : String(i);
  }
  function summarize(indices) {
    const groups = new Map();
    for (const i of indices) {
      const key = itemKey(i);
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(i);
    }
    const entries = [...groups].map(([key, members]) => {
      const lead = nodes[members[0]];
      const modules = new Map();
      const files = new Set();
      let degree = 0;
      for (const index of members) {
        const n = nodes[index];
        modules.set(n.module, (modules.get(n.module) || 0) + 1);
        if (n.path) files.add(n.path);
        degree += adj[index].length;
      }
      const common = [...modules].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))[0]?.[0] || "";
      return {
        key, members, files: files.size, moduleCount: modules.size, degree,
        label: state.mode === "modules" ? key : state.mode === "communities" ? (communities[key] || key) : lead.label,
        subtitle: state.mode === "modules" ? count(files.size) + " arquivo(s)" :
          state.mode === "communities" ? (key === "sem-comunidade" ? "Sem agrupamento" : "C" + key) + " · " + common : (lead.path || lead.kind) + (lead.line ? ":" + lead.line : ""),
        mark: color(state.mode === "symbols" ? lead.community : key),
      };
    });
    return entries.sort((a, b) => state.mode === "symbols" ?
      b.degree - a.degree || a.label.localeCompare(b.label) :
      b.members.length - a.members.length || a.label.localeCompare(b.label) || a.key.localeCompare(b.key));
  }
  function matches() {
    const query = normalize($("search").value).trim().split(/\s+/).filter(Boolean);
    const module = $("module").value, kind = $("kind").value;
    const result = [];
    for (let i = 0; i < nodes.length; i++) {
      const node = nodes[i];
      if (module && node.module !== module || kind && node.kind !== kind) continue;
      if (state.community !== null && node.community !== state.community) continue;
      if (query.some(q => !terms[i].includes(q))) continue;
      result.push(i);
    }
    return result;
  }
  function selected(entry) {
    return state.selected?.mode === state.mode && state.selected?.key === entry.key;
  }

  function details(title, pairs) {
    const host = $("detail");
    host.replaceChildren(element("h3", title));
    const dl = element("dl");
    for (const [key, value] of pairs) {
      dl.append(element("dt", key), element("dd", String(value)));
    }
    host.append(dl);
    return host;
  }
  function detailSection(host, title) {
    const section = element("section", undefined, "detail-section");
    section.append(element("h4", title));
    const list = element("div", undefined, "detail-list");
    section.append(list);
    host.append(section);
    return list;
  }
  function symbolButton(index, subtitle) {
    const n = nodes[index];
    const control = button("", () => inspectSymbol(index));
    control.append(element("span", n.label), element("small", subtitle || n.path || n.kind));
    return control;
  }
  function pagedDetails(list, items, makeItem) {
    let offset = 0;
    function append() {
      list.querySelector(".more")?.remove();
      const next = items.slice(offset, offset + 20);
      next.forEach(item => list.append(makeItem(item)));
      offset += next.length;
      if (offset < items.length) {
        list.append(button("Mostrar mais (" + count(items.length - offset) + ")", append, "more"));
      }
    }
    if (items.length) append();
    else list.append(element("p", "Nenhum vínculo encontrado."));
  }
  function inspectSymbol(index) {
    const node = nodes[index];
    state.selected = { mode: "symbols", key: String(index), index };
    const host = details(node.label, [
      ["Tipo", node.kind], ["Arquivo", node.path || "Não informado"],
      ["Localização", node.line || "Não informada"], ["Módulo", node.module],
      ["Comunidade", (communities[node.community] || node.community) + (node.community === "sem-comunidade" ? "" : " · C" + node.community)],
      ["Relações", count(adj[index].length)],
    ]);
    host.append(button("Explorar a comunidade", () => drill("communities", node.community), "primary"));
    const neighbors = detailSection(host, "Relações do símbolo (" + count(adj[index].length) + ")");
    const ordered = adj[index].slice().sort((a, b) => nodes[a.node].label.localeCompare(nodes[b.node].label));
    pagedDetails(neighbors, ordered, edge => symbolButton(edge.node,
      (graph.directed ? edge.direction + " · " : "") + edge.relation + " · " + (nodes[edge.node].path || nodes[edge.node].kind)));
    updateSelection();
  }
  function inspect(entry) {
    if (state.mode === "symbols") return inspectSymbol(entry.members[0]);
    state.selected = { mode: state.mode, key: entry.key };
    const host = details(entry.label, [
      ["Nível", state.mode === "modules" ? "Módulo por caminho" : "Comunidade Graphify"],
      ["Referência", entry.subtitle], ["Nós no filtro", count(entry.members.length)],
      ["Arquivos", count(entry.files)], ["Módulos", count(entry.moduleCount)],
    ]);
    host.append(button(state.mode === "modules" ? "Explorar comunidades" : "Explorar símbolos",
      () => drill(state.mode, entry.key), "primary"));
    const memberList = detailSection(host, "Símbolos e arquivos (" + count(entry.members.length) + ")");
    const ordered = entry.members.slice().sort((a, b) => adj[b].length - adj[a].length || nodes[a].label.localeCompare(nodes[b].label));
    pagedDetails(memberList, ordered, index => symbolButton(index));
    updateSelection();
  }
  function updateSelection() {
    document.querySelectorAll("[data-entry-mode]").forEach(el => {
      el.classList.toggle("selected", state.selected?.mode === el.dataset.entryMode && state.selected?.key === el.dataset.entryKey);
    });
    map.querySelectorAll("g.graph-node").forEach(el => {
      el.classList.toggle("selected", state.selected?.mode === state.mode && state.selected?.key === el.getAttribute("data-key"));
    });
  }
  function clearDetails() {
    state.selected = null;
    $("detail").replaceChildren(element("p", "Selecione um módulo, comunidade ou símbolo para ver arquivos, membros e relações reais do código."));
    updateSelection();
  }
  function drill(mode, key) {
    $("search").value = "";
    $("kind").value = "";
    if (mode === "modules") {
      $("module").value = key;
      state.community = null;
      state.mode = "communities";
    } else {
      state.community = key;
      state.mode = "symbols";
      $("module").value = "";
    }
    state.page = 0;
    clearDetails();
    render();
  }

  function render() {
    const indices = matches(), all = summarize(indices);
    const pages = Math.max(1, Math.ceil(all.length / pageSize));
    state.page = Math.min(state.page, pages - 1);
    const entries = all.slice(state.page * pageSize, (state.page + 1) * pageSize);
    let scope = count(all.length) + " " + modes[state.mode] + " · " + count(indices.length) + " nós no filtro";
    if (state.community !== null) scope += " · " + (communities[state.community] || state.community);
    $("scope").textContent = scope;
    document.querySelectorAll("[data-mode]").forEach(el => el.setAttribute("aria-pressed", String(el.dataset.mode === state.mode)));
    $("prev").disabled = state.page === 0;
    $("next").disabled = state.page >= pages - 1;
    $("page-label").textContent = "Página " + count(state.page + 1) + " de " + count(pages);
    GraphifyMap.drawMap({ map, note: $("map-note"), entries, indices, links, mode: state.mode,
      itemKey, selected, inspect });
    map.querySelectorAll("g.graph-node").forEach((el, i) => el.setAttribute("data-key", entries[i].key));
    const list = $("items");
    list.replaceChildren();
    if (!entries.length) list.append(element("p", "Nenhum resultado.", "empty"));
    for (const entry of entries) {
      const row = button("", () => inspect(entry), "item");
      row.dataset.entryMode = state.mode;
      row.dataset.entryKey = entry.key;
      const dot = element("span", undefined, "dot");
      dot.style.backgroundColor = entry.mark;
      const text = element("span", undefined, "item-text");
      const name = element("strong", entry.label);
      name.title = entry.label;
      const sub = element("small", entry.subtitle);
      sub.title = entry.subtitle;
      text.append(name, sub);
      row.append(dot, text, element("span", count(state.mode === "symbols" ? entry.degree : entry.members.length), "count"));
      list.append(row);
    }
    updateSelection();
  }
  function changed() {
    state.page = 0;
    clearDetails();
    render();
  }
  let timer;
  $("search").addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(changed, 110);
  });
  $("module").addEventListener("change", () => { state.community = null; changed(); });
  $("kind").addEventListener("change", changed);
  $("reset").addEventListener("click", () => {
    $("search").value = $("module").value = $("kind").value = "";
    state.community = null;
    changed();
  });
  document.querySelectorAll("[data-mode]").forEach(el => el.addEventListener("click", () => {
    state.mode = el.dataset.mode;
    state.community = null;
    changed();
  }));
  $("prev").addEventListener("click", () => { if (state.page) { state.page--; render(); } });
  $("next").addEventListener("click", () => { state.page++; render(); });
  $("clear-detail").addEventListener("click", clearDetails);
  $("theme").addEventListener("change", event => {
    if (event.target.value === "system") delete document.documentElement.dataset.theme;
    else document.documentElement.dataset.theme = event.target.value;
  });
  clearDetails();
  render();
})();
