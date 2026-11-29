// Level-0 report (B3 sweep). Every number is read from dados/model.json (block 'varredura' and 'parametros')
// through rastreio.js; the ficha is empty at level 0, so the verifier's ficha lists stay empty.
// Run: export NODE_PATH=/opt/cowork-node-tools/node_modules && node scripts/relatorio_n0.js
const path = require("path");
const fs = require("fs");
const { Packer } = require("docx");
const S = require("./estilo.js");
const ROOT = path.resolve(__dirname, "..");
S.carregarMarca(ROOT);                                      // no marca.json at level 0: default palette
const R = require("./rastreio.js").criar(ROOT);
const { P, H1, H2, B, SP, NOTE, BOX, TBL, CARDS, COVER, makeDoc } = S;

const V = R.M.varredura;
const base = "m:varredura";
const L = (txt, p) => `${txt} ${R.rotulo(p)}`;
const n0 = (p) => R.num(p, 0);
const mi = (p, d = 1) => R.q(p, { scale: 1e-6, dec: d });  // R$ -> R$ milhões
const isNum = (x) => typeof x === "number";
const cell = (p, fmt) => (isNum(R.get_raw(p)) ? fmt(p) : "—");
R.get_raw = (p) => { let x = R.M; for (const k of p.slice(2).split(".")) { if (x == null) return undefined; x = x[k]; } return x; };
const lista = (xs) => (xs.length > 1 ? xs.slice(0, -1).join(", ") + " e " + xs[xs.length - 1] : xs[0] || "nenhuma");

const MARCA_NOME = {
  lucro_3_11_inconsistente: "lucro (3.11) inconsistente, sem resolução unívoca",
  unidade_acoes_mil_vezes: "unidade das ações muda cerca de mil vezes",
  acoes_mudam_sem_evento: "ações mudam sem marcador de evento",
  classe_sem_ticker: "classe de ações sem ticker",
  classe_sem_negocio: "classe sem negócio no período",
  evento_acoes_pos_trimestre: "evento sobre a base de ações depois do trimestre",
};
const MOTIVO_NOME = {
  1: "posição de dez por cento ou mais sem análise pelo método: proposta de nível 2 (primeiro critério de escalada)",
  2: "múltiplos com direção de venda (primeiro passo da leitura do nível 1)",
  3: "salto de cotação de vinte por cento ou mais num pregão desde a última análise",
  4: "peso cruzou dois ou dez por cento desde a última análise",
  5: "formulário novo entregue depois da última análise",
};
const EXCL_NOME = {
  banco: "Bancos (plano de contas próprio)",
  seguradora: "Seguradoras com plano de contas próprio",
  holding: "Holdings (participações de metade ou mais do ativo)",
  sem_formulario_ultimo_periodo: "Sem o ITR de 30/09/2026 entregue até a data de corte",
  menos_de_8_trimestres: "Menos de oito trimestres de formulários",
};
const ORDEM_EXCL = ["sem_formulario_ultimo_periodo", "banco", "seguradora", "holding", "menos_de_8_trimestres"];

const tri = V.triagem;
const porMotivo = (k) => tri.filter((t) => t.motivo === k).map((t) => t.ticker);
const kids = [];
kids.push(COVER({
  kicker: "VARREDURA DA B3 · NÍVEL 0 · DATA DE CORTE 23/11/2026 · USO PRÓPRIO",
  title: "Nível 0 · novembro de 2026",
  subtitle: "Candidatas a compra fora da carteira e triagem das posições",
  lede: `Lista para o nível 1, sem leitura de compra ou de venda. Candidatas: ${lista(V.candidatas.map((c) => c.ticker))}. ` +
    `Triagem: proposta de nível 2 para ${lista(porMotivo(1))}; ` +
    (porMotivo(2).length ? `múltiplos com direção de venda em ${lista(porMotivo(2))}.` : "nenhuma posição com múltiplos em direção de venda calculável sem dado marcado."),
}));
kids.push(SP(240));
kids.push(CARDS([
  [n0(`${base}.contagens.universo`), "Companhias no universo " + R.rotulo(`${base}.contagens.universo`)],
  [n0(`${base}.contagens.universo_liquido_sem_marca`), "Líquidas e sem marca de dados " + R.rotulo(`${base}.contagens.universo_liquido_sem_marca`)],
  [n0(`${base}.contagens.candidatas_total`), "Atendem a todos os critérios de compra " + R.rotulo(`${base}.contagens.candidatas_total`)],
  [n0(`${base}.contagens.dados_a_conferir_liquidas`), "Líquidas com dados a conferir " + R.rotulo(`${base}.contagens.dados_a_conferir_liquidas`)],
]));
kids.push(NOTE(R.legenda + ". Cotação: fechamento de 19/11/2026, último pregão antes da data de corte (20/11/2026 sem pregão)."));

