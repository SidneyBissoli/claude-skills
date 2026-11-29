#!/usr/bin/env python3
"""Verifier: lists every number in a .docx report that does not come from an 'ok' line of dados/ficha.csv or from
dados/model.json. The lists must be empty (exit code 0).

Usage: python3 scripts/verificador.py saidas/<relatorio>.docx dados/<log>.json

Checks:
  0. the log was written from the current model.json (SHA-256 stored by rastreio.js gravar());
  1. each log entry is re-derived from its source (ficha line with status 'ok' or model.json path) times the logged
     scale, rounded to the logged decimals (half away from zero, like JS toLocaleString) and formatted in Brazilian
     style; the result must equal the logged text;
  2. each number printed in the document (body, header, footer) must equal a verified entry, and each entry covers one
     printed occurrence (a count, not a set: a typed number equal to a logged one elsewhere is still caught).
Identifiers that are not quantities are set aside by explicit category and counted: dates, calendar years, section
numbers, URLs and file names, cells of the sources table, document codes, and project-specific patterns listed in
dados/isentos.json as [{"categoria": "...", "regex": "..."}]. Matching in check 2 is on the printed string, counted
per occurrence; check 1 ties every logged string to a source path.
"""
import csv
import hashlib
import json
import pathlib
import re
import sys
import zipfile
from collections import Counter
from decimal import Decimal, ROUND_HALF_UP

if len(sys.argv) < 3:
    sys.exit(__doc__)
DOCX, LOGP = pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve()
ROOT = LOGP.parents[1]                                   # <projeto>/dados/<log>.json
MODEL = ROOT / "dados" / "model.json"
LOG = json.loads(LOGP.read_text(encoding="utf-8"))
M = json.loads(MODEL.read_text(encoding="utf-8"))
F = {r["id"]: r for r in csv.DictReader(open(ROOT / "dados" / "ficha.csv", encoding="utf-8-sig"), delimiter=";")}
ISENTOS_P = ROOT / "dados" / "isentos.json"
EXTRA = json.loads(ISENTOS_P.read_text(encoding="utf-8")) if ISENTOS_P.exists() else []

def br(x, dec):
    d = Decimal(repr(x)).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    s = f"{abs(d):,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if d < 0 else "") + s

def source(path):
    if path.startswith("f:"):
        r = F.get(path[2:])
        if r is None: return None, "id ausente da ficha"
        if r["status_conferencia"] != "ok": return None, f"status {r['status_conferencia']}"
        if r["valor"] == "": return None, "linha sem valor"
        return float(r["valor"]), None
    x = M
    for k in path[2:].split("."):
        if isinstance(x, list): k = int(k)
        try: x = x[k]
        except (KeyError, IndexError, TypeError, ValueError): return None, "caminho ausente do model.json"
    if isinstance(x, bool) or not isinstance(x, (int, float)): return None, "não numérico"
    return float(x), None

# ------------------------------------------------------------------ check 0: log built from the current model run
sha_atual = hashlib.sha256(MODEL.read_bytes()).hexdigest()
sha_log = LOG.get("modelo_sha256")
stale = sha_log != sha_atual

# ------------------------------------------------------------------ check 1: log entries against their sources
bad_log, verified = [], Counter()
for e in LOG["numeros"]:
    val, err = source(e["path"])
    if err:
        bad_log.append((e["text"], e["path"], err)); continue
    x = val * e["scale"]
    if e["abs"]: x = abs(x)
    s = br(x, e["dec"])
    if s != e["text"]:
        bad_log.append((e["text"], e["path"], f"recalculado = {s}")); continue
    verified[e["text"].lstrip("−")] += 1

# ------------------------------------------------------------------ check 2: numbers printed in the document
z = zipfile.ZipFile(DOCX)
parts = [n for n in z.namelist() if re.match(r"word/(document|header\d*|footer\d*|footnotes)\.xml$", n)]
paras = []
for n in parts:
    xml = z.read(n).decode("utf-8")
    for p in re.findall(r"<w:p[ >].*?</w:p>", xml, flags=re.S):
        t = "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p))
        t = t.replace("&quot;", '"').replace("&amp;", "&").replace("&apos;", "'").replace("&lt;", "<").replace("&gt;", ">")
        if t.strip(): paras.append(t)

MES = "jan|fev|mar|abr|mai|jun|jul|ago|set|out|nov|dez"
EXEMPT = [  # (category, regex) applied in this order; each match is blanked and counted
    ("URL ou arquivo", r"https?://\S+|[\w./\\-]+\.(?:py|js|json|csv|yaml|docx|xlsx|pdf|zip|ZIP)\b"),
    ("data", rf"\b\d{{1,2}}/\d{{1,2}}/\d{{4}}\b|\b(?:{MES})/\d{{4}}\b|\b\d{{2}}/\d{{2}}\b"),
    ("trimestre", r"\b[1-4]T\d{2}\b|\b[1-4]Q\d{2}\b|\b9M\d{2}\b"),
    ("código de documento", r"\b(?:6-K|20-F|10-K|10-Q|IFRS \d+|CPC \d+|Lei \d{1,2}\.\d{3}(?:/\d{4})?)\b"),
    ("sessão ou seção", r"\b[Ss](?:ess(?:ão|ões)|eção|EÇÃO)\s+\d(?:\s*(?:a|e|,)\s*\d)*\b"),
    ("rótulo", r"\[P3\]"),
] + [(e["categoria"], e["regex"]) for e in EXTRA]
TOKEN = re.compile(r"(?<![\w,.])(\d{1,3}(?:\.\d{3})+(?:,\d+)?|\d+(?:,\d+)?)(?![A-Za-wyzÀ-ÿ_\d])")
SRC_CELLS = {F[i]["fonte"].strip() for i in F if F[i]["fonte"].strip()}
cats, unverified = Counter(), []
for i, t in enumerate(paras):
    if t.strip() in SRC_CELLS or re.match(r"^https?://", t.strip()):     # whole cell of the sources table
        cats["nome ou endereço de fonte (tabela de fontes)"] += 1; continue
    m = re.match(r"^\d{1,2}\.(?:\d{1,2})?\s", t)       # section (1. ) or subsection (2.1 ) number
    if m:
        cats["número de seção"] += 1; t = " " * len(m.group(0)) + t[len(m.group(0)):]
    for cat, rx in EXEMPT:
        def blank(mm, cat=cat):
            cats[cat] += 1; return " " * len(mm.group(0))
        t = re.sub(rx, blank, t)
    for mm in TOKEN.finditer(t):
        tok = mm.group(1)
        if re.fullmatch(r"(?:19|20)\d{2}", tok):
            cats["ano"] += 1; continue
        if verified[tok] <= 0:
            unverified.append((tok, paras[i][max(0, mm.start() - 50): mm.end() + 30]))
        else:
            verified[tok] -= 1

print(f"Documento: {DOCX.name} · parágrafos {len(paras)} · números registrados {len(LOG['numeros'])} · linhas da ficha {len(LOG['ids_ficha'])}")
print("Identificadores excluídos por categoria:", dict(cats))
print(f"\n0. Log gerado do model.json atual: {'NÃO — rode o build de novo' if stale else 'sim'}"
      + ("" if sha_log else " (log sem hash: gerado sem rastreio.js)"))
print(f"1. Registros sem origem válida: {len(bad_log)}")
for x in bad_log: print("  ", x)
print(f"2. Números do texto fora da ficha ('ok') e do model.json: {len(unverified)}")
for tok, ctx in unverified: print(f"   {tok!r:>12}  …{ctx}…")
sys.exit(1 if (stale or bad_log or unverified) else 0)
