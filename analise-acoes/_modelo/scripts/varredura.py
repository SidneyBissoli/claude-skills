#!/usr/bin/env python3
"""Level-0 sweep of B3 (skill analise-acoes, _metodo/nivel0.md): buy candidates outside the portfolio and portfolio triage.

Usage (from the run folder, e.g. stock-picking/_n0/n0-2026-11):
  python3 scripts/varredura.py cache       <cotacao> <trimestre> <corte>   # compact caches of the raw zips (rerun until "cache completo")
  python3 scripts/varredura.py fechamentos <cotacao> <trimestre> <corte>   # writes dados/fontes/fechamentos_carteira.csv
  python3 scripts/carteira.py dados/carteira_usada.csv dados/fontes/fechamentos_carteira.csv   # weights (skill, section 2)
  python3 scripts/varredura.py calcula     <cotacao> <trimestre> <corte>   # model.json block 'varredura' + CSVs
  e.g. python3 scripts/varredura.py calcula 2026-11-19 2026-09-30 2026-11-23

Raw inputs (dados/fontes/): cotahist/COTAHIST_A<year>.ZIP (B3 annual historical series, unadjusted prices),
cvm/{itr,dfp}_cia_aberta_<year>.zip (CVM open data), fca_cia_aberta_<year>.zip (ticker -> CNPJ).
Parameters: block 'nivel0' of stock-picking/config.json. Portfolio: dados/carteira_usada.csv (scripts/carteira.py).
Previous analyses (triage): <root>/<ticker>/n1-*, n2-* and legacy v* folders (old level-2 naming).

Definitions (fixed before the collection; diary of n0-2026-11):
  prices     COTAHIST, spot market (TPMERC 010), ESPECI starting with ON, PN, PNA..PNH or UNT; close = PREULT / FATCOT
  ADTV       sum of VOLTOT over the 3 months to the quote date / number of B3 trading days in the window (no trade = 0)
  company    one row per CNPJ (FCA; tickers missing from FCA joined by the 4-letter issuer root); liquidity tested on the company's most liquid security, unit included
  shares     CVM composicao_capital at the quarter end: ON - ON treasury, PN - PN treasury (never the 'total' columns)
  price/q    per class: last close of the class on or before the quarter end and after the previous quarter end;
             ON at the most liquid ON ticker, PN at the most liquid PN ticker (composicao does not split PN classes)
  mcap       sum over classes of close x outstanding shares (R$ thousand, as CVM)
  net income controlling 12 months: fiscal-year YTD_q + FY_prev - YTD_{q-1y} (individual statements only: 3.11;
             consolidated: account 3.11.01; filing inconsistent
             (3.11.01 + 3.11.02 != 3.11): 3.11 - 3.11.02 if 3.11.01 is zero; 3.11.01 if 2.03.09 > 0; else 3.11) — and a mark
  equity     controlling equity = 2.03 - 2.03.09
  medians    20 and 8 quarters; valid only with every quarter computable; P/L median n.s. if any 12-month income <= 0
  current    close on the quote date (last trade since the last quarter end) x shares of the last quarter
  marks      (a) 3.11.01 + 3.11.02 != 3.11 in a filing used, unless resolved without ambiguity (3.11.01 and 3.11.02
                 zero with no non-controlling equity: 3.11; or 3.11.01 - 3.11.02 = 3.11, sign of 3.11.02 inverted:
                 3.11.01) — user decision B+C of 23/11/2026; (b) share count ~1000x the median of the window;
             (c) shares change >= 20% between consecutive quarters with no B3 share-base event marker in between
                 (ESPECI token E..B/G/X/S: bonus or split, reverse split, subscription) on any class of the company;
             (d) a class with more than 1% of the shares and no trade in a quarter it should have one (or no ticker);
             (e) B3 share-base event marker (B, G or X) between the last quarter end and the quote date (unadjusted
                 series: post-event price on pre-event shares)
  scope      a mark counts (company to 'dados a conferir') only when it touches a quarter of the 8-quarter window
             or the current multiples; a mark on an older quarter only invalidates the 20-quarter median. No marked
             quarter enters a median: a median is invalid when any quarter of its window has a mark, and the current
             multiples are n.s. when they carry a mark
  unit       share unit (units or thousands) inferred from the filing's basic EPS (3.99.01.01/02), for the
             level of the multiples shown only; the lists do not depend on it (current and medians share the unit)
"""
import csv, io, json, math, re, statistics, sys, time, zipfile, pathlib, datetime as dt, collections