// 1. Universe and exclusions
kids.push(H1("1. Universo e exclusões"));
kids.push(P(`A varredura parte de ${L(n0(`${base}.contagens.companhias`), `${base}.contagens.companhias`)} companhias com ações à vista na B3 negociadas entre 20/08/2026 e 19/11/2026 (${n0(`${base}.datas.pregoes_janela`)} pregões), ligadas ao CNPJ pelo Formulário Cadastral da CVM, mais as companhias da carteira. Units não formam linha própria: a liquidez de cada companhia é a do seu papel mais líquido, unit incluída.`));
kids.push(TBL(["Motivo da exclusão", "Companhias"],
  ORDEM_EXCL.filter((k) => isNum(V.contagens["excl__" + k])).map((k) => [EXCL_NOME[k], n0(`${base}.contagens.excl__${k}`)]),
  [7600, 2038]));
kids.push(NOTE(`Bancos: ${lista(V.exclusoes.banco || [])}. Seguradoras: ${lista(V.exclusoes.seguradora || [])}. Holdings: ${lista(V.exclusoes.holding || [])}. Sem ITR: ${lista(V.exclusoes.sem_formulario_ultimo_periodo || [])}. Menos de oito trimestres: ${lista(V.exclusoes.menos_de_8_trimestres || [])}.`));
kids.push(P(`Ficam ${L(n0(`${base}.contagens.universo`), `${base}.contagens.universo`)} companhias, das quais ${L(n0(`${base}.contagens.universo_liquido`), `${base}.contagens.universo_liquido`)} com volume médio diário de ao menos R$ ${L(mi("m:parametros.liquidez_minima_brl.valor"), "m:parametros.liquidez_minima_brl.valor")} milhão e ${L(n0(`${base}.contagens.universo_liquido_sem_marca`), `${base}.contagens.universo_liquido_sem_marca`)} delas sem marca de dados.`));

// 2. Candidates
kids.push(H1("2. Candidatas a compra"));
kids.push(P(`Critérios, fixados antes da coleta: P/L e P/VP abaixo das medianas válidas de vinte e de oito trimestres (primeiro passo da leitura do nível 1); lucro dos controladores de 12 meses positivo nos oito trimestres; ROE de 12 meses de ao menos ${L(R.pct("m:parametros.roe_minimo.valor", 0), "m:parametros.roe_minimo.valor")}; liquidez mínima; sem marca de dados; fora da carteira. Ordem: desconto do P/VP sobre a mediana de vinte trimestres (oito, se a de vinte não for válida). Atendem aos critérios ${L(n0(`${base}.contagens.candidatas_total`), `${base}.contagens.candidatas_total`)} companhias; as ${L(n0("m:parametros.n_candidatas.valor"), "m:parametros.n_candidatas.valor")} primeiras formam a lista.`));
const c = (i, k, fmt) => cell(`${base}.candidatas.${i}.${k}`, fmt);
kids.push(TBL(["Ticker", "Companhia", "P/L atual · 20t · 8t", "P/VP atual · 20t · 8t", "ROE", "Desconto P/VP", "Liquidez (R$ mi/dia)"],
  V.candidatas.map((x, i) => [x.ticker, x.nome,
    [c(i, "p_l", (p) => R.num(p, 1)), c(i, "med20_pl", (p) => R.num(p, 1)), c(i, "med8_pl", (p) => R.num(p, 1))].join(" · "),
    [c(i, "p_vp", (p) => R.num(p, 2)), c(i, "med20_pvp", (p) => R.num(p, 2)), c(i, "med8_pvp", (p) => R.num(p, 2))].join(" · "),
    c(i, "roe", (p) => R.pct(p, 1)), c(i, "desconto_pvp", (p) => R.spct(p, 1)), c(i, "adtv", (p) => mi(p, 1))]),
  [950, 2150, 1700, 1700, 900, 1100, 1138]));
kids.push(NOTE(`Valores ${R.rotulo(`${base}.candidatas.0.p_l`)}, calculados pelo script sobre a COTAHIST e os Dados Abertos da CVM. "—": mediana não válida (histórico de preço ou de formulários menor que a janela, lucro de 12 meses não positivo em algum trimestre dela, no caso do P/L, ou marca de dados anterior à janela de oito trimestres). Além do limite, na ordem: ${lista(V.candidatas_alem_do_limite)}.`));
kids.push(BOX("LIMITE", "o que a lista não diz", [
  "A lista não é leitura de compra. Os números das candidatas não passaram por conferência linha a linha; o nível 1 refaz a ficha desde a fonte. O múltiplo baixo contra a própria história pode refletir lucro que não se repete, mudança do negócio ou a queda geral de 26/10/2026, que o nível 1 separa.",
]));

