#!/usr/bin/env python3
"""Market-derived inputs for a level-1 ficha (rows of natureza 'calculo' over source files).

Usage: python3 scripts/mercado.py <TICKER> <ultimo_pregao aaaa-mm-dd> <ultimo_trimestre aaaa-mm-dd> [ACOES=un|mil] [LUCRO=.. PL=.. PLNC=..] [SERIE=classe ...]
  bank:         python3 scripts/mercado.py ITUB4 2026-11-19 2026-09-30 ACOES=mil LUCRO=3.09 PL=2.08 PLNC=2.08.09 ITUB3=on ITUB4=pn
  one class:    python3 scripts/mercado.py INTB3 2026-11-19 2026-09-30
  two classes:  python3 scripts/mercado.py ITSA4 2026-11-19 2026-09-30 ACOES=mil ITSA3=on ITSA4=pn
  filing error: python3 scripts/mercado.py ANIM3 2026-11-19 2026-09-30 FIX=2026-09-30:on:403868805 (FIX= repeatable)
TICKER names the company in cvm_extrato.csv and the series used for the volatility. Without SERIE=classe
arguments, TICKER's price is applied to all outstanding shares (ON + PN); with them, each class gets its own price.
ACOES gives the unit of the share counts in composicao_capital (default un = shares; mil = thousand shares), which
the file does not state and must be confirmed once in a company document.

Reads only files in dados/fontes/:
  yahoo_<SERIE>_chart.json  Yahoo Finance chart API, daily bars, one file per series
                          (close: adjusted only for splits and stock bonuses; adjclose: also for cash distributions)
  cvm_extrato.csv         CVM open data extract (scripts/extrai_cvm.py)
Writes dados/fontes/derivados_mercado.csv (id;valor;detalhe) and dados/fontes/serie_multiplos_trimestrais.csv.

Definitions (fixed before looking at the results):
  vol36m   std of daily log returns of TICKER adjclose over the 36 months to the last trading day, x sqrt(252)
  shares   per class: CVM composicao_capital, class total - class treasury (the 'total' columns are blank in some filings)
  splits   Yahoo 'close' is divided by the ratio of every later split or stock bonus (events.splits); the share
           count of quarter q is multiplied by the product of the ratios of the events dated after the last trading
           day of q, so price and shares are on the same base
  mcap_q   sum over classes of close x outstanding shares of the class, last trading day of quarter q
  P/VP_q   mcap_q / controlling equity at q (2.03 - 2.03.09)
  P/L_q    mcap_q / controlling net income of the 12 months ending at q
           (Q4: fiscal year; other quarters: YTD_q + FY_{y-1} - YTD_{q,y-1}; account 3.11.01; when the filing is
           internally inconsistent (3.11.01 + 3.11.02 != 3.11): 3.11 - 3.11.02 if 3.11.01 is zero; 3.11.01 if
           2.03.09 > 0 on that date; else 3.11)
  shares   share counts are rescaled to the majority unit when a filing is ~1000x off (unit switch between filings)
  medians  over the last 20 quarters and over the last 8 quarters (both always reported)
Default accounts: non-financial companies and insurers (2.03 and 3.11, or 3.13 in the insurance chart of accounts).
Banks file another chart of accounts (see extrai_cvm.py): pass LUCRO=<net income group> PL=<total equity> PLNC=<NCI>;
the controlling net income is <group>.01 and the same consistency rules apply (check DS_CONTA).
"""
import csv, json, math, statistics, pathlib, sys, datetime as dt

ROOT = pathlib.Path(__file__).resolve().parents[1]
F = ROOT / "dados" / "fontes"
TICKER, FIM, QFIM = sys.argv[1], dt.date.fromisoformat(sys.argv[2]), dt.date.fromisoformat(sys.argv[3])
FIXES = [a.split("=", 1)[1] for a in sys.argv[4:] if a.startswith("FIX=")]          # repeatable
ARGS = dict(a.split("=", 1) for a in sys.argv[4:] if not a.startswith("FIX="))
UNID = ARGS.pop("ACOES", "un"); assert UNID in ("un", "mil"), UNID
# Banks (own chart of accounts, skill 6.2): LUCRO=<net income account> PL=<total equity> PLNC=<non-controlling equity>,
# e.g. Itau LUCRO=3.09 PL=2.08 PLNC=2.08.09 (check DS_CONTA). Defaults: 3.11 / 3.13 (insurers), 2.03, 2.03.09.
LUCRO, PLACC, NCIACC = ARGS.pop("LUCRO", None), ARGS.pop("PL", "2.03"), ARGS.pop("PLNC", "2.03.09")
# FIX=<dt_refer>:<campo>:<valor> replaces one composicao_capital field of one quarter, for a documented filing error
# (recorded in the diary with the evidence); e.g. FIX=2026-09-30:on:403868805
CLASSES = ARGS or {TICKER: "all"}                                              # series -> on | pn | all
PARA_MIL = 1 / 1000 if UNID == "un" else 1                                     # shares x R$ -> R$ thousand, as CVM