ROOT = pathlib.Path(__file__).resolve().parents[1]
SP = next(p for p in ROOT.parents if (p / "config.json").exists())
F = ROOT / "dados" / "fontes"
CACHE = F / "varredura_cache"
STAGE = sys.argv[1]
COT, QFIM, CORTE = (dt.date.fromisoformat(x) for x in sys.argv[2:5])
PAR = json.load(open(SP / "config.json", encoding="utf-8"))["nivel0"]
ESP = re.compile(r"^(ON|PN[A-H]?|UNT)\b")
D = lambda s: dt.date.fromisoformat(s)
iso = lambda d: d.isoformat()
QEND = {3: 31, 6: 30, 9: 30, 12: 31}


def quarters(last, n):
    """The n quarter ends up to and including `last`."""
    out, y, m = [], last.year, last.month
    for _ in range(n):
        out.append(dt.date(y, m, QEND[m]))
        m -= 3
        if m == 0:
            y, m = y - 1, 12
    return out[::-1]


def minus_year(d):
    return dt.date(d.year - 1, d.month, d.day)


# ---------------------------------------------------------------- caches (raw zips -> compact CSV)
def cache_cotahist(year):
    out = CACHE / f"cotahist_{year}.csv"
    if out.exists():
        return
    z = zipfile.ZipFile(F / "cotahist" / f"COTAHIST_A{year}.ZIP")
    rows, dates = [], set()
    for line in io.TextIOWrapper(z.open(z.namelist()[0]), encoding="latin1"):
        if line[:2] != "01":
            continue
        d = line[2:10]
        dates.add(d)
        esp = line[39:49].strip()
        if line[24:27] != "010" or not ESP.match(esp):
            continue
        fat = int(line[210:217]) or 1
        rows.append((line[12:24].strip(), line[230:242], esp, line[10:12], d,
                     int(line[108:121]) / 100 / fat, int(line[170:188]) / 100))
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["ticker", "isin", "especi", "codbdi", "data", "fechamento", "volume"])
        w.writerows(rows)
    tmp.rename(out)
    (CACHE / f"pregoes_{year}.txt").write_text("\n".join(sorted(dates)))


DRE_KEEP = {"3.01", "3.11", "3.11.01", "3.11.02", "3.13", "3.13.01", "3.13.02", "3.99.01.01", "3.99.01.02"}
BPP_KEEP = {"2.03", "2.03.09"}
BPA_KEEP = {"1", "1.02.02.01"}


def cache_cvm(zname):
    out = CACHE / (zname.replace(".zip", ".csv"))
    if out.exists():
        return
    z = zipfile.ZipFile(F / "cvm" / zname)
    kind, year = zname.split("_")[0], zname.split("_")[-1][:4]
    rows = []
    rd = lambda n: csv.DictReader(io.TextIOWrapper(z.open(n), encoding="latin1"), delimiter=";")
    for r in rd(f"{kind}_cia_aberta_{year}.csv"):
        rows.append(("idx", r["CNPJ_CIA"], r["DT_REFER"], r["VERSAO"], r["DT_RECEB"], "", "", "", "", ""))
    for stmt, keep in (("DRE_con", DRE_KEEP), ("DRE_ind", DRE_KEEP), ("BPP_con", BPP_KEEP), ("BPP_ind", BPP_KEEP),
                       ("BPA_con", BPA_KEEP), ("BPA_ind", BPA_KEEP)):
        for r in rd(f"{kind}_cia_aberta_{stmt}_{year}.csv"):
            if r["ORDEM_EXERC"] != "ÚLTIMO" or r["CD_CONTA"] not in keep:
                continue
            v = float(r["VL_CONTA"])
            if not r["CD_CONTA"].startswith("3.99") and r["ESCALA_MOEDA"] == "UNIDADE":
                v /= 1000                                            # R$ thousand, as most filings
            rows.append((stmt, r["CNPJ_CIA"], r["DT_REFER"], r["VERSAO"], "", r["CD_CONTA"], r["DS_CONTA"],
                         r.get("DT_INI_EXERC", ""), r["DT_FIM_EXERC"], repr(v)))
    for r in rd(f"{kind}_cia_aberta_composicao_capital_{year}.csv"):
        f = lambda c: int(float(r[c] or 0))
        val = (f("QT_ACAO_ORDIN_CAP_INTEGR"), f("QT_ACAO_PREF_CAP_INTEGR"), f("QT_ACAO_ORDIN_TESOURO"), f("QT_ACAO_PREF_TESOURO"))
        rows.append(("cap", r["CNPJ_CIA"], r["DT_REFER"], r["VERSAO"], "", "", "", "", "", json.dumps(val)))
    tmp = out.with_suffix(".tmp")
    with open(tmp, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, delimiter=";")
        w.writerow(["stmt", "cnpj", "dt_refer", "versao", "dt_receb", "conta", "ds_conta", "dt_ini", "dt_fim", "valor"])
        w.writerows(rows)
    tmp.rename(out)


