// Formatting helpers for stock reports (palette, cover, cards, tables, header, footer).
// Taken from the Suzano v02 project. This file holds no report text and no report number:
// (brand color and logo, when present, come from dados/marca.json; see carregarMarca)
// every string and value shown in a document is passed in by the caller (see rastreio.js).
const fs = require("fs");
const {
  Document, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, ShadingType, BorderStyle, ImageRun, Header, Footer, PageNumber, LevelFormat,
  VerticalAlign, TabStopType, TableLayoutType,
} = require("docx");

// ---------- palette and page geometry (layout constants, not content)
const C = {
  BRAND: "0F4C3A",
  FOREST: "0F4C3A", LEAF: "2E8B57", MINT: "DCEFE3", AMBER: "E09F3E", AMBERL: "FBEFD9", AMBERD: "8A5A12",
  RUST: "B23A48", RUSTL: "F6E1E3", INK: "1F2A30", GREY: "6B757B", LIGHT: "F3F6F4", WHITE: "FFFFFF",
  COVER_SUB: "A8D5BA", CARD_LABEL: "D5EBDD",
};
const FONT = "Calibri";
const W = 9638; // content width in DXA (A4, 2 cm margins)

// ---------- company brand (optional): dados/marca.json, written by scripts/marca.py from the company's own results
// document. The brand color replaces the default green; semantic colors (premise amber, limitation rust) do not change.
// Fills that carry white text are darkened, keeping the hue, until white text reaches a 4.5:1 contrast; the exact
// brand color stays in the logo band of the cover and in the heading rule. Without marca.json, the default palette.
const hex2rgb = (h) => [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16));
const rgb2hex = (c) => c.map((v) => Math.max(0, Math.min(255, Math.round(v))).toString(16).padStart(2, "0")).join("").toUpperCase();
const mix = (h, k, t) => rgb2hex(hex2rgb(h).map((v, i) => v * (1 - t) + hex2rgb(k)[i] * t));   // t: share of k
const lum = (h) => { const [r, g, b] = hex2rgb(h).map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
const contraste = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05); };
let MARCA = null;
function carregarMarca(root) {
  const f = require("path").join(root, "dados", "marca.json");
  if (!fs.existsSync(f)) return null;
  const m = JSON.parse(fs.readFileSync(f, "utf8"));
  let fill = m.cor; let t = 0;
  while (contraste(fill, C.WHITE) < 4.5 && t < 0.9) { t += 0.05; fill = mix(m.cor, "000000", t); }
  Object.assign(C, { FOREST: fill, LEAF: fill, BRAND: m.cor, MINT: mix(m.cor, C.WHITE, 0.85),
    COVER_SUB: mix(fill, C.WHITE, 0.72), CARD_LABEL: mix(fill, C.WHITE, 0.78) });
  MARCA = { ...m, logoPath: require("path").join(root, m.logo) };
  return MARCA;
}

// Brazilian number format: comma decimal, period thousands, true minus sign
const br = (x, d = 1) => x.toLocaleString("de-DE", { minimumFractionDigits: d, maximumFractionDigits: d }).replace("-", "−");

// ---------- text
// Inline markup: **bold**
function runs(text, opts = {}) {
  const parts = String(text).split(/(\*\*[^*]+\*\*)/g).filter(Boolean);
  return parts.map((t) => t.startsWith("**")
    ? new TextRun({ text: t.slice(2, -2), bold: true, font: FONT, size: opts.size || 22, color: opts.color || C.INK })
    : new TextRun({ text: t, font: FONT, size: opts.size || 22, color: opts.color || C.INK, italics: opts.italics }));
}
const P = (text, o = {}) => new Paragraph({
  children: runs(text, o), spacing: { after: o.after ?? 140, line: 300 },
  alignment: o.align || AlignmentType.JUSTIFIED, keepNext: o.keepNext,
});
const H1 = (t, pageBreak = true) => new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: pageBreak, children: [new TextRun({ text: t })] });
const H2 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text: t })] });
const H3 = (t) => new Paragraph({ heading: HeadingLevel.HEADING_3, children: [new TextRun({ text: t })] });
const B = (text) => new Paragraph({ numbering: { reference: "bul", level: 0 }, children: runs(text), spacing: { after: 80, line: 290 } });
const SP = (n = 120) => new Paragraph({ spacing: { after: n }, children: [] });
const NOTE = (t) => new Paragraph({ spacing: { before: 60, after: 200 }, children: [new TextRun({ text: t, font: FONT, size: 16, color: C.GREY, italics: true })] });