def serie(t):
    d = json.load(open(F / f"yahoo_{t}_chart.json"))["chart"]["result"][0]
    days = [dt.datetime.utcfromtimestamp(x - 10800).date() for x in d["timestamp"]]
    c, a = d["indicators"]["quote"][0]["close"], d["indicators"]["adjclose"][0]["adjclose"]
    s = {k: (x, y) for k, x, y in zip(days, c, a) if x is not None and y is not None}
    ev = sorted((dt.datetime.utcfromtimestamp(int(k) - 10800).date(), v["numerator"] / v["denominator"])
                for k, v in d.get("events", {}).get("splits", {}).items())
    return s, ev
S = {t: serie(t) for t in set(CLASSES) | {TICKER}}
eventos = S[TICKER][1]
for t in CLASSES:
    assert S[t][1] == eventos, f"split/bonus events of {t} differ from {TICKER}: check the share base"

def last_on_or_before(s, day):
    k = max(x for x in s if x <= day)
    return k, s[k][0]

pv = S[TICKER][0]
win = sorted(x for x in pv if FIM.replace(year=FIM.year - 3) <= x <= FIM)
rets = [math.log(pv[b][1] / pv[a][1]) for a, b in zip(win, win[1:])]
vol = statistics.stdev(rets) * math.sqrt(252)

rows = [r for r in csv.DictReader(open(F / "cvm_extrato.csv", encoding="utf-8"), delimiter=";") if r["ticker"] == TICKER]
def latest(filt):
    best = {}
    for r in rows:
        if filt(r):
            k = r["dt_refer"]
            if k not in best or int(r["versao"]) > int(best[k]["versao"]):
                best[k] = r
    return best
def ytd_acc(acc):
    return {k: float(r["valor"]) for k, r in latest(lambda r: "DRE_con" in r["arquivo"] and r["conta"] == acc
                                                     and r["dt_ini"][5:] == "01-01").items()}
# Insurers filing the insurance chart of accounts (e.g. BBSE3, IRBR3) report net income in 3.13 / 3.13.01 / 3.13.02
# (their 3.11 is profit from continuing operations); the same consistency rules apply to that account.
NET = LUCRO or ("3.13" if any("DRE_con" in r["arquivo"] and r["conta"] == "3.13" for r in rows) else "3.11")
y311, y31101, y31102 = ytd_acc(NET), ytd_acc(NET + ".01"), ytd_acc(NET + ".02")
print("net income account:", NET)
pl = latest(lambda r: "BPP_con" in r["arquivo"] and r["conta"] == PLACC)
nci = latest(lambda r: "BPP_con" in r["arquivo"] and r["conta"] == NCIACC)
ytd, fallback = {}, []
for k in y311:
    if abs(y31101.get(k, 0) + y31102.get(k, 0) - y311[k]) > 1:
        # inconsistent filing (skill, section 6.2): 3.11.01 blank/zero -> 3.11 - 3.11.02 (same filing);
        # 3.11.01 filed and non-controlling equity (2.03.09) > 0 -> 3.11.01 (3.11.02 was left out);
        # 3.11.01 filed and no non-controlling equity -> 3.11 (3.11.01 mistyped)
        if not y31101.get(k, 0):
            ytd[k] = y311[k] - y31102.get(k, 0); fallback.append((k, "3.11-3.11.02"))
        elif float(nci.get(k, {"valor": 0})["valor"] or 0) > 0:
            ytd[k] = y31101[k]; fallback.append((k, "3.11.01"))
        else:
            ytd[k] = y311[k]; fallback.append((k, "3.11"))
    else:
        ytd[k] = y31101[k]
cap = latest(lambda r: "composicao" in r["arquivo"])
for FIX in FIXES:
    _d, _c, _v = FIX.split(":"); cap[_d] = dict(cap[_d], **{_c: _v}); print("FIX applied:", FIX)
