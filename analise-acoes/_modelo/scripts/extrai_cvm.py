#!/usr/bin/env python3
"""Download (if missing) and extract CVM open data (Dados Abertos CVM) for the company and its peers.

Usage:
  python3 scripts/extrai_cvm.py <cache_dir> <ano_ini> <ano_fim> TICKER=CNPJ [TICKER=CNPJ ...]
  e.g. python3 scripts/extrai_cvm.py $HOME/cvm 2020 2026 INTB3=82.901.000/0001-27 POSI3=81.243.735/0001-48
  company without subsidiaries (files only individual statements): ASAI3=06.057.223/0001-71:ind
  optional IPE=<year>: first year of the IPE document index (default: ano_ini, the same years as ITR/DFP, so that
  releases of every quarter of a 20-quarter series are in cvm_ipe.csv); e.g. IPE=2025 for a quick level-1 run

Zips come from https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/{ITR,DFP,IPE}/DADOS/ and stay in <cache_dir>
(outside the project: they are large and re-downloadable). Writes, in dados/fontes/:
  cvm_extrato.csv  DRE_con rows of accounts 3.11* and BPP_con rows 2.03 / 2.03.09 (ORDEM_EXERC ÚLTIMO), the bank
                   equivalents listed in KEEP (banks use another chart of accounts), and
                   composicao_capital rows, for every ITR and DFP of the period
  cvm_ipe.csv      IPE document index of the companies (category, type, subject, delivery date, RAD download link):
                   the standard route to releases, ITR/DFP PDFs, presentations, shareholder notices and
                   'Relatório Proventos' (record date and value per share)
Checks to make on the extract (skill, section 6.2): 3.11.01 + 3.11.02 = 3.11 in each period; shares from
ON + PN - treasury, never the 'total' columns (blank in some filings); share unit confirmed in a company document.
"""
import csv, io, subprocess, sys, zipfile, pathlib

CACHE = pathlib.Path(sys.argv[1]); CACHE.mkdir(parents=True, exist_ok=True)
A0, A1 = int(sys.argv[2]), int(sys.argv[3])
# TICKER=CNPJ:ind uses the individual statements (DRE_ind, BPP_ind): companies without subsidiaries file no _con
_opts = [a for a in sys.argv[4:] if a.upper().startswith("IPE=")]
IPE0 = int(_opts[-1].split("=", 1)[1]) if _opts else A0
_pairs = [a.split("=", 1) for a in sys.argv[4:] if a not in _opts]
IND = {c.split(":")[0] for t, c in _pairs if c.endswith(":ind")}
CNPJ = {c.split(":")[0]: t for t, c in _pairs}
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "dados" / "fontes"
BASE = "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/"

def baixa(kind, year):
    f = CACHE / f"{kind.lower()}_cia_aberta_{year}.zip"
    if not f.exists():
        r = subprocess.run(["curl", "-s", "-f", "-m", "170", "-o", str(f), f"{BASE}{kind}/DADOS/{f.name}"])
        if r.returncode != 0:
            f.unlink(missing_ok=True); return None
    return f

# Non-financial companies: 2.03 / 2.03.09 (equity, non-controlling) and 3.11* (net income).
# Banks file another chart of accounts; their rows are kept too, and are identified by DS_CONTA:
#   Itaú-type   3.09 / 3.09.01 / 3.09.02 (net income, controlling, non-controlling), 2.08 / 2.08.09 (equity, NCI)
#   Bradesco-type 3.11.01 (net income, controlling), 2.07 / 2.07.01 / 2.07.02 (equity, controlling, NCI)
# For a non-financial company, 2.07, 2.08 and 3.09 are other lines (e.g. 3.09 = profit before NCI): check DS_CONTA.
# Insurers filing the insurance chart of accounts (e.g. BBSE3, IRBR3): net income is 3.13 / 3.13.01 / 3.13.02
# (3.11 there is profit from continuing operations); equity stays 2.03 / 2.03.09.
KEEP = {"2.03", "2.03.09", "2.07", "2.07.01", "2.07.02", "2.08", "2.08.09", "3.09", "3.09.01", "3.09.02", "3.13", "3.13.01", "3.13.02"}

