// Traceable numbers for report builds.
// Every number printed in a document must be read here, by id, from an 'ok' line of dados/ficha.csv
// ("f:<id>") or from a numeric field of dados/model.json ("m:<dotted.path>"). Each read is logged, and
// gravar() writes the log that scripts/verificador.py re-derives from the sources. The log also stores the
// SHA-256 of model.json, so a document built from an older model run fails verification.
// Labels (fact / third-party projection / calculation / model output) come from the source's 'natureza',
// never from text typed by hand.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const { br } = require("./estilo.js");

// Minimal CSV parser for the ficha (';' separator, '"' quoting, optional BOM)
function parseCSV(txt) {
  txt = txt.replace(/^﻿/, "");
  const rows = []; let row = [], f = "", qt = false;
  for (let i = 0; i < txt.length; i++) {
    const ch = txt[i];
    if (qt) { if (ch === '"') { if (txt[i + 1] === '"') { f += '"'; i++; } else qt = false; } else f += ch; }
    else if (ch === '"') qt = true; else if (ch === ";") { row.push(f); f = ""; }
    else if (ch === "\n") { row.push(f.replace(/\r$/, "")); rows.push(row); row = []; f = ""; } else f += ch;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  const h = rows[0]; const out = {};
  rows.slice(1).forEach((r) => { if (r.length === h.length) { const o = {}; h.forEach((k, i) => (o[k] = r[i])); out[o.id] = o; } });
  return out;
}

// Label shown next to a number, by source nature
const ROTULO = { reportado: "[R]", projecao_terceiro: "[P3]", calculo: "[C]", premissa: "[PP]", modelo: "[M]" };
const LEGENDA = "[R] fato reportado · [P3] projeção de terceiro · [C] cálculo sobre fatos · [PP] premissa própria · [M] resultado do modelo";

function criar(root) {
  const modelRaw = fs.readFileSync(path.join(root, "dados", "model.json"));
  const M = JSON.parse(modelRaw.toString("utf8"));
  const F = parseCSV(fs.readFileSync(path.join(root, "dados", "ficha.csv"), "utf8"));
  const sha = crypto.createHash("sha256").update(modelRaw).digest("hex");
  const LOG = [];
  const IDS = new Set();

  function node(p) {                                  // "a.b.0.c" -> value in model.json
    let x = M; for (const k of p.split(".")) { if (x === undefined || x === null) return undefined; x = x[k]; }
    return x;
  }
  function linha(id) {
    const r = F[id];
    if (!r) throw new Error("id ausente da ficha: " + id);
    if (r.status_conferencia !== "ok") throw new Error(`linha com status '${r.status_conferencia}': ${id}`);
    if (r.valor === "") throw new Error("linha sem valor: " + id);
    IDS.add(id); return r;
  }
  function pai(p) { const i = p.lastIndexOf("."); return i < 0 ? M : node(p.slice(0, i)); }
  function get(p) {
    if (p.startsWith("f:")) return Number(linha(p.slice(2)).valor);
    if (!p.startsWith("m:")) throw new Error("caminho deve começar com f: ou m: — " + p);
    const x = node(p.slice(2));
    if (typeof x !== "number") throw new Error("não numérico no model.json: " + p);
    const par = pai(p.slice(2));
    if (par && Array.isArray(par.ids_ficha)) par.ids_ficha.forEach((i) => { if (F[i]) IDS.add(i); });
    return x;
  }
  // q(): formatted number, logged for the verifier. o.scale (e.g. 100 for %), o.dec, o.abs
  function q(p, o = {}) {
    const scale = o.scale ?? 1, dec = o.dec ?? 1, abs = !!o.abs;
    let x = get(p) * scale; if (abs) x = Math.abs(x);
    const text = br(x, dec);
    LOG.push({ path: p, scale, dec, abs, text });
    return text;
  }
  // rotulo(): label from the source, never typed. Model fields may carry their own 'natureza'
  // ("premissa própria" -> [PP]); otherwise they are model outputs [M].
  function rotulo(p) {
    if (p.startsWith("f:")) return ROTULO[linha(p.slice(2)).natureza] || "[?]";
    const par = pai(p.slice(2)); const nat = par && typeof par.natureza === "string" ? par.natureza : "";
    if (/premissa/i.test(nat)) return ROTULO.premissa;
    if (/terceiro/i.test(nat)) return ROTULO.projecao_terceiro;
    // a model field that copies a ficha fact or calculation takes the label of its single ficha line (the ficha is the
    // source of the nature); without a single line, the field's own nature
    if (/^(reportado|calculo|cálculo)/i.test(nat)) {
      const ids = par && Array.isArray(par.ids_ficha) ? par.ids_ficha.filter((i) => F[i]) : [];
      if (ids.length === 1) return ROTULO[linha(ids[0]).natureza] || "[?]";
      return /^reportado/i.test(nat) ? ROTULO.reportado : ROTULO.calculo;
    }
    return ROTULO.modelo;
  }
  const sg = (p) => (get(p) >= 0 ? "+" : "−");
  const H = {
    num: (p, d = 1) => q(p, { dec: d }),
    pct: (p, d = 1) => {                                             // field stored as fraction
      if (p.startsWith("f:") && /^%/.test(linha(p.slice(2)).unidade)) throw new Error("pct() em linha em %: use pc() — " + p);
      return q(p, { scale: 100, dec: d }) + "%";
    },
    pc: (p, d = 1) => q(p, { dec: d }) + "%",                        // field stored as percent
    spct: (p, d = 1) => sg(p) + q(p, { scale: 100, dec: d, abs: true }) + "%",
    pp: (p, d = 1) => q(p, { scale: 100, dec: d, abs: true }) + " p.p.",
    rs: (p, d = 2) => (get(p) < 0 ? "−" : "") + "R$ " + q(p, { dec: d, abs: true }),
    usd: (p, d = 0) => (get(p) < 0 ? "−" : "") + "US$ " + q(p, { dec: d, abs: true }),
    bi: (p, d = 1) => q(p, { scale: 0.001, dec: d }),                // R$ milhões -> bilhões
    x: (p, d = 1) => q(p, { dec: d }) + "x",
    ano: (p) => String(Math.round(get(p))),                          // calendar year, not a quantity
  };
  // fontes(): {fonte: url} for every 'ok' ficha id used in the document or referenced anywhere in model.json,
  // plus, transitively, the ids that 'calculo' lines depend on: a calculation line cites its inputs as {id} in
  // 'definicao' (e.g. "fórmula: {e_cotacao} * {e_acoes} / 1000"), so its sources are those of its inputs.
  // Calculation lines without url (pure formulas over the ficha) are not listed themselves; calculation lines
  // over source files (with url) are.
  function deps(id) { return [...String(F[id].definicao || "").matchAll(/\{(\w+)\}/g)].map((m) => m[1]).filter((i) => F[i]); }
  function fontes(extra = []) {
    const ids = new Set([...IDS, ...extra]);
    (function walk(x) {
      if (Array.isArray(x)) x.forEach(walk);
      else if (x && typeof x === "object") Object.values(x).forEach(walk);
      else if (typeof x === "string" && F[x]) ids.add(x);
    })(M);
    const fila = [...ids];
    while (fila.length) {
      const i = fila.pop();
      if (F[i] && F[i].natureza === "calculo") deps(i).forEach((d) => { if (!ids.has(d)) { ids.add(d); fila.push(d); } });
    }
    // The same 'fonte' text with different urls (e.g. two years of a CVM zip) gets one entry per url, the key
    // suffixed with the url's file name, so no url is dropped.
    const urls = {};
    [...ids].filter((i) => F[i] && F[i].status_conferencia === "ok").sort()
      .forEach((i) => {
        const r = F[i];
        if (!r.fonte || (r.natureza === "calculo" && !r.url)) return;
        (urls[r.fonte] = urls[r.fonte] || new Set()).add(r.url || "—");
      });
    const out = {};
    Object.entries(urls).forEach(([f, set]) => {
      if (set.size === 1) { out[f] = [...set][0]; return; }
      [...set].sort().forEach((u) => { out[`${f} · ${u.split("?")[0].split("/").pop()}`] = u; });
    });
    return out;
  }
  // gravar(): writes the verifier log, e.g. gravar("numeros_relatorio.json")
  function gravar(nome) {
    const destino = path.join(root, "dados", nome);
    fs.writeFileSync(destino, JSON.stringify({ modelo_sha256: sha, ids_ficha: [...IDS].sort(), numeros: LOG }, null, 1));
    return destino;
  }
  return { M, F, get, q, rotulo, fontes, gravar, legenda: LEGENDA, ...H };
}

module.exports = { criar, parseCSV, ROTULO, LEGENDA };