// PNG image, scaled to widthPx keeping aspect ratio
function IMG(file, widthPx = 620) {
  const buf = fs.readFileSync(file);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  return new Paragraph({
    alignment: AlignmentType.CENTER, spacing: { before: 120, after: 200 }, keepLines: true,
    children: [new ImageRun({ type: "png", data: buf, transformation: { width: widthPx, height: Math.round(widthPx * h / w) } })],
  });
}

// ---------- borders
const noBorder = { style: BorderStyle.NONE, size: 0, color: C.WHITE };
const noBorders = { top: noBorder, bottom: noBorder, left: noBorder, right: noBorder };
const thin = { style: BorderStyle.SINGLE, size: 4, color: "C9D3CE" };
const thinBorders = { top: thin, bottom: thin, left: thin, right: thin };

// ---------- callout box. Kinds follow project rule 6 (reported fact, third-party projection, own premise)
const BOX_KINDS = () => ({
  FATO: [C.MINT, C.FOREST, "FATO REPORTADO"],
  TERCEIRO: [C.LIGHT, C.LEAF, "PROJEÇÃO DE TERCEIRO"],
  PREMISSA: [C.AMBERL, C.AMBERD, "PREMISSA PRÓPRIA"],
  CALCULO: [C.LIGHT, C.INK, "CÁLCULO DO MODELO"],
  LIMITE: [C.RUSTL, C.RUST, "LIMITAÇÃO"],
});
function BOX(kind, title, paras) {
  const cfg = BOX_KINDS()[kind];
  const left = { style: BorderStyle.SINGLE, size: 24, color: cfg[1] };
  return new Table({
    width: { size: W, type: WidthType.DXA }, columnWidths: [W],
    rows: [new TableRow({ children: [new TableCell({
      width: { size: W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: cfg[0], color: "auto" },
      borders: { ...noBorders, left }, margins: { top: 140, bottom: 140, left: 220, right: 220 },
      children: [
        new Paragraph({ spacing: { after: 80 }, children: [
          new TextRun({ text: cfg[2] + (title ? " · " : ""), bold: true, font: FONT, size: 18, color: cfg[1] }),
          new TextRun({ text: title || "", bold: true, font: FONT, size: 20, color: C.INK })] }),
        ...paras.map((t) => new Paragraph({ children: runs(t, { size: 21 }), spacing: { after: 60, line: 280 } })),
      ] })] })],
  });
}

// ---------- data table: header row + body; widths in DXA summing to W
// opts.left: column indexes aligned left (col 0 always left); opts.highlight(rowIdx) -> bool
// opts.fixed: fixed layout, so Word keeps the given widths instead of autofitting to long unbreakable strings (URLs)
function TBL(header, rows, widths, opts = {}) {
  const align = (i) => ((i === 0 || (opts.left || []).includes(i)) ? AlignmentType.LEFT : AlignmentType.CENTER);
  const cell = (txt, i, rIdx) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders: thinBorders, verticalAlign: VerticalAlign.CENTER,
    shading: { type: ShadingType.CLEAR, color: "auto", fill: opts.highlight && opts.highlight(rIdx) ? C.MINT : (rIdx % 2 ? C.LIGHT : C.WHITE) },
    margins: { top: 70, bottom: 70, left: 110, right: 110 },
    children: [new Paragraph({ alignment: align(i), children: runs(String(txt), { size: 19 }) })],
  });
  const head = new TableRow({ tableHeader: true, children: header.map((h, i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, borders: thinBorders, verticalAlign: VerticalAlign.CENTER,
    shading: { type: ShadingType.CLEAR, color: "auto", fill: C.FOREST }, margins: { top: 80, bottom: 80, left: 110, right: 110 },
    children: [new Paragraph({ alignment: align(i), children: [new TextRun({ text: h, bold: true, color: C.WHITE, font: FONT, size: 19 })] })],
  })) });
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths,
    ...(opts.fixed ? { layout: TableLayoutType.FIXED } : {}),
    rows: [head, ...rows.map((r, ri) => new TableRow({ cantSplit: true, children: r.map((c, i) => cell(c, i, ri)) }))] });
}

// ---------- KPI cards row: items = [[value, label], ...]
function CARDS(items, fill = C.FOREST) {
  const w = Math.floor(W / items.length);
  const widths = items.map((_, i) => (i === items.length - 1 ? W - w * (items.length - 1) : w));
  const side = { style: BorderStyle.SINGLE, size: 12, color: C.WHITE };
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: widths, rows: [new TableRow({ children: items.map(([v, l], i) => new TableCell({
    width: { size: widths[i], type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill, color: "auto" },
    borders: { top: noBorder, bottom: noBorder, left: side, right: side },
    margins: { top: 180, bottom: 180, left: 120, right: 120 },
    children: [
      new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: v, bold: true, size: 36, color: C.WHITE, font: FONT })] }),
      new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: l, size: 17, color: C.CARD_LABEL, font: FONT })] }),
    ] })) })] });
}

