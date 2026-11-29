# Mudanças no método

Cada entrada: data, arquivo, o que mudou, motivo e análise de origem. A justificativa longa fica no `metodo-analise-acoes.md`.

## 23/11/2026 — reorganização da skill (avaliação de 23/11/2026, sem análise de origem)

- Estrutura: o SKILL.md único (320 linhas, 84 KB) foi dividido em um SKILL.md curto (níveis, carteira, preparação, regras invariantes, independência, fim de sessão) e nos arquivos de `_metodo\`, lidos só quando a etapa pede. O texto das regras foi movido sem mudança de sentido; mudaram só as referências cruzadas (de "seção N" para o nome do arquivo) e o que vai abaixo. A conferência por script de cada frase do texto antigo contra o novo não achou regra perdida. O histórico de tempos dos dez níveis 1 saiu da regra: está nas seções 11 a 20 do `metodo-analise-acoes.md`.
- Nível 0 (`nivel0.md`): novo, ainda não testado. Varredura da B3 com candidatas a compra fora da carteira e triagem da carteira; verificação por reimplementação.
- Venda (`nivel1.md`, SKILL.md): limiar desfavorável da premissa decisiva aprovado junto com ela; passo 0 da leitura (tese em xeque: dois trimestres além do limiar dão leitura de venda); critério de escalada 5 (leitura de venda numa posição da carteira); critério 3 passa a incluir a premissa além do gatilho do nível 2 por dois trimestres. Motivo: nas dez execuções do nível 1, nenhuma leitura de venda; a leitura só olhava preço.
- Venda (`nivel2.md`, `recomendacao.md`): o posicionamento lista os pontos contra a recomendação, qualquer que seja ela (antes, só contra aumentar a exposição); leitura de venda líquida de imposto quando a VENDA aparece numa posição com ganho; alíquota coletada no bloco E.
- Carteira (SKILL.md, `scripts.md`, `_modelo\scripts\carteira.py`, `config.json`): a posição sai da planilha do usuário, lida pelo nome das colunas e validada; peso calculado com as cotações da data, sobre a carteira de ações; confirmação só quando o número decide algo.
- Pastas: nível 2 em `n2-<aaaa-mm>` (antes `vNN`); nível 0 em `_n0\n0-<aaaa-mm>`; sufixo `b` para segunda pasta no mesmo mês. `even3\v01` renomeada para `even3\n2-2026-11`.
- Fim de sessão (SKILL.md, seção 6): além do diário, melhoria do método com aprovação do usuário (regra geral, conflitos, o que condensar) e lições no `metodo-analise-acoes.md`.
- Escopo: a skill passa a cobrir ações fora da carteira (descrição e objetivo da SKILL.md). No nível 1, ticker fora da carteira entra com peso zero, posicionamento "sem posição" sem nível 2 anterior, e leitura de compra que não escala sozinha; no nível 2, COMPRA quer dizer abrir posição.
- Precedência: o `metodo-analise-acoes.md` era o documento-fonte; agora é só histórico e justificativa, e valem a SKILL.md e `_metodo\` quando divergirem.
- Regra 11: passa a cobrir a posição (quantidade e preço médio) e os parâmetros do nível 0; o peso deixa de ser informado e passa a ser calculado (`carteira.py` com os fechamentos da ficha).
- Limiar desfavorável e gatilho: só contam trimestres reportados depois do registro; o valor comparado tem definição registrada com o limiar e a base do gatilho (12 meses, se o gatilho for anual).
- Revisão independente da reorganização (subagente, 23/11/2026): quatro contradições, referências inconsistentes entre a SKILL.md e `nivel2.md`, regras novas ambíguas e informação que a divisão em arquivos tirou do alcance de etapas (etapa 4 sem setor e revisor; choque de mercado na etapa 1; evento relevante no consenso; insumos da verificação e dados diários do nível 0; rota do peso). Todas corrigidas.
- Contradição corrigida (`conferencia.md`): `aplica_conferencia.py` lê os sublotes direto; o texto antigo mandava juntá-los à mão.
- Pendente: condensar a casuística de `consenso.md` e do critério 4 (`nivel1.md`) em princípios; modelos de código do nível 1 (`monta_ficha.py`, `relatorio_n1.js`, `modelo_n1.py`) na `_modelo`.

## 23/11/2026 — primeiro nível 0 (análise de origem: `_n0\n0-2026-11`), aprovado pelo usuário às 14:58

- `nivel0.md`, cabeçalho: de "proposta, ainda não testada" para "testada uma vez: n0-2026-11".
- `nivel0.md`, marcas de dados: alcance B + C (decisão do usuário de 14:21): marca só conta na janela de oito trimestres ou no múltiplo atual; os dois erros de preenchimento da 3.11 sem ambiguidade se resolvem pela regra, sem marca; nenhum trimestre marcado entra em mediana. Marcadores de evento da COTAHIST (EB, EG, ES, EX) como evidência das marcas de ações. Motivo: a regra literal tirava 105 das 158 companhias líquidas da ordenação; a marca de salto de preço disparava com a queda real de 26/10/2026.
- `nivel0.md`, liquidez e universo: liquidez no papel mais líquido, unit incluída; dia sem negócio conta zero; ticker ausente do FCA pela raiz do emissor. Unidade das ações inferida pelo LPA, só para o nível dos múltiplos; lucro de 12 meses pelo exercício social. Motivo: Klabin, Energisa e Alupar sairiam por iliquidez; LREN3 aparecia com P/L 0,0.
- `nivel0.md`, triagem: salto sem análise anterior desde o fim do trimestre, sem pregões com marcador; pastas `v0N` contam como nível 2; ordem por peso dentro do motivo.
- `nivel0.md`, script (condensado): as execuções rodam `varredura.py` e `relatorio_n0.js` da `_modelo`; mudança no script exige nova verificação por reimplementação.
- `scripts.md`, `carteira.py`: ticker da planilha sem negócio na data → troca de código, entrada em `renomear`, aviso ao usuário. Motivo: ALSO3 (ALOS3 desde 25/10/2023) travou o cálculo dos pesos.
- `ambiente.md`: conferência da versão gravada por md5. Motivo: `device_commit_files` gravou versão antiga do `varredura.py`, e a primeira rodada completa usou essa versão.
- `_modelo\scripts\`: `varredura.py` e `relatorio_n0.js` novos (verificação por reimplementação sem diferenças na n0-2026-11).

## 23/11/2026 — etapa 0 do primeiro nível 2 de banco (análise de origem: `abcb4\n2-2026-11`), aprovado pelo usuário às 15:36

- `nivel2.md`, etapa 0, item 2: forma do fluxo para banco (lucro residual sobre o PL dos controladores ao Ke, perpetuidade com payout = 1 − g ÷ ROE, beta setorial sem realavancagem), marcada [proposta] até a etapa 4 de um banco. Motivo: a etapa 0 só oferecia FCFF ou o FCFE de incorporadora.
- `revisor-cetico.md`: item para bancos (ROE, g e payout coerentes na perpetuidade; capital principal contra o mínimo com aquisições anunciadas; ROE histórico com regimes de Selic misturados; quebra da Res. CMN 4.966). Motivo: a lista não tinha item para banco.

## 23/11/2026 — etapa 2 do nível 2 de banco (análise de origem: `abcb4\n2-2026-11`), aprovado pelo usuário às 18:31

- `_modelo\scripts\rastreio.js`: `pct()` interrompe o build quando lê uma linha da ficha cuja unidade começa com "%" (o certo é `pc()`). Motivo: o ROAE do 3T26 (ficha em %) saiu "1.500,0%" e passou pelo verificador, que confere a origem do número, não a escala. Também aplicado à cópia do projeto.

## 23/11/2026 — etapa 3 do nível 2 de banco (análise de origem: `abcb4\n2-2026-11`), aprovado pelo usuário às 19:17

- `revisor-cetico.md`, item Bancos: payout e ROE da mesma janela; lucro na base do ROE da série (PL médio no ROAE); proventos provisionados e não declarados somados ao valor. Motivo: achados 14 e 16 da revisão cética e omissão do JCP do 3T26 (−R$ 0,57 e −R$ 0,66 por ação na ABCB4).
- `revisor-cetico.md`, item do prêmio-país: retirado o exemplo da EVEN3 (caso particular; fica no histórico).
- `revisor-cetico.md`, item novo (aprovado às 19:29): inflação de longo prazo do Ke e de g, Focus contra a implícita nos títulos públicos; acima de 1 p.p. de diferença, ou Ke em R$ abaixo do prefixado, a implícita vira leitura alternativa obrigatória até a etapa 6, como pior caso. Motivo: na ABCB4, Focus 3,95% contra implícita 7,06%; efeito de −R$ 13,73 por ação, o maior da etapa 3, fora da lista do revisor.

## 23/11/2026 — ABCB4 n2-2026-11, etapa 4 (aprovado pelo usuário às 20:15)
- `nivel2.md`, etapa 3, item 5: a linha da opção não escolhida também entra na ficha no início da etapa seguinte quando vai ao tornado da etapa 4. Motivo: na ABCB4, o payout P2 (opção não escolhida da E3-4, efeito de +R$ 1,32 por ação no tornado) exigiu cinco linhas da DMPL que a regra só previa coletar se escolhida.

## 23/11/2026 — ABCB4 n2-2026-11, etapa 5 (aprovado pelo usuário às 20:37)
- `nivel2.md`, etapa 5, item "Chaves de risco no modelo": se o script do modelo regrava o `model.json`, as chaves ficam num script próprio que importa o motor e roda depois dele; a etapa 6 roda os dois nessa ordem. Motivo: na ABCB4, o `modelo.py` preserva só `carteira` e `roe` e apagaria os blocos `riscos_etapa5` e `revisao_cetica_etapa5`.
- `nivel2.md`, etapa 5, item de contingência materializada: em modelo sobre o PL, a perda sai do PL inicial do motor. Motivo: na ABCB4, contingências de −R$ 3,08 por ação pela subtração (escala da etapa 3) contra −R$ 4,86 pelo motor.
- `nivel2.md`, etapa 5, item de mudança regulatória: leitura para benefício fiscal embutido na premissa decisiva histórica cuja extinção já foi proposta (premissa × (1 − alíquota × parcela beneficiada da janela), desde o primeiro período que a anterioridade permite). Motivo: na ABCB4, o fim da dedução do JCP foi o maior risco isolado da etapa (−R$ 13,03 por ação, R$ 2,55 acima do gatilho), sem regra que o cobrisse.
- `nivel2.md`, etapa 5, item "Dívida" → `setores/incorporadoras.md`, riscos próprios do setor (confirmado pelo usuário às 20:41): a rota do prospecto de CRI (sites dos coordenadores Itaú e XP, download pela XP) saiu do arquivo geral; no `nivel2.md` ficou só a regra geral (escritura fora do IPE: o prospecto da oferta transcreve as hipóteses de vencimento). Motivo: rota específica de incorporadora no texto lido por todos os setores; condensação proposta na etapa 5 da ABCB4.

## 23/11/2026 — ABCB4 n2-2026-11, etapa 6 (aprovado pelo usuário às 21:25)
- `nivel2.md`, etapa 6, item "Leituras e combinações": distância medida ao gatilho que separa a recomendação principal da vizinha, com o Ke da própria leitura, e usada para ordenar; pares entre leituras, opções não escolhidas, riscos e achados, sem alternativas da mesma decisão; multiplicador sobre a premissa decisiva compõe com o nível definido por outra leitura. Motivo: na ABCB4, "gatilho mais próximo" ficou ambíguo para pares em MANUTENÇÃO e para leituras que mudam o Ke (inflação implícita: gatilho de R$ 25,58 contra R$ 25,66), e sem regra de composição os pares "L1 ou L2 + fim da dedução do JCP" não tinham resposta.
- `_modelo/scripts/verificador.py`, conferência 2: cada registro do log cobre uma só ocorrência impressa (contagem, não conjunto); números de subseção ("2.1") isentos. `scripts.md`: descrição atualizada e cortada a frase sobre limiares e coberturas escritos no texto, que o verificador passa a apontar. Motivo: na ABCB4, seis números digitados à mão nos relatórios 03 e 04 passaram por coincidência com outro número do log; a versão por contagem achou os seis. Os quatro relatórios da ABCB4 passam na versão nova; a cópia do projeto foi atualizada.

## 23/11/2026 — VALE3 n2-2026-11, etapa 0 (aprovado pelo usuário às 22:01)
- `nivel2.md`, etapa 0, item 2: companhia que reporta e guia em US$ — a etapa 0 apresenta como decisão o fluxo em US$ descontado sem conversão, com o valor convertido pela PTAX da data da cotação. Motivo: a skill só previa o CAPM em US$ convertido para R$; na VALE3 a escolha virou a decisão D3.
- `nivel2.md`, etapa 0, item 3: projeções em bases diferentes (teor, CFR ou FOB, índice trocado) convertidas pela média de 4 períodos da razão entre séries públicas das duas bases; sem série pública, `nao_comparavel`. Motivo: na VALE3, as casas projetam o minério em 62% Fe CFR ou FOB, e a Vale e o mercado passaram a 61% Fe em 2026; foi o ponto mais demorado da etapa 0.

## 23/11/2026 — VALE3 n2-2026-11, etapa 1 (aprovado pelo usuário às 22:43)
- `nivel2.md`, etapa 0, item 3: projeções de terceiros só entram na regra depois de lida a última revisão de cada casa (valor e base); casa paga ou sem série pública de conversão não conta para o mínimo de três. Motivo: na VALE3, a regra R1 foi aprovada com quatro casas, duas inutilizáveis (S&P Global Ratings paga; REQ em FOB sem série trimestral), e a etapa 1 parou pela parada condicional.
- `coleta-e-definicoes.md`, rota de coleta: cada trimestre de uma série de releases sai do release mais recente que o traz como coluna. Motivo: decisão sem instrução com efeito na VALE3 (índice 61% Fe do 4T25: 103,0 reapresentado contra 106,0 a 62% Fe no release original).
- `coleta-e-definicoes.md`, rota de coleta: download do FRE (zip só com XML, item 3 em PDF base64). Motivo: rota não documentada, cerca de 5 minutos na VALE3.

## 24/11/2026 — VALE3 n2-2026-11, etapa 2 (aprovado pelo usuário às 08:37)
- `nivel2.md`, etapa 0, item 4: a lista de ids inclui os insumos das leituras alternativas aprovadas, não só os da regra escolhida. Motivo: na VALE3, L1 (regras R2/R3 não escolhidas) foi aprovada para o tornado, mas as séries só seriam coletadas "se D2 = R2 ou R3"; a coleta e o lote d ficaram para a etapa 2 (cerca de 10 minutos). Análise de origem: vale3/n2-2026-11.
- `nivel2.md`, etapa 0, item 3: ao ler a última revisão de cada casa, registrar se o preço é nominal ou real (e o ano-base); sem indicação na fonte, a regra diz como tratá-la e a outra leitura vai como sensibilidade. Motivo: a tabela da Fitch (09/06/2026) não diz a base; lida como US$ reais de 2026, o nível de longo prazo do minério sobe de 74,86 para 79,82 US$/dmt, efeito relevante sobre a margem por tonelada. Análise de origem: vale3/n2-2026-11.

## 24/11/2026 — VALE3 n2-2026-11, etapa 3 (aprovado pelo usuário às 12:08)
- `revisor-cetico.md`, item novo: regra de margem ou de EBITDA por unidade conferida contra os 4 últimos trimestres realizados; acima de 2% de diferença, decisão (corrigir a base ou calibrar). Motivo: na VALE3, a regra do minério ficava 10,7% acima do realizado e a da VBM, 6,6% (decisão E3-7, −14,00 R$ por ação), o maior grupo de efeito da etapa. Análise de origem: vale3/n2-2026-11.
- `revisor-cetico.md`, item novo: ponte percorrendo o balanço inteiro da ficha, com decisão registrada para cada passivo com natureza de dívida e cada ativo correspondente. Motivo: na VALE3, títulos subordinados, concessão ferroviária, processos e despesas não provisionadas ficaram fora da lista aprovada (−11,52 R$ por ação aceitos), mais as decisões E3-10 e E3-11. Análise de origem: vale3/n2-2026-11.
- `nivel2.md`, etapa 0, item 2: fixar na etapa 0 a forma entre dois anos guiados, a base (nominal ou real) de cada guidance e a convenção de desconto. Motivo: na VALE3, as decisões E3-1 (+8,43), E3-8 (−13,43) e E3-12 (−3,17) surgiram na etapa 3 por falta dessas definições. Análise de origem: vale3/n2-2026-11.
- `nivel2.md`, etapa 3, item 2, e `revisor-cetico.md`, último item (frase substituída, não acrescentada): efeitos de taxa e de fluxo pelo motor de diferenças, que não imprime o valor; a escala do PL fica para itens de balanço. Motivo: na VALE3, o revisor errou o sinal da convenção de desconto com fórmulas de primeira ordem (+4,79, contra −3,17 pelo motor). Análise de origem: vale3/n2-2026-11.

## 24/11/2026 — VALE3 n2-2026-11, etapa 4 (aprovado pelo usuário às 23:11)
- `nivel2.md`, etapa 3, item 2: o pacote de opções combinadas aplica cada opção à premissa que ela define; duas opções sobre a mesma trajetória têm a combinação escrita antes de medir. Motivo: na VALE3, E3-1 B (interpolação) aplicada antes de E3-8 B (all-in de 2030 em US$ de 2026) interpolou o custo de 2027–2029 até o nível nominal; efeito de −1,83 R$ por ação, cerca de 40% do valor justo. Análise de origem: vale3/n2-2026-11.
- `nivel2.md`, etapa 4, item da planilha: nomes definidos sem forma de referência de célula. Motivo: na VALE3, `g26`, `cu26`, `rec4` e `pm27` foram lidos pelo Calc como células, e a primeira comparação divergiu em R$ 1,78 nos três cenários. Análise de origem: vale3/n2-2026-11.

## 24/11/2026 — VALE3 n2-2026-11, etapa 5 (aprovado pelo usuário às 23:49)
- `ambiente.md`: teste a seco de script que grava arquivo de dados roda sobre uma cópia da pasta em `$HOME`; trocar a função de gravação não basta. Motivo: na VALE3, o teste do `riscos_etapa5.py` com `json.dump` substituído zerou o `model.json` pelo `open(..., 'w')`; restaurado da cópia do início da sessão. Análise de origem: vale3/n2-2026-11.

## 25/11/2026 — VALE3 n2-2026-11, etapa 6 (aprovado pelo usuário às 00:07)
- `_modelo/scripts/rastreio.js` e `scripts.md`: campo do `model.json` com natureza "reportado" ou cálculo leva o rótulo da sua única linha da ficha (sem ela, [R] ou [C]); antes saía [M]. Motivo: na VALE3, proventos, UST, Kd, volatilidade e medianas de P/VP saíam como resultado do modelo desde a etapa 4; o verificador não confere rótulos, e só a verificação independente da etapa 6 achou. Análise de origem: vale3/n2-2026-11.
- `nivel2.md`, etapa 5, item "Dívida": covenants também na nota de empréstimos da DFP, porque o ITR pode omitir os limites. Motivo: na VALE3, os relatórios 03 e 04 afirmavam que os limites não eram divulgados; a DFP 2025 (nota 21 c) os traz. Análise de origem: vale3/n2-2026-11.
