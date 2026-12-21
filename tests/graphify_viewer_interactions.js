// Dependency-free DOM contract smoke test. This is not a real browser/layout test.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

class Element {
  constructor(tag, document) {
    this.tag = tag; this.document = document; this.children = []; this.attributes = {};
    this.dataset = {}; this.events = {}; this.style = {}; this.value = ""; this.disabled = false;
    this._text = ""; this.className = "";
    this.classList = { toggle: (name, on) => {
      const names = new Set(this.className.split(" ").filter(Boolean));
      if (on) names.add(name); else names.delete(name);
      this.className = [...names].join(" ");
    }};
  }
  append(...children) { for (const child of children) { child.parent = this; this.children.push(child); } }
  replaceChildren(...children) { this._text = ""; this.children = []; this.append(...children); }
  set textContent(text) { this._text = String(text); this.children = []; }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(""); }
  setAttribute(name, value) { this.attributes[name] = String(value); if (name === "class") this.className = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  addEventListener(type, fn) { this.events[type] = fn; }
  fire(type) { this.events[type]?.({ target: this, preventDefault() {} }); }
  matches(selector) {
    if (selector === "[data-mode]") return this.dataset.mode !== undefined;
    if (selector === "[data-entry-mode]") return this.dataset.entryMode !== undefined;
    const [tag, cls] = selector.split(".");
    return (!tag || this.tag === tag) && (!cls || this.className.split(" ").includes(cls));
  }
  querySelectorAll(selector) {
    const result = [];
    for (const child of this.children) {
      if (child.matches(selector)) result.push(child);
      result.push(...child.querySelectorAll(selector));
    }
    return result;
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  remove() { this.parent.children = this.parent.children.filter(child => child !== this); }
}
class Document {
  constructor() { this.documentElement = new Element("html", this); this.ids = {}; }
  createElement(tag) { return new Element(tag, this); }
  createElementNS(_ns, tag) { return this.createElement(tag); }
  getElementById(id) { return this.ids[id]; }
  querySelectorAll(selector) { return this.documentElement.querySelectorAll(selector); }
  add(id, tag) {
    const el = this.createElement(tag); this.ids[id] = el; this.documentElement.append(el); return el;
  }
}

const html = fs.readFileSync(process.argv[2], "utf8");
const data = html.match(/<script id="graph-data" type="application\/json">([\s\S]*?)<\/script>/)[1];
const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
assert.equal(scripts.length, 2);
const doc = new Document();
const ids = ["graph-data","stats","theme","map","map-note","module","kind","search","scope",
  "reset","prev","next","page-label","items","detail","clear-detail"];
for (const id of ids) doc.add(id, id === "map" ? "svg" : "div");
doc.ids["graph-data"].textContent = data;
const tabs = {};
for (const mode of ["modules","communities","symbols"]) {
  const item = doc.createElement("button"); item.dataset.mode = mode;
  tabs[mode] = item; doc.documentElement.append(item);
}
const context = vm.createContext({ document:doc, setTimeout:fn=>{fn();return 1;}, clearTimeout(){} });
for (const script of scripts) vm.runInContext(script, context, {timeout:15000});
const el = id => doc.ids[id];
const click = x => x.fire("click");
const mapNodes = () => el("map").querySelectorAll("g.graph-node");
const findButton = (root, text) => {
  const result=root.querySelectorAll("button").find(button=>button.textContent.includes(text));
  assert.ok(result, "Button missing: "+text); return result;
};
assert.match(el("stats").textContent, /6.500/);
assert.match(el("scope").textContent, /módulos/);
assert.equal(mapNodes().length, 24);
assert.ok(el("map").querySelectorAll("line.graph-edge").length <= 100);
click(el("next"));
assert.match(el("page-label").textContent, /Página 2/);
click(el("prev"));
click(mapNodes()[0]);
assert.match(el("detail").textContent, /Símbolos e arquivos/);
click(findButton(el("detail"),"Explorar comunidades"));
assert.match(el("scope").textContent,/comunidades/);
click(el("items").children[0]);
assert.match(el("detail").textContent,/Comunidade Graphify/);
click(findButton(el("detail"),"Explorar símbolos"));
assert.match(el("scope").textContent,/símbolos/);
click(el("items").children[0]);
assert.match(el("detail").textContent,/Relações do símbolo/);
assert.ok(el("detail").querySelectorAll("button").length > 1);
click(el("reset"));
click(tabs.symbols);
el("search").value="Service 6499"; el("search").fire("input");
assert.match(el("scope").textContent,/1 símbolos/);
click(el("items").children[0]);
assert.match(el("detail").textContent,/file6499\.py/);
el("theme").value="dark"; el("theme").fire("change");
assert.equal(doc.documentElement.dataset.theme,"dark");
el("search").value="no such symbol"; el("search").fire("input");
assert.equal(mapNodes().length,0);
assert.match(el("scope").textContent,/0 símbolos/);
console.log("Viewer DOM contract passed: bounded overview, pagination, hierarchy, details, search, empty state, theme");
