"""Reads the user's portfolio workbook (path and layout in stock-picking/config.json) and writes a dated snapshot.

Usage: python3 scripts/carteira.py <output.csv> [<closes.csv>]
<closes.csv> (ticker;fechamento, decimal point) adds each position's value and weight over the whole equity portfolio;
every ticker of the snapshot must have a positive close, otherwise exit code 2.
Columns are located by header text, never by position; any structural change or invalid value stops with exit code 2.
Positions are user-provided data (rule 11): they never go into ficha.csv. No staleness check here: the skill asks the
user to confirm a position only when the number decides something (weight within 1 p.p. of a threshold, or a sell call).
"""
import csv, hashlib, json, re, sys, datetime as dt
from pathlib import Path
import openpyxl

# stock-picking root: first ancestor holding config.json (works from _modelo/ and from <ticker>/<pasta>/)
ROOT = next(p for p in Path(__file__).resolve().parents if (p / "config.json").exists())
CFG = json.load(open(ROOT / "config.json", encoding="utf-8"))["carteira"]
TICKER = re.compile(r"^[A-Z]{4}\d{1,2}$")
def fail(msg):
    """Stops with exit code 2 (structural change or invalid value); the skill shows the message and halts."""
    print(msg, file=sys.stderr)
    sys.exit(2)


EXCEL_ERRORS = {"#N/A", "#REF!", "#VALUE!", "#DIV/0!", "#NAME?", "#NUM!", "#NULL!"}


def resolve_path(win_path):
    """Maps the Windows path to the device_bash mount ($HOME/mnt/<parent folder>/<file>); falls back to the path itself."""
    p = Path(win_path.replace("\\", "/"))
    mounted = Path.home() / "mnt" / p.parent.name / p.name
    return mounted if mounted.exists() else Path(win_path)


def main(out, closes_path=None):
    src = resolve_path(CFG["caminho_windows"])
    raw = src.read_bytes()
    wb = openpyxl.load_workbook(src, data_only=True, read_only=True)
    if CFG["aba"] not in wb.sheetnames:
        fail(f"ERRO: aba '{CFG['aba']}' não existe; abas: {wb.sheetnames}")
    rows = list(wb[CFG["aba"]].iter_rows(values_only=True))

    # Header row: first row whose first non-empty cell is the configured label
    hdr_i = next((i for i, r in enumerate(rows) if r and r[0] is not None and str(r[0]).strip() == CFG["rotulo_cabecalho"]), None)
    if hdr_i is None:
        fail(f"ERRO: cabeçalho '{CFG['rotulo_cabecalho']}' não encontrado na coluna A")
    hdr = [str(c).strip() if c is not None else "" for c in rows[hdr_i]]
    idx, errors, warnings = {}, [], []
    for key, label in CFG["colunas"].items():
        hits = [j for j, h in enumerate(hdr) if h == label]
        if len(hits) != 1:
            errors.append(f"coluna '{label}' aparece {len(hits)} vez(es) no cabeçalho")
        else:
            idx[key] = hits[0]
    if errors:
        fail("ERRO: " + "; ".join(errors))

    out_rows, seen = [], set()
    for n, r in enumerate(rows[hdr_i + 1:], start=hdr_i + 2):
        first = r[0] if r else None
        if first is None or str(first).strip() == "":
            continue
        if str(first).strip() == CFG["rotulo_fim"]:
            break
        tk = str(r[idx["ticker"]]).strip().upper()
        tk = CFG["renomear"].get(tk, tk)
        q, pm = r[idx["quantidade"]], r[idx["preco_medio"]]
        for name, val in (("quantidade", q), ("preco_medio", pm)):
            if isinstance(val, str) and val.strip() in EXCEL_ERRORS:
                errors.append(f"linha {n} ({tk}): {name} com erro de fórmula {val}")
        if not TICKER.match(tk):
            errors.append(f"linha {n}: ticker inválido '{tk}'")
        if tk in seen:
            errors.append(f"linha {n}: ticker repetido {tk}")
        seen.add(tk)
        if not isinstance(q, (int, float)) or q <= 0:
            errors.append(f"linha {n} ({tk}): quantidade inválida {q!r}")
        elif abs(q - round(q)) > 1e-6:
            warnings.append(f"linha {n} ({tk}): quantidade fracionária {q}")
        else:
            q = int(round(q))  # drop float noise from spreadsheet sums (e.g. 12832.000000000005)
        if not isinstance(pm, (int, float)) or pm <= 0:
            errors.append(f"linha {n} ({tk}): preço médio inválido {pm!r}")
        out_rows.append((tk, q, pm))
    else:
        errors.append(f"rótulo de fim '{CFG['rotulo_fim']}' não encontrado")

    if not out_rows:
        errors.append("nenhuma posição lida")
    if errors:
        fail("ERRO:\n- " + "\n- ".join(errors))

    mtime = dt.datetime.fromtimestamp(src.stat().st_mtime)
    meta = {"arquivo": CFG["caminho_windows"], "sha256": hashlib.sha256(raw).hexdigest(),
            "modificado_em": mtime.isoformat(timespec="minutes")}
    header = ["ticker", "quantidade", "preco_medio", "arquivo", "sha256", "modificado_em"]
    extra = {}
    if closes_path:
        with open(closes_path, encoding="utf-8") as f:
            closes = {r["ticker"].strip().upper(): float(r["fechamento"]) for r in csv.DictReader(f, delimiter=";")}
        missing = [tk for tk, _, _ in out_rows if not closes.get(tk, 0) > 0]
        if missing:
            fail("ERRO: sem fechamento positivo para " + ", ".join(missing))
        values = {tk: q * closes[tk] for tk, q, _ in out_rows}
        total = sum(values.values())
        extra = {tk: [closes[tk], values[tk], values[tk] / total] for tk in values}
        header += ["fechamento", "valor", "peso"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        for tk, q, pm in out_rows:
            w.writerow([tk, q, pm, meta["arquivo"], meta["sha256"], meta["modificado_em"]] + extra.get(tk, []))
    print(f"{len(out_rows)} posições lidas; planilha modificada em {meta['modificado_em']}; gravado {out}")
    for x in warnings:
        print("AVISO:", x)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dados/carteira_usada.csv", sys.argv[2] if len(sys.argv) > 2 else None)
