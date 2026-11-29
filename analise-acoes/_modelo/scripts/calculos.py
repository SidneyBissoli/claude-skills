#!/usr/bin/env python3
"""Fills the 'valor' of every ficha row with natureza 'calculo'. Run after every change to the ficha.

Two kinds of calculation rows:
  1. formula over ficha ids, written in 'definicao' as  "fórmula: <expr>"  with ids in braces, e.g.
     "fórmula: {e_cotacao} * {e_acoes} / 1000". Only arithmetic and mediana(...) are allowed.
  2. calculation over source files (no "fórmula:"), done by a project script that writes dados/fontes/derivados_mercado.csv
     with columns id;valor;detalhe (optional file).
Rows are resolved in dependency order; the file is rewritten in place (UTF-8, ';').
"""
import csv, re, statistics, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
FICHA = ROOT / "dados" / "ficha.csv"
rows = list(csv.DictReader(open(FICHA, encoding="utf-8"), delimiter=";"))
cols = list(rows[0].keys())
by = {r["id"]: r for r in rows}
DER = ROOT / "dados" / "fontes" / "derivados_mercado.csv"
der = {r["id"]: r["valor"] for r in csv.DictReader(open(DER, encoding="utf-8"), delimiter=";")} if DER.exists() else {}

SAFE = re.compile(r"^[\d\s.+\-*/(),]*$")
def evaluate(expr):
    ids = re.findall(r"\{(\w+)\}", expr)
    if any(by[i]["valor"] == "" for i in ids): return None          # dependency not resolved yet
    body = re.sub(r"\{(\w+)\}", lambda m: repr(float(by[m.group(1)]["valor"])), expr)
    body = body.replace("mediana", "")
    if not SAFE.match(body): raise ValueError("expressão não permitida: " + expr)
    if expr.strip().startswith("mediana("):
        return statistics.median(eval("[" + body.strip()[1:-1] + "]"))
    return eval(body)

pending = [r for r in rows if r["natureza"] == "calculo"]
for r in pending:
    r["valor"] = ""
for _ in range(len(pending) + 1):
    for r in pending:
        if r["valor"] != "": continue
        m = re.search(r"fórmula:\s*(.+?)(?:\s+—|$)", r["definicao"])
        if m:
            v = evaluate(m.group(1))
            if v is not None: r["valor"] = repr(v)
        elif r["id"] in der:
            r["valor"] = der[r["id"]]
left = [r["id"] for r in pending if r["valor"] == ""]
if left: raise SystemExit("não resolvidos: " + ", ".join(left))
with open(FICHA, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols, delimiter=";", lineterminator="\n"); w.writeheader(); w.writerows(rows)
for r in pending: print(f'{r["id"]:<22} {float(r["valor"]):>18.6f}  {r["unidade"]}')
