#!/usr/bin/env bash
# Label Studio starten (Linux/WSL/macOS):  bash schritt2_labeln/label_studio_starten.sh
# Gemeinsam im Netzwerk labeln:            bash schritt2_labeln/label_studio_starten.sh --host 0.0.0.0
# Feste Umgebung: Python 3.12, label-studio 1.23.2, sentry-sdk < 3.
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:$PATH"
export UV_PYTHON_PREFERENCE=system
command -v uv >/dev/null || { echo "uv fehlt. Bitte zuerst: bash einrichten.sh"; exit 1; }

uv run --no-project --python 3.12 --with pyyaml python schritt2_labeln/label_studio_vorbereiten.py
mkdir -p daten/rohbilder
export LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true
export LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT="$PWD/daten"
echo ">> Starte Label Studio ..."
exec uvx --python 3.12 --with "sentry-sdk<3" label-studio@1.23.2 start "$@"
