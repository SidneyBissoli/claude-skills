<#
.SYNOPSIS
  Copia a skill analise-acoes das origens de trabalho para este repositório (sentido único).

.DESCRIPTION
  A skill é usada no claude.ai, e as sessões dela editam o método no próprio lugar:
    - SKILL.md: vive na conta do claude.ai; a cópia local é o cache sincronizado em
      ~/.claude/skills/synced/<bucket>/analise-acoes/SKILL.md;
    - _metodo\ e _modelo\: vivem em C:\dev\finance\stock-picking, que o shell do
      computador monta como $HOME/mnt/stock-picking.
  Mover essas pastas para cá quebraria as sessões, então este repositório guarda uma
  CÓPIA, e só neste sentido. Rode antes de commitar a skill.

  Guarda: se um arquivo daqui for MAIS NOVO que o da origem e tiver conteúdo
  diferente, alguém editou a cópia em vez da origem. O script para sem copiar nada
  e lista os arquivos; quem decide é quem lê. Nunca copia para trás.

  Fica de fora (dado pessoal): config.json (caminho da planilha de carteira), as pastas
  de cada ticker e do nível 0, e o metodo-analise-acoes.md (lições de cada execução).
#>
[CmdletBinding()]
param(
  [string]$Origem = 'C:\dev\finance\stock-picking',
  [string]$CacheSkills = (Join-Path $HOME '.claude\skills\synced')
)

$ErrorActionPreference = 'Stop'
$destino = Join-Path (Split-Path $PSScriptRoot -Parent) 'analise-acoes'

$skillMd = Get-ChildItem -Path $CacheSkills -Filter 'SKILL.md' -Recurse -File |
  Where-Object { $_.Directory.Name -eq 'analise-acoes' }
if (@($skillMd).Count -ne 1) {
  throw "Esperava exatamente um analise-acoes\SKILL.md em $CacheSkills; achei $(@($skillMd).Count)."
}

# Pares origem -> destino. Diretórios são espelhados, sem __pycache__.
$pares = @(
  @{ De = $skillMd.FullName;               Para = Join-Path $destino 'SKILL.md' }
  @{ De = Join-Path $Origem '_metodo';     Para = Join-Path $destino '_metodo' }
  @{ De = Join-Path $Origem '_modelo';     Para = Join-Path $destino '_modelo' }
)

function Get-Arquivos([string]$raiz) {
  if (Test-Path $raiz -PathType Leaf) { return @{ '' = Get-Item $raiz } }
  $mapa = @{}
  if (Test-Path $raiz) {
    Get-ChildItem $raiz -Recurse -File |
      Where-Object { $_.FullName -notmatch '\\__pycache__\\' } |
      ForEach-Object { $mapa[$_.FullName.Substring($raiz.Length)] = $_ }
  }
  return $mapa
}

# 1. Guarda: cópia editada aqui?
$editadosAqui = foreach ($p in $pares) {
  $de = Get-Arquivos $p.De
  $para = Get-Arquivos $p.Para
  foreach ($rel in $para.Keys) {
    $f = $para[$rel]
    $o = $de[$rel]
    if ($null -eq $o) { continue }  # sumiu da origem: o espelho apaga, é o sentido certo
    if ($f.LastWriteTimeUtc -gt $o.LastWriteTimeUtc -and
        (Get-FileHash $f.FullName).Hash -ne (Get-FileHash $o.FullName).Hash) {
      $f.FullName
    }
  }
}
if ($editadosAqui) {
  Write-Host "PARADO: estes arquivos da cópia são mais novos que a origem e diferentes dela:" -ForegroundColor Red
  $editadosAqui | ForEach-Object { Write-Host "  $_" }
  Write-Host "Leve a edição para a origem (stock-picking ou o claude.ai) e rode de novo."
  exit 2
}

# 2. Cópia.
New-Item -ItemType Directory -Force $destino | Out-Null
Copy-Item $pares[0].De $pares[0].Para -Force
foreach ($p in $pares[1..2]) {
  robocopy $p.De $p.Para /MIR /XD __pycache__ /NFL /NDL /NJH /NJS /NP | Out-Null
  if ($LASTEXITCODE -ge 8) { throw "robocopy falhou ($LASTEXITCODE) em $($p.De)" }
}
$global:LASTEXITCODE = 0

$n = (Get-ChildItem $destino -Recurse -File | Measure-Object).Count
Write-Host "Copiado para $destino ($n arquivos). Confira com: git -C $(Split-Path $destino -Parent) status"