zips = [baixa(k, y) for k in ("ITR", "DFP") for y in range(A0, A1 + 1)]
rows = []
for z in filter(None, zips):
    with zipfile.ZipFile(z) as zf:
        for name in zf.namelist():
            stmt = next((s for s in ("DRE_con", "BPP_con", "DRE_ind", "BPP_ind", "composicao_capital") if s in name), None)
            if stmt is None:
                continue
            with zf.open(name) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin1"), delimiter=";"):
                    if r.get("CNPJ_CIA") not in CNPJ:
                        continue
                    if stmt.endswith("_ind") != (r["CNPJ_CIA"] in IND) and stmt != "composicao_capital":
                        continue
                    if stmt != "composicao_capital":
                        acc = r["CD_CONTA"]
                        if not (acc in KEEP or acc.startswith("3.11")) or r.get("ORDEM_EXERC") != "ÚLTIMO":
                            continue
                    rows.append({"arquivo": name, "fonte_zip": z.name, "ticker": CNPJ[r["CNPJ_CIA"]],
                                 "dt_refer": r.get("DT_REFER"), "versao": r.get("VERSAO"),
                                 "dt_ini": r.get("DT_INI_EXERC", ""), "dt_fim": r.get("DT_FIM_EXERC", ""),
                                 "conta": r.get("CD_CONTA", ""), "descricao": r.get("DS_CONTA", ""),
                                 "escala": r.get("ESCALA_MOEDA", ""), "valor": r.get("VL_CONTA", ""),
                                 "on": r.get("QT_ACAO_ORDIN_CAP_INTEGR", ""), "pn": r.get("QT_ACAO_PREF_CAP_INTEGR", ""),
                                 "total": r.get("QT_ACAO_TOTAL_CAP_INTEGR", ""),
                                 "on_tes": r.get("QT_ACAO_ORDIN_TESOURO", ""), "pn_tes": r.get("QT_ACAO_PREF_TESOURO", ""),
                                 "total_tes": r.get("QT_ACAO_TOTAL_TESOURO", "")})
with open(OUT / "cvm_extrato.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";"); w.writeheader(); w.writerows(rows)

ipe = []; ULT_IPE = ""
for z in filter(None, (baixa("IPE", y) for y in range(IPE0, A1 + 1))):
    with zipfile.ZipFile(z) as zf:
        for name in zf.namelist():
            with zf.open(name) as fh:
                for r in csv.DictReader(io.TextIOWrapper(fh, encoding="latin1"), delimiter=";"):
                    ULT_IPE = max(ULT_IPE, r.get("Data_Entrega") or "")
                    if r.get("CNPJ_Companhia") in CNPJ:
                        r["ticker"] = CNPJ[r["CNPJ_Companhia"]]; ipe.append(r)
with open(OUT / "cvm_ipe.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(ipe[0]), delimiter=";"); w.writeheader(); w.writerows(ipe)

# 3.11 consistency check, printed for the diary
from collections import defaultdict
acc = defaultdict(dict)
for r in rows:
    if r["conta"] in ("3.11", "3.11.01", "3.11.02", "3.09", "3.09.01", "3.09.02", "3.13", "3.13.01", "3.13.02"):
        acc[(r["ticker"], r["dt_refer"], r["dt_ini"])][r["conta"]] = float(r["valor"] or 0)
bad = [k for k, v in acc.items() for t in ("3.11", "3.09", "3.13")
       if all(x in v for x in (t, t + ".01", t + ".02")) and abs(v[t + ".01"] + v[t + ".02"] - v[t]) > 1]
print(f"cvm_extrato: {len(rows)} linhas; cvm_ipe: {len(ipe)} documentos (IPE {IPE0}–{A1})")
print("períodos com 3.11.01 + 3.11.02 != 3.11 (ou 3.09.*, bancos; 3.13.*, seguradoras):", sorted(bad) or "nenhum")
# IPE lag (skill 3.5): the open-data index trails the RAD by a few days; documents delivered after ULT_IPE are not in it
print("cvm_ipe: último documento do índice (todas as companhias):", ULT_IPE, "— se for anterior à data de corte, ver seção 3.5 da skill")
