#!/usr/bin/env bash
# busca_lotes.sh — traz para este ramo os resultados que as sessões de cálculo enviaram nos ramos <ramo>-lote-KK.
# Copia json/, labels/, erros/, resumo.csv e qc_visual.csv de cada lote para normativos/resultados/lote_KK/.
# As figuras de controle de qualidade (qc/*.jpg, ~100 kB cada) ficam só nos ramos dos lotes; com um segundo argumento
# elas são extraídas para a pasta indicada (fora do repositório), para releitura.
# Uso: bash normativos/busca_lotes.sh "00 01 02 ... r0 r1 20 21" [pasta_para_figuras]
# Um item "RAMO=LOTE" busca a pasta lote_LOTE no ramo <ramo>-lote-RAMO (passada final: a sessão do ramo 00 grava
# lote_x00, a do ramo r0 grava lote_x11 etc.): bash normativos/busca_lotes.sh "00=x00 r0=x11 p0=x18"
set -uo pipefail
cd "$(git rev-parse --show-toplevel)"
BASE="$(git rev-parse --abbrev-ref HEAD)"
for ITEM in $1; do
  RAMO="${ITEM%%=*}"; KK="${ITEM##*=}"
  R="${BASE}-lote-${RAMO}"
  # referência própria por ramo (e não $F), para que outro git fetch em paralelo não troque o que está sendo lido
  F="refs/lotes/${RAMO}"
  if ! git fetch -q origin "+refs/heads/${R}:${F}" 2>/dev/null; then echo "lote $KK: ramo ainda não existe"; continue; fi
  D="normativos/resultados/lote_${KK}"
  if ! git cat-file -e "$F:$D/resumo.csv" 2>/dev/null; then echo "lote $KK: sem resumo.csv"; continue; fi
  rm -rf "$D"; mkdir -p "$D"
  for sub in json labels erros; do
    git archive $F "$D/$sub" 2>/dev/null | tar -x 2>/dev/null || true
  done
  for f in resumo.csv qc_visual.csv; do
    git cat-file -e "$F:$D/$f" 2>/dev/null && git show "$F:$D/$f" > "$D/$f"
  done
  if [ $# -ge 2 ]; then
    mkdir -p "$2"
    git archive $F "$D/qc" 2>/dev/null | tar -x -C "$2" --strip-components=3 2>/dev/null || true
  fi
  n=$(($(wc -l < "$D/resumo.csv") - 1)); q=0; [ -f "$D/qc_visual.csv" ] && q=$(($(wc -l < "$D/qc_visual.csv") - 1))
  e=$(ls "$D/erros" 2>/dev/null | wc -l)
  echo "lote $KK: $n exames, $e erros, $q leituras visuais ($(git log -1 --format=%cd --date=format:%H:%M $F))"
done
