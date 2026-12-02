#!/usr/bin/env bash
# =====================================================================
#  Einmalige Einrichtung unter Linux / WSL / macOS (ohne Root-Rechte)
#      bash einrichten.sh
#  Installiert "uv", das die passende Python-Version (3.12) und alle
#  Pakete in festen Versionen (uv.lock) besorgt.
# =====================================================================
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH"
export UV_PYTHON_PREFERENCE=system

if ! command -v uv >/dev/null; then
  echo ">> Installiere uv ..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

echo ">> Richte Projekt-Umgebung .venv ein (Python 3.12 + Pakete) ..."
uv sync

echo
echo "Fertig! In jedem neuen Terminal zuerst:   source .venv/bin/activate"
echo "Danach z. B.:  python schritt1_bilder_sammeln/bilder_laden.py --test"
echo "Label Studio:  bash schritt2_labeln/label_studio_starten.sh"