def stage_cache():
    CACHE.mkdir(exist_ok=True)
    t0 = time.time()
    todo = [("c", y) for y in range(QFIM.year - 5, COT.year + 1)] + \
           [("v", f"{k}_cia_aberta_{y}.zip") for k in ("itr", "dfp") for y in range(QFIM.year - 5, QFIM.year + 1)
            if (F / "cvm" / f"{k}_cia_aberta_{y}.zip").exists()]
    for kind, x in todo:
        if time.time() - t0 > 100:
            print("tempo esgotado: rode de novo"); return
        (cache_cotahist if kind == "c" else cache_cvm)(x); print("ok", x, round(time.time() - t0))
    print("cache completo")


# ---------------------------------------------------------------- loading
def load_prices():
    px = collections.defaultdict(dict)                 # isin -> date -> close
    evt = collections.defaultdict(dict)                # isin -> date -> set of share-base event letters (B, G, X, S)
    vol = collections.defaultdict(float)               # ticker -> volume in the ADTV window
    tinfo = {}                                         # ticker -> (isin, especi, last date)
    pregoes = set()
    y0, m0 = (COT.year, COT.month - 3) if COT.month > 3 else (COT.year - 1, COT.month + 9)
    w0 = dt.date(y0, m0, min(COT.day, 28 if m0 == 2 else 30 if m0 in (4, 6, 9, 11) else 31)) + dt.timedelta(days=1)
    # 3 months to the quote date: 20/08 .. 19/11 for 19/11
    for y in range(QFIM.year - 5, COT.year + 1):
        pregoes |= {D(f"{s[:4]}-{s[4:6]}-{s[6:]}") for s in (CACHE / f"pregoes_{y}.txt").read_text().split()}
        for r in csv.DictReader(open(CACHE / f"cotahist_{y}.csv", encoding="utf-8"), delimiter=";"):
            d = D(f"{r['data'][:4]}-{r['data'][4:6]}-{r['data'][6:]}")
            if d > COT:
                continue
            tk, isin = r["ticker"], r["isin"]
            px[isin][d] = float(r["fechamento"])
            letras = {ch for tok in r["especi"].split()[1:] if re.fullmatch(r"E[A-Z]{1,3}", tok) for ch in tok[1:] if ch in "BGXS"}
            if letras:
                evt[isin][d] = letras
            if w0 <= d:
                vol[tk] += float(r["volume"])
            if tk not in tinfo or d >= tinfo[tk][2]:
                tinfo[tk] = (isin, r["especi"], d)
    pregoes = {d for d in pregoes if d <= COT}
    janela = sorted(d for d in pregoes if w0 <= d <= COT)
    adtv = {tk: vol[tk] / len(janela) for tk in tinfo}
    return px, evt, adtv, tinfo, sorted(pregoes), (janela[0], janela[-1], len(janela))


def load_fca():
    tk2c, nome = {}, {}
    for y in range(QFIM.year, COT.year + 1):
        p = F / f"fca_cia_aberta_{y}.zip"
        if not p.exists():
            continue
        z = zipfile.ZipFile(p)
        for r in csv.DictReader(io.TextIOWrapper(z.open(f"fca_cia_aberta_valor_mobiliario_{y}.csv"), encoding="latin1"),
                                delimiter=";"):
            t = r["Codigo_Negociacao"].strip().upper()
            if t and r["Valor_Mobiliario"] in ("Ações Ordinárias", "Ações Preferenciais", "Units"):
                tk2c[t] = r["CNPJ_Companhia"]; nome[r["CNPJ_Companhia"]] = r["Nome_Empresarial"]
    return tk2c, nome


def load_cvm():
    """Latest version delivered up to the cut-off date of every filing; returns per-company dicts."""
    idx = collections.defaultdict(dict)        # (cnpj, dt_refer) -> {versao: dt_receb}
    rows = []
    for p in sorted(CACHE.glob("*_cia_aberta_*.csv")):
        kind = p.name.split("_")[0]
        for r in csv.DictReader(open(p, encoding="utf-8"), delimiter=";"):
            r["kind"] = kind
            if r["stmt"] == "idx":
                idx[(r["cnpj"], r["dt_refer"])][int(r["versao"])] = (r["dt_receb"], kind)
            else:
                rows.append(r)
    use = {}                                   # (cnpj, dt_refer) -> (versao, kind, first delivery)
    for k, vs in idx.items():
        ok = [v for v, (rec, _) in vs.items() if D(rec) <= CORTE]
        if ok:
            v = max(ok); use[k] = (v, vs[v][1], min(vs[x][0] for x in ok))
    data = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.defaultdict(list)))
    for r in rows:                             # cnpj -> dt_refer -> stmt -> rows
        k = (r["cnpj"], r["dt_refer"])
        if k in use and int(r["versao"]) == use[k][0] and r["kind"] == use[k][1]:
            data[r["cnpj"]][D(r["dt_refer"])][r["stmt"]].append(r)
    return use, data


