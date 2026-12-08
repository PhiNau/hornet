#!/usr/bin/env bash
# =====================================================================
#  Schritt 4 (einmalig): Hailo Dataflow Compiler + Model Zoo einrichten
# =====================================================================
#  Läuft auf Ubuntu 22.04 (x86-64), auch in WSL2 unter Windows.
#
#  Vorher von https://hailo.ai/developer-zone/ (kostenloses Konto nötig)
#  herunterladen und in den Ordner  schritt4_hailo_kompilieren/hailo_downloads/
#  legen:
#     - hailo_dataflow_compiler-<version>-py3-none-linux_x86_64.whl
#     - hailo_model_zoo-<version>-py3-none-any.whl
#  Wichtig: Versionen wählen, die zur HailoRT-Version auf dem Pi passen
#  (auf dem Pi:  hailortcli --version). Siehe README.
#
#  Aufruf:  bash schritt4_hailo_kompilieren/dfc_einrichten.sh
# =====================================================================
set -euo pipefail

HIER="$(cd "$(dirname "$0")" && pwd)"
DOWNLOADS="$HIER/hailo_downloads"
VENV="$HOME/hailo_dfc_venv"

echo ">> Prüfe System ..."
if [[ "$(uname -m)" != "x86_64" ]]; then
  echo "FEHLER: Der Hailo-Compiler läuft nur auf x86-64-Rechnern (nicht auf dem Raspberry Pi!)."
  exit 1
fi
if ! ls "$DOWNLOADS"/hailo_dataflow_compiler-*.whl >/dev/null 2>&1; then
  echo "FEHLER: Keine hailo_dataflow_compiler-*.whl in $DOWNLOADS gefunden."
  echo "        Bitte zuerst von https://hailo.ai/developer-zone/ herunterladen."
  exit 1
fi
# Nur die 3er-Reihe des Compilers unterstützt den Hailo-8.
# Die 5er-Reihe ist ausschließlich für Hailo-10/-15 gedacht.
DFC_WHL=$(ls "$DOWNLOADS"/hailo_dataflow_compiler-*.whl | head -1)
DFC_VERSION=$(basename "$DFC_WHL" | sed -E 's/hailo_dataflow_compiler-([0-9]+)\..*/\1/')
if [[ "$DFC_VERSION" != "3" ]]; then
  echo "FEHLER: $(basename "$DFC_WHL") ist kein Compiler für den Hailo-8."
  echo "        Benötigt wird der Dataflow Compiler 3.x (z. B. 3.30.0 aus der AI Software Suite 2025-01,"
  echo "        passend zu HailoRT 4.20). Die Versionen 5.x unterstützen nur Hailo-10/-15."
  exit 1
fi
if ! ls "$DOWNLOADS"/hailo_model_zoo-*.whl >/dev/null 2>&1; then
  echo "FEHLER: Keine hailo_model_zoo-*.whl in $DOWNLOADS gefunden."
  exit 1
fi

echo ">> Installiere Systempakete (Passwort für sudo wird abgefragt) ..."
sudo apt-get update
sudo apt-get install -y python3.10 python3.10-venv python3.10-dev python3-pip \
     graphviz graphviz-dev build-essential

echo ">> Lege virtuelle Python-Umgebung an: $VENV"
python3.10 -m venv "$VENV"
# shellcheck disable=SC1091
source "$VENV/bin/activate"
pip install --upgrade pip wheel
pip install "$DOWNLOADS"/hailo_dataflow_compiler-*.whl
pip install "$DOWNLOADS"/hailo_model_zoo-*.whl
pip install pyyaml

echo
echo ">> Test:"
hailo --version || true
hailomz --help >/dev/null && echo "hailomz ist installiert."
echo
echo "Fertig! In jedem neuen Terminal zuerst aktivieren mit:"
echo "    source $VENV/bin/activate"