// 3. Data to check
kids.push(H1("3. Dados a conferir"));
const liq = V.dados_a_conferir.filter((x) => x.liquida);
kids.push(P(`Companhias com marca de dados num trimestre da janela de oito ou no múltiplo atual ficam fora da ordenação: ${L(n0(`${base}.contagens.dados_a_conferir`), `${base}.contagens.dados_a_conferir`)} no universo, ${L(n0(`${base}.contagens.dados_a_conferir_liquidas`), `${base}.contagens.dados_a_conferir_liquidas`)} delas líquidas, listadas abaixo por liquidez. O nível 0 não corrige dado: a correção é do nível 1, se a companhia for escolhida. Marca anterior à janela de oito trimestres só invalida a mediana de vinte trimestres.`));
kids.push(TBL(["Ticker", "Companhia", "Marcas"],
  liq.map((x) => [x.ticker, x.nome, [...new Set(x.marcas.map((m) => m.split(":")[0]))].map((k) => MARCA_NOME[k] || k).join("; ")]),
  [1000, 3400, 5238]));

// 4. Portfolio triage
kids.push(H1("4. Triagem da carteira"));
kids.push(P("Ordem de prioridade dos níveis 1 da carteira, no primeiro motivo que se aplica a cada posição; dentro do mesmo motivo, por peso. Peso calculado com os fechamentos de 19/11/2026 sobre a carteira de ações. Posições fora do universo (bancos, seguradoras com plano próprio e holdings) não têm o motivo dos múltiplos, que não se calcula para elas."));
kids.push(TBL(["Ticker", "Peso", "Última análise (corte)", "Motivo", "Outros motivos"],
  tri.map((t, i) => [t.ticker, L(R.pct(`${base}.triagem.${i}.peso`, 1), `${base}.triagem.${i}.peso`),
    t.corte_ultima ? t.corte_ultima.split("-").reverse().join("/") : "nenhuma",
    t.motivo ? MOTIVO_NOME[t.motivo] : "sem motivo" + (t.fora_do_universo ? ` (fora do universo: ${t.fora_do_universo})` : ""),
    [...t.outros_motivos.map((k) => MOTIVO_NOME[k].split(":")[0]), ...(t.marcas.length ? ["dados a conferir (seção 3): a direção dos múltiplos depende deles"] : [])].join("; ") || "—"]),
  [950, 1000, 1500, 4000, 2188]));

// 5. Limitations
kids.push(H1("5. Limitações"));
kids.push(B(`Fonte das cotações: séries históricas anuais da B3 (COTAHIST), sem ajuste por proventos ou eventos; o múltiplo usa a cotação e as ações do mesmo trimestre. Desdobramento, bonificação e grupamento são reconhecidos pelos marcadores de evento da própria série.`));
kids.push(B(`Companhias sem o ITR de 30/09/2026 na data de corte ficam fora (${L(n0(`${base}.contagens.excl__sem_formulario_ultimo_periodo`), `${base}.contagens.excl__sem_formulario_ultimo_periodo`)}), incluídas as de exercício social com trimestres fora das datas-padrão.`));
kids.push(B("Erros de preenchimento dos Dados Abertos da CVM na conta 3.11 são resolvidos pela regra da skill só quando não há ambiguidade (controladores e não controladores zerados sem participação de não controladores; sinal dos não controladores invertido); os demais são marca. Decisão do usuário em 23/11/2026."));
kids.push(B("Aumento de capital, incorporação ou oferta de ações sem marcador de evento na série da B3 aparece como \"ações mudam sem marcador de evento\": a marca não distingue esse caso de um erro de preenchimento."));
kids.push(B("Troca de código ISIN de um ticker encurta o histórico de preço; a mediana de vinte trimestres fica não válida e vale a de oito."));
kids.push(B("Unidade das ações (unidades ou milhares) inferida pelo lucro por ação do próprio formulário, só para o nível dos múltiplos mostrados; as listas não dependem dela."));

// 6. Sources
kids.push(H1("6. Fontes"));
kids.push(TBL(["Fonte", "Endereço"], [
  ["B3, séries históricas anuais COTAHIST (cópias em dados/fontes/cotahist)", "https://bvmf.bmfbovespa.com.br/InstDados/SerHist/"],
  ["CVM, Dados Abertos, ITR (cópias em dados/fontes/cvm)", "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/ITR/DADOS/"],
  ["CVM, Dados Abertos, DFP (cópias em dados/fontes/cvm)", "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/DFP/DADOS/"],
  ["CVM, Dados Abertos, Formulário Cadastral (FCA)", "https://dados.cvm.gov.br/dados/CIA_ABERTA/DOC/FCA/DADOS/"],
  ["Planilha de carteira do usuário (retrato em dados/carteira_usada.csv)", "arquivo local, lido por carteira.py"],
], [5200, 4438]));

const doc = makeDoc({
  title: "Nível 0 · varredura da B3 · novembro de 2026",
  headerLeft: "Varredura da B3 · nível 0", headerRight: "Data de corte 23/11/2026",
  footerText: "Uso próprio. Não é recomendação de investimento.", children: kids,
});
Packer.toBuffer(doc).then((buf) => {
  const out = path.join(ROOT, "saidas", "01-varredura.docx");
  fs.writeFileSync(out, buf);
  console.log("gravado", out, "·", R.gravar("numeros_relatorio.json"));
});
