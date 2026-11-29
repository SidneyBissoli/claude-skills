# Incorporadoras (fluxo ao acionista da carteira e do banco de terrenos)

Lido no nível 2 de incorporadora, a partir da etapa 0.

Testado na EVEN3 n2-2026-11 (nov/2026). Regras de estrutura, decididas sem perguntar:
- Base consolidada, a mesma do balanço (dívida, recebíveis, custo a incorrer, terrenos). Estoque inicial pela receita líquida do estoque consolidado (quadro da margem do estoque no release), não pelo VGV % Even; a VSO % Even entra como taxa; banco de terrenos convertido por k = receita líquida do estoque consolidado ÷ VGV % Even do estoque. Misturar VGV % Even com balanço consolidado e ainda deduzir não controladores conta duas vezes a parte dos sócios.
- Fluxo do estoque = receita das vendas − cronograma de custo a incorrer (vendido ou não). Margem do estoque e margem REF ficam só como conferência por construção.
- Margens sem encargos financeiros, com todos os juros explícitos. Dívida de produção é operacional, com fluxo explícito; lançamentos novos com dívida de produção na proporção atual (SFH ÷ custo a incorrer total).
- Terreno já no balanço é custo afundado: custo em caixa do lançamento = (1 − margem) × receita − terreno contábil por unidade de receita do banco de terrenos; terrenos a pagar pelo cronograma do ITR. Adiantamentos a fornecedores classificados no estoque: ativo na data-base (já pagos e ainda no custo a incorrer).
- Preço, custo, terrenos a pagar, recebíveis e G&A pelo mesmo índice; o valor vendido segue reajustado até o recebimento (contratos corrigidos até as chaves). Recebimento da unidade = max(trimestre da venda, trimestre da entrega).
- Impostos (RET, lucro presumido) em regime de caixa sobre os recebimentos; o IR diferido não entra à parte; no terminal, deduzir os impostos sobre o que resta a receber. A razão IR/CS ÷ receita bruta pode incluir imposto sobre receita financeira: dizer isso ao usuário.
- Não controladores: fração aplicada só aos fluxos das sociedades operacionais, antes do CRI corporativo, do G&A e do caixa da controladora.
- Valor terminal contábil: o percentual de conclusão deixa de fora o resultado a apropriar das unidades vendidas, e o prazo de obra passa a mover o valor por esse artefato; apresentar como decisão. Dívida não amortizada até o fim do horizonte entra inteira no terminal (atenção a parcelas semestrais no último trimestre).
- Outros ativos e passivos residuais: circulantes na data-base, não circulantes no terminal (créditos com partes relacionadas e investimentos em SPEs não consolidadas não se realizam na data-base).
- Ações sujeitas a obrigação de recompra cujo passivo já está deduzido: tratar como tesouraria; do contrário o desembolso e as ações contam juntos.
- Riscos próprios do setor (etapa 5):
  - Reforma tributária. Pela LC 214/2025, a incorporação com opção pelo RET efetivada antes de 01/01/2029 mantém IBS e CBS em 2,08% da receita recebida (art. 485). Depois, vale o regime regular: alíquotas reduzidas em 50% (art. 261), com redutor de ajuste e créditos. As alíquotas de referência ainda não foram fixadas pelo Senado, então o efeito é por ponto percentual sobre os lançamentos a partir de 1T29.
  - Distratos. Taxa de 12 meses = distratos ÷ (vendas líquidas + distratos), em % da companhia. Aplica-se aos recebíveis a vencer, com a unidade de volta ao estoque pelo mesmo valor; ignorar a multa retida deixa a leitura conservadora.
  - Juros pós-chaves: teto de um ano à taxa máxima sobre os recebíveis de unidades concluídas.
  - Caixa retido rendendo o CDI: reduz o valor quando o CDI fica abaixo do Ke.
  - Escritura de debêntures que lastreia um CRI: raramente está no IPE; o prospecto da oferta pública transcreve as hipóteses de vencimento e traz a escritura em anexo. Ele fica no site do coordenador: Itaú em `ww69.itau.com.br/fileserver/Prospectos/`, XP em `ofertaspublicas.xpi.com.br`. A XP bloqueia download pelo shell; o WebFetch com `offset` lê o PDF em partes.
- Vantagem competitiva: concentração por padrão e por cidade; banco de terrenos em anos de vendas; VSO contra pares nos períodos que cada um publica (as definições diferem; diga isso).