// ---------- cover block: { kicker, title, subtitle, lede }
// With a brand loaded, a first band in the exact brand color carries the logo: always 40 px high, left-aligned
// with the cover text (width follows the logo's aspect ratio, capped at 300 px).
const LOGO_ALTURA = 40, LOGO_LARGURA_MAX = 300;
function logoBand() {
  const buf = fs.readFileSync(MARCA.logoPath);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  let height = LOGO_ALTURA, width = Math.round(LOGO_ALTURA * w / h);
  if (width > LOGO_LARGURA_MAX) { width = LOGO_LARGURA_MAX; height = Math.round(width * h / w); }
  return new TableRow({ children: [new TableCell({
    width: { size: W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: C.BRAND, color: "auto" }, borders: noBorders,
    margins: { top: 300, bottom: 300, left: 500, right: 500 },
    children: [new Paragraph({ children: [new ImageRun({ type: "png", data: buf, transformation: { width, height } })] })],
  })] });
}
function COVER({ kicker, title, subtitle, lede }) {
  return new Table({ width: { size: W, type: WidthType.DXA }, columnWidths: [W], rows: [...(MARCA ? [logoBand()] : []), new TableRow({ children: [new TableCell({
    width: { size: W, type: WidthType.DXA }, shading: { type: ShadingType.CLEAR, fill: C.FOREST, color: "auto" }, borders: noBorders,
    margins: { top: 900, bottom: 900, left: 500, right: 500 },
    children: [
      new Paragraph({ children: [new TextRun({ text: kicker, color: C.COVER_SUB, size: 18, bold: true, font: FONT })], spacing: { after: 400 } }),
      new Paragraph({ children: [new TextRun({ text: title, color: C.WHITE, size: 80, bold: true, font: FONT })] }),
      new Paragraph({ children: [new TextRun({ text: subtitle, color: C.COVER_SUB, size: 30, font: FONT })], spacing: { after: 500 } }),
      new Paragraph({ children: [new TextRun({ text: lede, color: C.WHITE, size: 26, font: FONT })], spacing: { after: 200, line: 340 } }),
    ] })] })] });
}

// ---------- document: styles, bullet numbering, A4 page, header and footer (first page clean)
// { title, headerLeft, headerRight, footerText, children }
function makeDoc({ title, headerLeft, headerRight, footerText, children }) {
  return new Document({
    creator: "Suzano v02", title,
    styles: {
      default: { document: { run: { font: FONT, size: 22, color: C.INK } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 40, bold: true, color: C.FOREST },
          paragraph: { spacing: { before: 360, after: 280 }, keepNext: true, outlineLevel: 0,
            border: { bottom: { style: BorderStyle.SINGLE, size: 18, color: MARCA ? C.BRAND : C.AMBER, space: 6 } } } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 28, bold: true, color: C.LEAF },
          paragraph: { spacing: { before: 320, after: 140 }, keepNext: true, outlineLevel: 1 } },
        { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { font: FONT, size: 24, bold: true, color: C.INK },
          paragraph: { spacing: { before: 220, after: 100 }, keepNext: true, outlineLevel: 2 } },
      ],
    },
    numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "■", alignment: AlignmentType.LEFT,
      style: { paragraph: { indent: { left: 500, hanging: 300 } }, run: { color: C.LEAF, size: 16 } } }] }] },
    sections: [{
      properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } }, titlePage: true },
      headers: {
        default: new Header({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: W }],
          border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: C.MINT, space: 4 } },
          children: [new TextRun({ text: headerLeft, size: 16, color: C.GREY, font: FONT }),
            new TextRun({ text: "\t" + headerRight, size: 16, color: C.GREY, font: FONT })] })] }),
        first: new Header({ children: [new Paragraph({ children: [] })] }),
      },
      footers: {
        default: new Footer({ children: [new Paragraph({ tabStops: [{ type: TabStopType.RIGHT, position: W }], children: [
          new TextRun({ text: footerText, size: 15, color: C.GREY, font: FONT }),
          new TextRun({ children: ["\t", PageNumber.CURRENT], size: 18, bold: true, color: C.FOREST, font: FONT })] })] }),
        first: new Footer({ children: [new Paragraph({ children: [] })] }),
      },
      children,
    }],
  });
}

module.exports = { C, FONT, W, br, carregarMarca, contraste, runs, P, H1, H2, H3, B, SP, NOTE, IMG, BOX, TBL, CARDS, COVER, makeDoc,
  noBorders, thinBorders };
