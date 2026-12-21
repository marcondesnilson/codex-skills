"use strict";
const GraphifyMap = (() => {
  const count = value => value.toLocaleString("pt-BR");
  function svg(tag, attrs = {}, content) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, String(value));
    if (content !== undefined) el.textContent = content;
    return el;
  }
  function truncate(text, max) {
    const chars = Array.from(String(text));
    return chars.length > max ? chars.slice(0, max - 1).join("") + "…" : chars.join("");
  }
  function drawMap({ map, note, entries, indices, links, mode, itemKey, selected, inspect }) {
    map.replaceChildren();
    const cols = 4;
    const rows = Math.max(1, Math.ceil(entries.length / cols));
    const cellW = 218, cellH = 90, w = cols * cellW, h = rows * cellH + 16;
    map.setAttribute("viewBox", "0 0 " + w + " " + h);
    if (!entries.length) {
      map.append(svg("text", { x: w / 2, y: h / 2, "text-anchor": "middle", fill: "currentColor", "font-size": 12 }, "Nenhum item encontrado"));
      note.textContent = "Altere a pesquisa ou limpe os filtros.";
      return;
    }
    const locations = new Map();
    entries.forEach((entry, i) => locations.set(entry.key, {
      x: (i % cols) * cellW + 10, y: Math.floor(i / cols) * cellH + 14,
    }));
    const allowed = new Set(indices);
    const connectionMap = new Map();
    let relationCount = 0;
    for (const [a, b] of links) {
      if (!allowed.has(a) || !allowed.has(b)) continue;
      let x = itemKey(a), y = itemKey(b);
      if (x === y || !locations.has(x) || !locations.has(y)) continue;
      if (x > y) [x, y] = [y, x];
      const key = JSON.stringify([x, y]);
      const existing = connectionMap.get(key) || { x, y, count: 0 };
      existing.count += 1;
      relationCount++;
      connectionMap.set(key, existing);
    }
    const connections = [...connectionMap.values()].sort((a, b) => b.count - a.count);
    const shown = connections.slice(0, 100);
    for (const edge of shown) {
      const a = locations.get(edge.x), b = locations.get(edge.y);
      const line = svg("line", {
        x1: a.x + 96, y1: a.y + 28, x2: b.x + 96, y2: b.y + 28,
        "class": "graph-edge", "stroke-width": 1 + Math.min(3, Math.log2(edge.count)),
      });
      line.append(svg("title", {}, count(edge.count) + " relação(ões)"));
      map.append(line);
    }
    for (const entry of entries) {
      const pos = locations.get(entry.key);
      const group = svg("g", {
        transform: "translate(" + pos.x + " " + pos.y + ")",
        class: "graph-node" + (selected(entry) ? " selected" : ""),
        role: "button", tabindex: 0, "aria-label": entry.label + " — " + entry.subtitle,
      });
      group.append(svg("title", {}, entry.label + "\n" + entry.subtitle));
      group.append(svg("rect", { x: 0, y: 0, width: 198, height: 58, rx: 9 }));
      group.append(svg("circle", { cx: 13, cy: 16, r: 4, fill: entry.mark }));
      group.append(svg("text", { x: 23, y: 20 }, truncate(entry.label, 24)));
      group.append(svg("text", { x: 11, y: 36, class: "node-caption" }, truncate(entry.subtitle, 31)));
      const stats = mode === "symbols" ? count(entry.degree) + " relações" : count(entry.members.length) + " nós";
      group.append(svg("text", { x: 11, y: 50, class: "node-caption" }, stats));
      const open = () => inspect(entry);
      group.addEventListener("click", open);
      group.addEventListener("keydown", event => {
        if (event.key === "Enter" || event.key === " ") { event.preventDefault(); open(); }
      });
      map.append(group);
    }
    note.textContent = count(entries.length) + " itens nesta página · " + count(relationCount) +
      " relações entre eles em " + count(connections.length) + " conexões" +
      (shown.length < connections.length ? " (100 mais fortes desenhadas)" : "") +
      ". As relações fora da página aparecem ao inspecionar os símbolos.";
  }

  return { drawMap };
})();
