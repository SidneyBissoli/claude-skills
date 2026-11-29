#!/usr/bin/env python3
"""Brand color and logo for the report, taken from the company's own results document.

Reads dados/marca.json:
  {"pdf": "dados/fontes/<file>.pdf", "pagina": 1, "largura_px": 2000,
   "recorte_logo": [x0, y0, x1, y1],      # logo box, in pixels of the page rendered at largura_px; its top-left
                                          # pixel must be the logo's background (brand color or white)
   "ponto_cor": [x, y],                   # pixel whose color is the brand color (flat background)
   "fonte": "...", "url": "..."}          # document the color and logo come from
Renders the page (pdftoppm), writes dados/fontes/marca/logo.png and adds "cor" (hex) and "logo" to dados/marca.json.
"""
import json, pathlib, subprocess, tempfile
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parents[1]
CFG = ROOT / "dados" / "marca.json"
m = json.loads(CFG.read_text(encoding="utf-8"))
with tempfile.TemporaryDirectory() as td:
    subprocess.run(["pdftoppm", "-f", str(m["pagina"]), "-l", str(m["pagina"]), "-scale-to-x", str(m["largura_px"]),
                    "-scale-to-y", "-1", "-png", str(ROOT / m["pdf"]), f"{td}/p"], check=True, capture_output=True)
    img = Image.open(next(pathlib.Path(td).glob("p*.png"))).convert("RGB")
    r, g, b = img.getpixel(tuple(m["ponto_cor"]))
    out = ROOT / "dados" / "fontes" / "marca" / "logo.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    logo = img.crop(tuple(m["recorte_logo"]))
    # trim to the pixels that differ from the logo's own background (the crop's top-left pixel: the brand color when
    # the logo sits on it, white when it sits on a white page), then add a uniform margin of that background
    # (12% of the logo height), so every company's logo is printed at the same glyph height whatever the crop box
    from PIL import ImageChops
    bg = logo.getpixel((0, 0))
    diff = ImageChops.difference(logo, Image.new("RGB", logo.size, bg)).convert("L").point(lambda v: 255 if v > 40 else 0)
    box = diff.getbbox()
    if box:
        logo = logo.crop(box)
        pad = max(2, round(logo.size[1] * 0.12))
        framed = Image.new("RGB", (logo.size[0] + 2 * pad, logo.size[1] + 2 * pad), bg)
        framed.paste(logo, (pad, pad)); logo = framed
    logo.save(out)
m["cor"] = f"{r:02X}{g:02X}{b:02X}"
m["logo"] = "dados/fontes/marca/logo.png"
CFG.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
print(m["cor"], img.size)