# ---------------------------------------------------------------- per-company accounting
class Empresa:
    def __init__(self, cnpj, use, data):
        self.cnpj = cnpj
        self.f = data.get(cnpj, {})

    def tipo(self, d):
        st = self.f.get(d, {})
        return "con" if st.get("DRE_con") else "ind"

    def bp(self, d, conta):
        st = self.f.get(d)
        if not st:
            return None
        t = self.tipo(d)
        for side in ("BPP", "BPA"):
            for r in st.get(f"{side}_{t}", []):
                if r["conta"] == conta and D(r["dt_fim"]) == d:
                    return float(r["valor"])
        return None

    def dre(self, d):
        """Fiscal-year-to-date rows ending at d: {conta: value}, start date, descriptions."""
        st = self.f.get(d)
        if not st:
            return None, None, {}
        rs = [r for r in st.get(f"DRE_{self.tipo(d)}", []) if r["dt_fim"] and D(r["dt_fim"]) == d and r["dt_ini"]]
        if not rs:
            return None, None, {}
        ini = min(D(r["dt_ini"]) for r in rs)
        vals = {r["conta"]: float(r["valor"]) for r in rs if D(r["dt_ini"]) == ini}
        desc = {r["conta"]: r["ds_conta"] for r in rs}
        return vals, ini, desc

    def lucro_ytd(self, d, used):
        vals, ini, _ = self.dre(d)
        if vals is None or "3.11" not in vals:
            return None, None
        a, b, c = vals.get("3.11.01"), vals.get("3.11.02"), vals["3.11"]
        if self.tipo(d) == "ind":                                            # no NCI split in individual statements
            return c, ini
        if abs((a or 0) + (b or 0) - c) > 1:
            if not a and not b and not (self.bp(d, "2.03.09") or 0):
                return c, ini                                                # no NCI at all: 3.11 (resolved)
            if a and abs(a - (b or 0) - c) <= 1:
                return a, ini                                                # sign of 3.11.02 inverted (resolved)
            used.add(("lucro_3_11_inconsistente", iso(d)))
            if not a:
                v = c - (b or 0)
            elif (self.bp(d, "2.03.09") or 0) > 0:
                v = a
            else:
                v = c
        else:
            v = a
        return v, ini

    def lucro_12m(self, d, used):
        v, ini = self.lucro_ytd(d, used)
        if v is None:
            return None
        if ini == minus_year(d) + dt.timedelta(days=1):                     # fiscal year end
            return v
        fy_end = ini - dt.timedelta(days=1)
        fy, fy_ini = self.lucro_ytd(fy_end, used)
        prev, prev_ini = self.lucro_ytd(minus_year(d), used)
        if fy is None or prev is None or prev_ini != minus_year(ini) or fy_ini != minus_year(fy_end) + dt.timedelta(days=1):
            return None
        return v + fy - prev

    def pl_contr(self, d):
        pl = self.bp(d, "2.03")
        return None if pl is None else pl - (self.bp(d, "2.03.09") or 0)

    def acoes(self, d):
        st = self.f.get(d)
        if not st or not st.get("cap"):
            return None
        on, pn, ont, pnt = json.loads(st["cap"][0]["valor"])
        return {"on": on - ont, "pn": pn - pnt}

    def plano(self, d):
        _, _, desc = self.dre(d)
        s = desc.get("3.01", "")
        if "Intermediação Financeira" in s:
            return "banco"
        if "Segurad" in s or ("3.13" in desc and "Consolidado" in desc.get("3.13", "")):
            return "seguradora"
        return "comum"

    def unidade(self, ds, used):
        """'un' or 'mil' from basic EPS x shares vs controlling YTD income of the same filing; None if undetermined."""
        for d in sorted(ds, reverse=True):
            vals, _, _ = self.dre(d)
            a = self.acoes(d)
            ly, _ = self.lucro_ytd(d, set())
            if not vals or not a or not ly or abs(ly) < 1:
                continue
            eps_on, eps_pn = vals.get("3.99.01.01", 0), vals.get("3.99.01.02", 0)
            implied = eps_on * a["on"] + (eps_pn or eps_on) * a["pn"]            # R$ if shares in units
            if not implied:
                continue
            k = implied / (ly * 1000)
            if 0.7 <= k <= 1.4:
                return "un"
            if 0.0007 <= k <= 0.0014:
                return "mil"
        return None


