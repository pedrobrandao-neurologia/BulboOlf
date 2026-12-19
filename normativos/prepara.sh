#!/usr/bin/env bash
# Prepara o ambiente para rodar o pipeline do BulboOlf fora do navegador (Node + ONNX Runtime).
# Uso: bash normativos/prepara.sh [pasta_dos_modelos_otimizados]   (padrão: normativos/.modelos_cpu)
set -euo pipefail
cd "$(dirname "$0")"
DEST="${1:-$PWD/.modelos_cpu}"
npm install --no-audit --no-fund --silent
python3 -m pip install -q --disable-pip-version-check numpy onnx matplotlib
if [ ! -f "$DEST/otimizacao.json" ]; then
  python3 otimiza_modelos.py ../models "$DEST"
fi
echo "modelos otimizados em: $DEST"