# Unit check (skill, section 6.2): some companies switch the share unit between filings (thousands -> units).
# A quarter whose total share count is ~1000x (or ~1/1000) the median of all quarters is rescaled to the
# majority unit, the one declared in ACOES. Splits and bonuses change counts by small factors, never ~1000x.
_tot = {k: sum(int(v[f] or 0) for f in ("on", "pn")) for k, v in cap.items()}
_med = statistics.median(x for x in _tot.values() if x)
for k, t in _tot.items():
    if t and 500 <= t / _med <= 2000:
        cap[k] = {**cap[k], **{f: round(int(cap[k][f] or 0) / 1000) for f in ("on", "pn", "on_tes", "pn_tes")}}
        print("unit rescaled /1000 (filing in units, majority in thousands):", k)
    elif t and 500 <= _med / t <= 2000:
        cap[k] = {**cap[k], **{f: int(cap[k][f] or 0) * 1000 for f in ("on", "pn", "on_tes", "pn_tes")}}
        print("unit rescaled x1000 (filing in thousands, majority in units):", k)

qend = {1: "03-31", 2: "06-30", 3: "09-30", 4: "12-31"}
last = (QFIM.year, (QFIM.month - 1) // 3 + 1)
qs = [(y, q) for y in range(QFIM.year - 6, QFIM.year + 1) for q in range(1, 5) if (y, q) <= last][-20:]
out_rows = []
for y, q in qs:
    ref = f"{y}-{qend[q]}"
    ll12 = ytd[ref] if q == 4 else ytd[ref] + ytd[f"{y-1}-12-31"] - ytd[f"{y-1}-{qend[q]}"]
    plc = float(pl[ref]["valor"]) - float(nci.get(ref, {"valor": 0})["valor"])
    n = lambda f: int(cap[ref][f] or 0)
    acoes = {"on": n("on") - n("on_tes"), "pn": n("pn") - n("pn_tes")}
    acoes["all"] = acoes["on"] + acoes["pn"]
    linha = dict(trimestre=f"{q}T{str(y)[2:]}")
    mcap, dias = 0.0, set()
    for t, cl in CLASSES.items():
        day, c = last_on_or_before(S[t][0], dt.date.fromisoformat(ref)); dias.add(day)
        fator = math.prod(r for d, r in eventos if d > day)
        mcap += c * acoes[cl] * fator * PARA_MIL                                 # R$ thousand
        linha[f"fech_{t}"] = round(c, 4); linha[f"acoes_{cl}"] = round(acoes[cl] * fator, 1)
    assert len(dias) == 1, f"classes without a common last trading day in {ref}"
    linha.update(pregao=dias.pop().isoformat(), fator_eventos=round(fator, 6), pl_controladores=plc, ll_12m=ll12,
                 p_vp=mcap / plc, p_l=mcap / ll12)
    out_rows.append(linha)
assert len(out_rows) == 20, len(out_rows)
med = lambda k, r: statistics.median(x[k] for x in r)
# skill 6.2: a P/L median over a window with any negative 12-month profit is nao_comparavel (n.s.)
neg = lambda r: (f"; NAO_COMPARAVEL: lucro de 12 meses negativo em {sum(x['ll_12m'] <= 0 for x in r)} trimestre(s)"
                 if any(x["ll_12m"] <= 0 for x in r) else "")
with open(F / "serie_multiplos_trimestrais.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0]), delimiter=";"); w.writeheader(); w.writerows(out_rows)
out = [("e_vol36m", vol, f"{len(rets)} retornos diarios {win[0]}..{win[-1]}"),
       ("e_pvp_mediana_5a", med("p_vp", out_rows), "mediana dos 20 ultimos trimestres, ver serie_multiplos_trimestrais.csv"),
       ("e_pl_mediana_5a", med("p_l", out_rows), "mediana dos 20 ultimos trimestres, ver serie_multiplos_trimestrais.csv" + neg(out_rows)),
       ("e_pvp_mediana_8t", med("p_vp", out_rows[-8:]), "mediana dos 8 ultimos trimestres, ver serie_multiplos_trimestrais.csv"),
       ("e_pl_mediana_8t", med("p_l", out_rows[-8:]), "mediana dos 8 ultimos trimestres, ver serie_multiplos_trimestrais.csv" + neg(out_rows[-8:]))]
with open(F / "derivados_mercado.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f, delimiter=";", lineterminator="\n"); w.writerow(["id", "valor", "detalhe"]); w.writerows(out)
print(f"inconsistent {NET} filings (period, account used):", fallback)
print("split/bonus events:", eventos)
for o in out: print(o)
