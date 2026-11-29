# analise-acoes

Análise rastreável de ações da B3, de compra e de venda. O `SKILL.md` traz os
níveis, a carteira, a preparação, as regras invariantes, a independência e o fim
de sessão. As regras de cada etapa ficam em `_metodo/`, lidas só quando a etapa
pede. Os scripts testados de cada análise ficam em `_modelo/`, copiados para a
pasta da análise.

**É um método de trabalho, não recomendação de investimento.** O resultado de
cada análise depende das premissas que o usuário aprova em cada etapa.

## Como esta cópia é mantida

A skill é usada no claude.ai, com o shell do computador, e as sessões dela
editam o método no próprio lugar: o `SKILL.md` na conta do claude.ai, e o
`_metodo/` e o `_modelo/` em `C:\dev\finance\stock-picking` (no shell,
`$HOME/mnt/stock-picking`). Por isso os caminhos do `SKILL.md` apontam para lá.

Esta pasta é uma **cópia em sentido único**, feita por
[`scripts/sync-analise-acoes.ps1`](../scripts/sync-analise-acoes.ps1). Não edite
aqui: o script para se algum arquivo desta pasta for mais novo que a origem e
diferente dela.

Ficam de fora, por serem dados pessoais:
- o `config.json`, com o caminho da planilha de carteira;
- as pastas de cada análise (ticker e nível 0);
- o histórico de lições de cada execução (`metodo-analise-acoes.md`).

O `_metodo/CHANGELOG.md` registra cada mudança de regra e cita a análise que a
motivou.

## Para usar em outra máquina

1. Monte esta pasta inteira em `stock-picking/`. Os scripts esperam
   `_metodo/`, `_modelo/` e as pastas de análise lado a lado.
2. Crie um `config.json` com o caminho, a aba e as colunas da sua planilha de
   carteira. O formato está em `_metodo/scripts.md`.
3. Envie ao claude.ai um zip só com esta pasta, com o `SKILL.md` na raiz.
