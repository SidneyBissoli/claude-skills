#!/usr/bin/env python3
"""Joins every dados/conferencia_<lote>.csv into dados/conferencia.csv (later lots override earlier ones for the same id).
Lot names are a letter a-d plus an optional number (a, a1, a2, a3, a4, b, b1, b2, b3, c, d, d2, ...), read in this order:
by letter, then by number (no number first), so d and its re-runs (d2, d3) come last and prevail.
Then sets status_conferencia in the ficha: 'confere' -> ok; lines left empty on purpose keep nao_encontrado;
the ids given as arguments get nao_comparavel (skill rule: P/L with negative 12-month profit or ROE below 5%) when the
lot says 'confere', or 'diverge' with valor_encontrado 'n.s.' (the ficha keeps the raw median and its definition says n.s.).
Usage: python3 scripts/aplica_conferencia.py [id_nao_comparavel ...]"""
import csv, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]; D = ROOT / "dados"
NAO_COMPARAVEL = set(sys.argv[1:])
conf = {}
LOTE = re.compile(r"conferencia_([a-d])(\d*)\.csv")    # sublots (a4, b1, b2, d2...) are read directly, no manual merge
files = sorted((f for f in D.glob("conferencia_*.csv") if LOTE.fullmatch(f.name)),
               key=lambda f: (LOTE.fullmatch(f.name).group(1), int(LOTE.fullmatch(f.name).group(2) or 0)))
print("lotes lidos:", ", ".join(f.stem.replace("conferencia_", "") for f in files))
for f in files:
    lote = f.stem.replace("conferencia_", "")
    for r in csv.DictReader(open(f, encoding="utf-8"), delimiter=";"):
        conf[r["id"]] = {**r, "observacao": f"[lote {lote}] " + (r.get("observacao") or "")}
with open(D / "conferencia.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["id", "status", "valor_encontrado", "observacao"], delimiter=";", extrasaction="ignore")
    w.writeheader(); w.writerows(conf.values())
rows = list(csv.DictReader(open(D / "ficha.csv", encoding="utf-8"), delimiter=";"))
for r in rows:
    c = conf.get(r["id"], {}).get("status")
    ns = (conf.get(r["id"], {}).get("valor_encontrado") or "").strip().lower() in ("n.s.", "ns", "nao_comparavel")
    if r["id"] in NAO_COMPARAVEL and (c == "confere" or (c == "diverge" and ns)): r["status_conferencia"] = "nao_comparavel"
    elif r["valor"] == "" and r["status_conferencia"] == "nao_encontrado": pass
    elif c == "confere": r["status_conferencia"] = "ok"
    else: r["status_conferencia"] = "pendente"
with open(D / "ficha.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";"); w.writeheader(); w.writerows(rows)
from collections import Counter
print(Counter(r["status_conferencia"] for r in rows), [r["id"] for r in rows if r["status_conferencia"] == "pendente"])
