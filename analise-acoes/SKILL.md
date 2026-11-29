---
name: "analise-acoes"
description: "Análise rastreável de ações da B3, de compra e de venda: varredura do mercado e triagem da carteira (nível 0), posicionamento rápido de uma ação (nível 1) e análise completa em sete sessões (nível 2), com ficha de fatos, conferência independente, modelo e verificador de números. Use para varrer a B3, analisar, atualizar ou se posicionar sobre uma ação, na carteira ou fora dela."
---

# Análise de ações rastreável

Objetivo: posicionamento (COMPRA, MANUTENÇÃO ou VENDA) sobre ações da B3, na carteira do usuário ou fora dela, em que todo número tem fonte com url e localizador ou sai do modelo, e em que o esforço vai para a premissa que decide a recomendação. O método serve tanto à compra quanto à venda: para ticker fora da carteira, COMPRA quer dizer abrir posição.

Onde está cada coisa, em `C:\dev\finance\stock-picking\` (no shell do computador, `$HOME/mnt/stock-picking/`):
- Este arquivo: níveis, carteira, preparação, regras invariantes, independência e fim de sessão.
- `_metodo\`: as regras de cada nível e de cada tarefa, lidas quando a etapa pede (tabela abaixo). `_metodo\CHANGELOG.md` registra cada mudança, neste arquivo ou em `_metodo\`.
- `_modelo\`: pasta-modelo com os scripts testados.
- `config.json`: caminho e leitura da planilha de carteira; parâmetros do nível 0.
- `metodo-analise-acoes.md`: histórico e justificativas das regras, com as lições de cada execução. Não é instrução: quando divergir deste arquivo ou de `_metodo\`, valem estes.

| Arquivo de `_metodo\` | Quando ler |
|---|---|
| `nivel0.md`, `nivel1.md`, `nivel2.md` | No início da sessão do nível |
| `coleta-e-definicoes.md` | Antes de coletar (rota de coleta, proventos, múltiplos, pares, bancos, seguradoras, holdings, erros dos Dados Abertos) |
| `consenso.md` | Antes de coletar o consenso de preço-alvo |
| `conferencia.md` | Antes de chamar os subagentes de conferência ou de verificação |
| `recomendacao.md`, `revisor-cetico.md`, `setores\<setor>.md` | No nível 2, nas etapas listadas no início de `nivel2.md` (setores hoje: `incorporadoras.md`) |
| `scripts.md` | Antes de rodar ou alterar um script; identidade visual do relatório |
| `ambiente.md` | Antes do primeiro comando no shell do computador |

Subagente que roda no container recebe cópias (`device_stage_files`) dos arquivos de `_metodo\` que o prompt dele cita.

## 1. Níveis e escalada

- **Nível 0 — varredura** (`nivel0.md`). Uma sessão, a cada período de formulários entregues ou a pedido: candidatas a compra fora da carteira e triagem da carteira (ordem de prioridade dos níveis 1). Não dá leitura nem move posição.
- **Nível 1 — posicionamento rápido** (`nivel1.md`). Uma sessão. Padrão para todas as ações da carteira, a cada resultado trimestral, e para as candidatas do nível 0 que o usuário escolher. Nos testes, de 15 minutos a 1 hora de relógio.
- **Nível 2 — análise completa** (`nivel2.md`). Sete sessões. Use quando qualquer critério abaixo valer:
  1. primeira análise de uma posição que pesa 10% ou mais da carteira;
  2. fato novo mudou a premissa decisiva registrada na última análise;
  3. a cotação ou a premissa decisiva cruzou um gatilho registrado na última análise de nível 2 (a premissa, por dois trimestres reportados seguidos);
  4. evento relevante: aquisição, troca de controle, mudança de ciclo do setor, mudança de política de proventos, incluída a interrupção sem anúncio de uma distribuição periódica (nenhuma data-com em 12 meses numa companhia que distribuía a cada trimestre ou semestre). Definições em `nivel1.md`;
  5. leitura de venda no nível 1 numa posição da carteira sem nível 2 anterior, por tese em xeque, por múltiplos ou por consenso (`nivel1.md`); com nível 2 anterior, vale o critério 3.

O peso da posição não entra na pergunta "o critério vale?"; entra só depois: critério que vale para uma posição abaixo de 2% da carteira leva a escalada proposta, não automática. O relatório diz o critério e o custo (sete sessões), e o usuário decide. Leitura de compra num ticker fora da carteira também não escala sozinha: o usuário decide.

Se o usuário não disser o nível, proponha um com base nesses critérios e confirme antes de começar.

## 2. Carteira

- Fonte: a planilha de carteira do usuário, lida por `python3 scripts/carteira.py dados/carteira_usada.csv` no início de toda análise, em qualquer nível. O `config.json` diz o caminho, a aba e as colunas (`scripts.md`). Não peça ao usuário quantidade, preço médio ou peso.
- Se o script parar com erro (código 2), mostre a mensagem ao usuário e pare: a planilha mudou de estrutura ou tem valor inválido. Não contorne lendo a planilha de outro jeito.
- Posição (quantidade e preço médio) é dado do usuário (regra 11): vai para o `model.json`, com a data de modificação e o hash da planilha do retrato.
- Peso = quantidade × cotação da data da cotação ÷ soma de quantidade × cotação de todas as posições do retrato. Denominador: só a carteira de ações. As cotações das outras posições seguem a rota de cotações (`coleta-e-definicoes.md`), com o fechamento da data da cotação na ficha (bloco E, uma linha por ticker, conferidas no lote a). O cálculo é do script: `python3 scripts/carteira.py dados/carteira_usada.csv dados/fontes/fechamentos_carteira.csv` (`scripts.md`), e o peso vai ao `model.json` com `natureza: "premissa própria (calculado sobre a posição informada pelo usuário)"` e os ids das cotações em `ids_ficha`.
- Confirmação: pergunte só quando o número decide algo — peso a menos de 1 ponto percentual de 2% ou de 10%, ou preço médio usado na leitura de venda líquida de imposto (`recomendacao.md`). Uma linha: "Posição de <TICKER>: <q> ações, preço médio R$ <p>. Confere?". Sem resposta, siga com o retrato e diga isso no relatório.
- O relatório mostra a posição usada, a data da planilha e o que mudou desde o retrato da análise anterior.

## 3. Preparação (uma vez por análise)

1. Copie `stock-picking\_modelo\` para a pasta da análise: `stock-picking\<ticker>\n1-<aaaa-mm>\` (nível 1), `stock-picking\<ticker>\n2-<aaaa-mm>\` (nível 2, com o mês de início da etapa 0) ou `stock-picking\_n0\n0-<aaaa-mm>\` (nível 0). Ticker sempre em letras minúsculas (`eztc3`, `intb3`). Segunda pasta do mesmo nível no mesmo mês: sufixo `b` (`n1-2026-11b`). Conteúdo: `dados\ficha.csv` (só cabeçalho), `dados\conferencia.csv`, `dados\isentos.json`, `dados\fontes\`, `scripts\` (`scripts.md` descreve cada um) e `saidas\`. Arquivos originais baixados numa análise anterior da mesma empresa (PDFs do RAD, zips e extratos da CVM, séries de preço, planilhas do RI) podem ser copiados para `dados\fontes\` da nova pasta, conferindo protocolo e data de cada um; números de fichas, relatórios e diários anteriores, não.
2. Crie `dados\diario.md`. Cada sessão acrescenta no fim: data, etapa, o que foi feito, decisões do usuário (literalmente), números acrescentados à ficha, pendências. Toda sessão nova lê o diário antes de agir; ele substitui a memória entre conversas.
3. Proponha ao usuário as instruções do projeto do claude.ai, para ele colar:

```
Regras deste projeto
1. Empresa: <nome> (<ticker>). Data de corte: <dd/mm/aaaa>. Cotação e câmbio: fechamento de <dd/mm/aaaa>. Público: <público>.
2. Pasta: C:\dev\finance\stock-picking\<ticker em minúsculas>\<n1-aaaa-mm ou n2-aaaa-mm>.
3. Siga a skill analise-acoes. Fonte única de números: dados\ficha.csv e dados\model.json.
4. Relatórios e resumos de análises anteriores não são fonte.
```

4. Antes do primeiro comando no shell do computador, leia `ambiente.md`. Identidade visual do relatório: `scripts.md`.

## 4. Regras invariantes

1. Fonte única: nenhum número entra em texto, tabela ou modelo sem estar na ficha (status `ok`) ou sem sair do `model.json`.
2. Ficha: UTF-8, separador `;`, colunas `id; bloco; variavel; valor; unidade; periodo; definicao; natureza; fonte; url; localizador; data_fonte; status_conferencia`. `natureza`: `reportado`, `projecao_terceiro` ou `calculo`. Cálculo sobre a ficha leva a fórmula na `definicao`, no formato `fórmula: {id_a} / {id_b} - 1` (só aritmética e `mediana(...)`), e `scripts\calculos.py` preenche o valor; rode-o depois de toda mudança na ficha. Cálculo sobre arquivos de fonte (séries de preço, planilhas) não leva `fórmula:`: é feito por script do projeto que grava `dados\fontes\derivados_mercado.csv` (`id;valor;detalhe`), e a `definicao` cita o script e os arquivos. `status_conferencia`: `pendente`, `ok`, `nao_encontrado`, `nao_comparavel`.
3. Sem url e localizador, o número não entra. Não encontrado: linha com valor vazio e `nao_encontrado`, que não se apaga. Nunca preencher lacuna com estimativa, nem usar estimativa onde há dado oficial.
4. Número novo entra como `pendente`; ao fim de cada sessão, informe quantos foram acrescentados.
5. Preferência de fonte: release, ITR/DFP, 20-F; fatos relevantes e apresentações; Banco Central, Tesouro, BLS. Imprensa só citando a fonte original, que também é registrada. Imprensa citando consultoria confirma a reportagem, não a consultoria. Rota de coleta: `coleta-e-definicoes.md`.
6. Uma única edição do Focus; uma única data de cotação e câmbio. Se a data pedida não teve pregão (feriado, fim de semana), use o último pregão anterior e registre no diário. Definir sempre o ambíguo. Proventos de 12 meses, eventos sobre ações e definições ambíguas: `coleta-e-definicoes.md`.
7. Relatórios gerados por script com `rastreio.js`: números e rótulos lidos por id, nada digitado nem parafraseado. O verificador só confere números. Antes de entregar qualquer relatório, não só o da etapa 6, releia o texto e tire a interpretação causal sem fonte (por que um número subiu ou caiu).
8. Fato reportado, projeção de terceiro, premissa própria e resultado do modelo aparecem rotulados (os rótulos vêm de `rastreio.js`).
9. Rigor proporcional ao efeito: antes de abrir uma correção ou coleta, estime quanto ela move o valor por ação ou a recomendação. Efeito pequeno: opção mínima, uma linha no diário, segue. A distância entre o valor e a cotação não é motivo para revisar premissa.
10. Em R, ler a ficha com `read_delim(..., delim = ";")`, nunca `read_csv2`.
11. Dado informado pelo usuário (posição, preço médio, parâmetros do nível 0) não vai para a ficha: vai para o `model.json` com `natureza: "premissa própria (informado pelo usuário)"`.
12. Métrica publicada pela própria companhia (desconto de holding, lucro recorrente, EBITDA ajustado) que mudou de metodologia: use só a série na metodologia atual; pontos anteriores só se a companhia os publicar reapresentados. Registre a quebra em uma linha no relatório e no diário.
13. Fato qualitativo sem número (posição de governo, decisão judicial, troca de executivos) não vai para a ficha: entra no relatório com a fonte citada no texto, e a fonte é acrescentada à mão à tabela de fontes, como a linha da logomarca. Documento da companhia (fato relevante, release) tem preferência; imprensa, só sem ele.

## 5. Independência

Conferência, revisão cética e verificação final são feitas por subagente de contexto limpo (ferramenta Agent, tipo general-purpose), chamado dentro da sessão. O prompt do subagente contém só a tarefa, os caminhos dos arquivos e as regras, sem resumo do que a sessão fez, sem opinião sobre o que é difícil e sem valores esperados. Quem confere não coletou; quem verifica não redigiu. Se não houver ferramenta de subagente, peça ao usuário um chat novo no mesmo projeto e entregue a ele o prompt pronto.

O subagente só lista; não corrige. A sessão principal corrige pela fonte depois de o resultado estar gravado em `conferencia.csv`. Conferência por risco, lotes, prazos e cópias para o container: `conferencia.md`.

## 6. Fim de cada sessão, em qualquer nível

1. Diário: acrescente ao `diario.md` e informe ao usuário, sem repetir o que já está nos arquivos: o que foi feito; números acrescentados à ficha; o que espera decisão dele; próxima etapa; horas de início e de fim, também das interações curtas depois da sessão (registro de aprovação, redação de prompt); o que a skill não cobriu e o que foi decidido sem instrução.
2. Melhoria do método: das lacunas e decisões sem instrução do item 1, leve adiante só as que tiveram efeito no resultado (regra 9) ou custaram 10 minutos ou mais da sessão. Para cada uma: escreva a regra geral, não o caso; procure em `SKILL.md` e `_metodo\` a regra que já a cubra ou que conflite com ela; e aponte o que pode ser condensado ou cortado no mesmo trecho, para o texto não só crescer. Apresente ao usuário cada edição (arquivo, texto atual, texto novo, motivo). Com a aprovação: aplique as edições em `_metodo\`; proponha as edições deste `SKILL.md` pelo cartão de revisão de skills (`propose_skills`) ou, sem essa ferramenta, entregue o texto ao usuário; registre todas em `_metodo\CHANGELOG.md` (data, arquivo, motivo, análise de origem). Sem aprovação, nada muda.
3. Histórico: acrescente ao `metodo-analise-acoes.md` uma seção com as lições da sessão (tempo, evidência que motivou cada mudança, erros de condução), no padrão das seções existentes. Os exemplos de caso ficam ali, não nas regras.