# ---------------------------------------------------------------- helpers on prices
def last_close(series, upto, after):
    ds = [d for d in series if after < d <= upto]
    return (max(ds), series[max(ds)]) if ds else (None, None)


def direcao(cur, meds):
    """Step 1 of nivel1.md for one multiple: 'abaixo', 'acima' or None (between medians or n.s.)."""
    v = [m for m in meds if m is not None]
    if cur is None or not v:
        return None
    if all(cur < m for m in v):
        return "abaixo"
    if all(cur > m for m in v):
        return "acima"
    return None


def combina(dirs):
    s = {x for x in dirs if x}
    if len(s) == 1:
        return {"abaixo": "compra", "acima": "venda"}[s.pop()]
    return None


# ---------------------------------------------------------------- stages
def stage_fechamentos():
    px, evt, adtv, tinfo, pregoes, jan = load_prices()
    cart = list(csv.DictReader(open(ROOT / "dados" / "carteira_usada.csv", encoding="utf-8"), delimiter=";"))
    with open(F / "fechamentos_carteira.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["ticker", "fechamento", "data"])
        for r in cart:
            isin = tinfo[r["ticker"]][0]
            d, c = last_close(px[isin], COT, COT - dt.timedelta(days=30))
            w.writerow([r["ticker"], c, iso(d)])
    print("gravado dados/fontes/fechamentos_carteira.csv")


def ultima_analise(tk):
    """Most recent n1-/n2- (or legacy v*) folder of the ticker: (folder, cut-off date, previous weight)."""
    best = None
    base = SP / tk.lower()
    if not base.exists():
        return None
    for p in base.iterdir():
        if not p.is_dir() or not re.match(r"^(n1-|n2-|v\d)", p.name):
            continue
        corte, peso = None, None
        diario = p / "dados" / "diario.md"
        if diario.exists():
            m = re.search(r"[Dd]ata de corte:?\s*(\d{2})/(\d{2})/(\d{4})", diario.read_text(encoding="utf-8"))
            if m:
                corte = dt.date(int(m[3]), int(m[2]), int(m[1]))
        mj = p / "dados" / "model.json"
        if mj.exists():
            m = json.load(open(mj, encoding="utf-8"))
            if corte is None:
                s = re.search(r'"data_corte":\s*"(\d{4}-\d{2}-\d{2})"', mj.read_text(encoding="utf-8"))
                corte = D(s[1]) if s else None
            for path in (("escalada", "peso_carteira"), ("carteira", "peso_posicao")):
                o = m
                for k in path:
                    o = o.get(k, {}) if isinstance(o, dict) else {}
                if isinstance(o, dict) and "valor" in o:
                    peso = o["valor"]
        if corte and (best is None or corte > best[1] or (corte == best[1] and p.name > best[0])):
            best = (p.name, corte, peso)
    return best


def stage_calcula():
    t0 = time.time()
    px, evt, adtv, tinfo, pregoes, jan = load_prices()
    tk2c, nome = load_fca()
    use, data = load_cvm()
    print("carregado", round(time.time() - t0))
    qs20 = quarters(QFIM, 20)
    q8 = qs20[-8:]
    comp = collections.defaultdict(list)
    raiz = collections.defaultdict(set)
    for t, c in tk2c.items():
        raiz[t[:4]].add(c)
    for tk in tinfo:                                        # tickers missing from FCA: 4-letter issuer root
        if tk not in tk2c and len(raiz.get(tk[:4], ())) == 1:
            tk2c[tk] = next(iter(raiz[tk[:4]]))
    for tk in tinfo:                                        # every quoted security of the company (classes priced
        if tk in tk2c:                                      # by their own ticker even if idle in the ADTV window)
            comp[tk2c[tk]].append(tk)
    cart = {r["ticker"]: r for r in csv.DictReader(open(ROOT / "dados" / "carteira_usada.csv", encoding="utf-8"), delimiter=";")}
    cart_cnpj = {tk2c.get(t) for t in cart}
    comp = {c: v for c, v in comp.items() if any(tinfo[t][2] >= jan[0] for t in v) or c in cart_cnpj}

    res, linhas_q = {}, []
    for cnpj, tks in sorted(comp.items()):
        e = Empresa(cnpj, use, data)
        rank = lambda t: (adtv[t], tinfo[t][2], [-ord(ch) for ch in t])   # volume, last trade, then alphabetical
        liq = max(tks, key=rank)
        cl = {"on": [t for t in tks if tinfo[t][1].startswith("ON")], "pn": [t for t in tks if tinfo[t][1].startswith("PN")]}
        rep = {k: (max(v, key=rank) if v else None) for k, v in cl.items()}
        r = {"cnpj": cnpj, "nome": nome.get(cnpj, ""), "ticker": liq, "tickers": sorted(tks), "adtv": adtv[liq],
             "marcas": [], "exclusao": None}
        res[cnpj] = r
        dq = QFIM
        # exclusions, in order: own chart of accounts, holding, no filing of the last period, < 8 quarters
        if dq not in e.f:
            r["exclusao"] = "sem_formulario_ultimo_periodo"; continue
        plano = e.plano(dq)
        if plano != "comum":
            r["exclusao"] = plano; continue
        at, part = e.bp(dq, "1"), e.bp(dq, "1.02.02.01")
        if at and part is not None and part / at >= 0.5:
            r["exclusao"] = "holding"; r["participacoes_sobre_ativo"] = part / at; continue
        serie, qmarks = {}, collections.defaultdict(set)          # quarter -> marks touching it
        for q in qs20:
            used = set()
            ll = e.lucro_12m(q, used); plc = e.pl_contr(q); a = e.acoes(q)
            serie[q] = {"ll12": ll, "plc": plc, "acoes": a}
            qmarks[q] |= used
        ok8 = all(serie[q]["ll12"] is not None and serie[q]["plc"] is not None and serie[q]["acoes"] for q in q8)
        if not ok8:
            r["exclusao"] = "menos_de_8_trimestres"; continue
        # prices per quarter
        prev_end = dict(zip(qs20, quarters(QFIM, 21)[:-1]))
        marcas = set()                                            # marks on the current multiples

        def mcap_at(a, upto, after, mark_ctx, marcas):
            tot, ok = 0.0, True                                  # every class is checked (marks independent of order)
            for k in ("on", "pn"):
                if a[k] <= 0:
                    continue
                t = rep[k]
                if t is None:
                    if a[k] <= 0.01 * (a["on"] + a["pn"]):           # e.g. a golden share: under 1% of the value
                        continue
                    marcas.add(("classe_sem_ticker", f"{k} {mark_ctx}")); ok = False; continue
                s = px[tinfo[t][0]]
                d, c = last_close(s, upto, after)
                if c is None:
                    if any(x <= after for x in s):               # traded before: no trade in this period is a mark
                        marcas.add(("classe_sem_negocio", f"{t} {mark_ctx}"))
                    ok = False; continue
                tot += c * a[k]
            return tot / 1000 if ok else None                    # R$ thousand

        for q in qs20:
            s = serie[q]
            s["mcap"] = mcap_at(s["acoes"], q, prev_end[q], iso(q), qmarks[q]) if s["acoes"] else None
            s["p_vp"] = s["mcap"] / s["plc"] if s["mcap"] and s["plc"] and s["plc"] > 0 else None
            s["p_l"] = s["mcap"] / s["ll12"] if s["mcap"] and s["ll12"] else None
        # share-count checks over the quarters with shares
        tots = {q: serie[q]["acoes"]["on"] + serie[q]["acoes"]["pn"] for q in qs20 if serie[q]["acoes"]}
        med_t = statistics.median([x for x in tots.values() if x]) if any(tots.values()) else 0
        mil_vezes = set()
        for q, t in tots.items():
            if t and med_t and (500 <= t / med_t <= 2000 or 500 <= med_t / t <= 2000):
                qmarks[q].add(("unidade_acoes_mil_vezes", iso(q))); mil_vezes.add(q)
        qq = sorted(tots)
        isins = {tinfo[t][0] for t in tks}
        def eventos(a, b, letras):
            return [(i, d) for i in isins for d, l in evt[i].items() if a < d <= b and l & set(letras)]
        for a, b in zip(qq, qq[1:]):
            if not tots[a] or not tots[b]:
                continue
            ratio = tots[b] / tots[a]
            if abs(ratio - 1) < 0.2 or a in mil_vezes or b in mil_vezes:   # pair already covered by mark (b)
                continue
            if not eventos(a, b, "BGXS"):
                qmarks[b].add(("acoes_mudam_sem_evento", f"{iso(a)}->{iso(b)} x{ratio:.3f}"))
        # current multiples
        a_now = serie[QFIM]["acoes"]
        mc_now = mcap_at(a_now, COT, QFIM, "cotacao", marcas)
        for i, d in eventos(QFIM, COT, "BGX"):
            marcas.add(("evento_acoes_pos_trimestre", f"{i} {iso(d)}"))
        ll, plc = serie[QFIM]["ll12"], serie[QFIM]["plc"]
        r["mcap_atual"] = mc_now
        cur_ok = not marcas and not qmarks[QFIM]                  # current multiples use the last quarter
        r["p_vp"] = mc_now / plc if cur_ok and mc_now and plc and plc > 0 else None
        r["p_l"] = mc_now / ll if cur_ok and mc_now and ll and ll > 0 else None
        r["roe"] = ll / plc if ll is not None and plc and plc > 0 else None
        r["ll12_positivo_8t"] = all(serie[q]["ll12"] > 0 for q in q8)

        def med(key, qs):
            v = [serie[q][key] for q in qs]
            if any(x is None for x in v):
                return None
            if key == "p_l" and any(serie[q]["ll12"] <= 0 for q in qs):
                return None                                      # n.s.
            return statistics.median(v)
        for q in q8:
            marcas |= qmarks[q]
        antigas = set().union(*[qmarks[q] for q in qs20 if q not in q8])
        valid20 = all(serie[q]["acoes"] and serie[q]["plc"] is not None and serie[q]["ll12"] is not None
                      for q in qs20) and not antigas
        valid8 = not any(qmarks[q] for q in q8)
        valid20 = valid20 and valid8
        r["med20_pl"] = med("p_l", qs20) if valid20 else None
        r["med8_pl"] = med("p_l", q8) if valid8 else None
        r["med20_pvp"] = med("p_vp", qs20) if valid20 else None
        r["med8_pvp"] = med("p_vp", q8) if valid8 else None
        r["dir_pl"] = direcao(r["p_l"], [r["med20_pl"], r["med8_pl"]])
        r["dir_pvp"] = direcao(r["p_vp"], [r["med20_pvp"], r["med8_pvp"]])
        r["direcao"] = combina([r["dir_pl"], r["dir_pvp"]])
        ref = r["med20_pvp"] if r["med20_pvp"] is not None else r["med8_pvp"]
        r["desconto_pvp"] = r["p_vp"] / ref - 1 if r["p_vp"] and ref else None
        r["unidade_acoes"] = e.unidade(qs20[::-1], set())
        r["marcas"] = sorted(f"{a}: {b}" for a, b in marcas)
        r["marcas_fora_da_janela"] = sorted(f"{a}: {b}" for a, b in antigas)
        for q in qs20:
            s = serie[q]
            linhas_q.append([cnpj, liq, iso(q), s["ll12"], s["plc"], (s["acoes"] or {}).get("on"), (s["acoes"] or {}).get("pn"),
                             s.get("mcap"), s.get("p_l"), s.get("p_vp")])
    print("calculado", round(time.time() - t0))

    # liquidity is an exclusion only for the candidate list; positions are triaged regardless
    universo = [r for r in res.values() if r["exclusao"] is None]
    cands = [r for r in universo if r["cnpj"] not in cart_cnpj and r["adtv"] >= PAR["liquidez_minima_brl"]
             and not r["marcas"] and r["direcao"] == "compra" and r["ll12_positivo_8t"]
             and r["roe"] is not None and r["roe"] >= PAR["roe_minimo"] and r["desconto_pvp"] is not None]
    cands.sort(key=lambda r: r["desconto_pvp"])
    a_conferir = sorted([r for r in universo if r["marcas"]], key=lambda r: -r["adtv"])

    # triage
    pesos = {t: float(v["peso"]) for t, v in cart.items() if v.get("peso")}
    if len(pesos) != len(cart):
        sys.exit("ERRO: rode carteira.py com fechamentos_carteira.csv antes (pesos ausentes)")
    entrega = {}
    for (c, dr), (v, kind, first) in use.items():
        if dr == iso(QFIM):
            entrega[c] = first
    tri = []
    for t, v in cart.items():
        c = tk2c.get(t); r = res.get(c, {})
        ua = ultima_analise(t)
        peso = pesos[t]
        desde = ua[1] if ua else QFIM
        s = px[tinfo[t][0]]
        ds = sorted(d for d in s if d <= COT)
        ds = [d for d in ds if d >= max([x for x in ds if x <= desde] or [desde])]
        ev = evt[tinfo[t][0]]
        saltos = [f"{iso(x)}->{iso(y)} {s[y] / s[x] - 1:+.1%}" for x, y in zip(ds, ds[1:])
                  if abs(s[y] / s[x] - 1) >= 0.2 and not (ev.get(y, set()) & set("BGX"))]
        motivos = []
        if peso >= 0.10 and ua is None:
            motivos.append((1, "posição de 10% ou mais sem análise pelo método: propor nível 2 (critério 1)"))
        if r.get("exclusao") is None and r.get("direcao") == "venda":
            motivos.append((2, "múltiplos com direção de venda (passo 1)"))
        if saltos:
            motivos.append((3, "salto de 20% ou mais num pregão desde " + iso(desde) + ": " + "; ".join(saltos)))
        if ua and ua[2] is not None and any((ua[2] < L) != (peso < L) for L in (0.02, 0.10)):
            motivos.append((4, f"peso cruzou 2% ou 10% (antes {ua[2]:.3f})"))
        if c in entrega and (ua is None or D(entrega[c]) > ua[1]):
            motivos.append((5, f"formulário de {iso(QFIM)} entregue em {entrega[c]} depois da última análise"))
        tri.append({"ticker": t, "cnpj": c, "peso": peso,
                    "natureza": "premissa própria (calculado sobre a posição informada pelo usuário)", "ultima_analise": ua[0] if ua else None,
                    "corte_ultima": iso(ua[1]) if ua else None, "peso_anterior": ua[2] if ua else None,
                    "motivo": motivos[0][0] if motivos else None, "detalhe": motivos[0][1] if motivos else "sem motivo",
                    "outros_motivos": [m[0] for m in motivos[1:]], "fora_do_universo": r.get("exclusao"),
                    "marcas": r.get("marcas", []), "direcao": r.get("direcao")})
    tri.sort(key=lambda x: (x["motivo"] or 9, -x["peso"]))

    excl = collections.Counter(r["exclusao"] for r in res.values())
    num = lambda x: None if x is None else float(x)
    NIVEL = ("p_l", "p_vp", "med20_pl", "med8_pl", "med20_pvp", "med8_pvp")

    def pick(r):
        """Model.json entry. Levels of the multiples on the share unit inferred from EPS (x1000 when the filing
        counts shares in thousands; None when undetermined); raw values (shares as filed) stay in
        varredura_empresas.json, and every comparison and the discount are unit-free."""
        d = {k: (num(r.get(k)) if isinstance(r.get(k), (int, float)) else r.get(k)) for k in
             ("ticker", "cnpj", "nome", "adtv", "roe", "desconto_pvp", "unidade_acoes", "marcas",
              "marcas_fora_da_janela", "direcao") + NIVEL}
        f = {"un": 1, "mil": 1000}.get(r.get("unidade_acoes"))
        for k in NIVEL:
            d[k] = None if d[k] is None or f is None else d[k] * f
        return d
    out = {
        "datas": {"cotacao": iso(COT), "trimestre": iso(QFIM), "corte": iso(CORTE),
                  "janela_liquidez": [iso(jan[0]), iso(jan[1])], "pregoes_janela": jan[2]},
        "fonte_cotacoes": "B3, séries históricas anuais COTAHIST (sem ajuste), https://bvmf.bmfbovespa.com.br/InstDados/SerHist/",
        "contagens": {"companhias": len(res), "universo": len(universo),
                      "universo_liquido": sum(r["adtv"] >= PAR["liquidez_minima_brl"] for r in universo),
                      "dados_a_conferir": len(a_conferir),
                      "dados_a_conferir_liquidas": sum(r["adtv"] >= PAR["liquidez_minima_brl"] for r in a_conferir),
                      "universo_liquido_sem_marca": sum(r["adtv"] >= PAR["liquidez_minima_brl"] and not r["marcas"] for r in universo),
                      "candidatas_total": len(cands),
                      **{f"excl__{k}": v for k, v in excl.items() if k}},
        "exclusoes": {k: sorted(r["ticker"] for r in res.values() if r["exclusao"] == k) for k in excl if k},
        "candidatas": [pick(r) for r in cands[:PAR["n_candidatas"]]],
        "candidatas_alem_do_limite": [r["ticker"] for r in cands[PAR["n_candidatas"]:]],
        "dados_a_conferir": [{"ticker": r["ticker"], "nome": r["nome"], "adtv": r["adtv"], "marcas": r["marcas"],
                              "liquida": r["adtv"] >= PAR["liquidez_minima_brl"]} for r in a_conferir],
        "triagem": tri,
    }
    m = json.load(open(ROOT / "dados" / "model.json", encoding="utf-8"))
    m["varredura"] = out
    json.dump(m, open(ROOT / "dados" / "model.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # full per-company result (comparison with the re-implementation) and quarterly series
    json.dump({c: {k: v for k, v in r.items()} for c, r in res.items()},
              open(F / "varredura_empresas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0, default=str)
    with open(F / "varredura_trimestres.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cnpj", "ticker", "trimestre", "ll12_mil", "pl_contr_mil", "acoes_on", "acoes_pn", "mcap_mil", "p_l", "p_vp"])
        w.writerows(linhas_q)
    print(json.dumps(out["contagens"], ensure_ascii=False))
    print("candidatas:", [(c["ticker"], round(c["desconto_pvp"], 3)) for c in out["candidatas"]])
    print("triagem:", [(t["ticker"], t["motivo"]) for t in tri])
    print("fim", round(time.time() - t0))


if __name__ == "__main__":
    {"cache": stage_cache, "fechamentos": stage_fechamentos, "calcula": stage_calcula}[STAGE]()
