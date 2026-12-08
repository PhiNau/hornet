#!/usr/bin/env bash
# =====================================================================
#  Schritt 4b: ONNX-Modell für den Hailo-8 kompilieren  (.onnx -> .hef)
# =====================================================================
#  Voraussetzungen:
#    - dfc_einrichten.sh wurde ausgeführt und die Umgebung ist aktiv:
#          source ~/hailo_dfc_venv/bin/activate
#    - modelle/hornissen.onnx und modelle/kalibrierung/ existieren
#      (aus onnx_export.py)
#
#  Aufruf (im Projektordner):
#      bash schritt4_hailo_kompilieren/kompilieren.sh            # yolov8s
#      bash schritt4_hailo_kompilieren/kompilieren.sh yolov8n    # falls mit yolov8n trainiert
#
#  Was passiert dabei? (dauert 20–90 Minuten)
#    1. Parsen:       Das ONNX-Netz wird in Hailos internes Format übersetzt.
#    2. Optimieren:   Quantisierung auf 8 Bit mit Hilfe der Kalibrierbilder.
#    3. Kompilieren:  Das Netz wird auf die Recheneinheiten des Hailo-8 verteilt.
#  Ergebnis: modelle/hornissen.hef  (HEF = Hailo Executable Format)
# =====================================================================
set -euo pipefail

ARCH="${1:-yolov8s}"
PROJEKT="$(cd "$(dirname "$0")/.." && pwd)"
MODELLE="$PROJEKT/modelle"
ONNX="$MODELLE/hornissen.onnx"
KALIB="$MODELLE/kalibrierung"

command -v hailomz >/dev/null || { echo "FEHLER: hailomz nicht gefunden. Umgebung aktiviert? (source ~/hailo_dfc_venv/bin/activate)"; exit 1; }
[[ -f "$ONNX" ]]  || { echo "FEHLER: $ONNX fehlt (onnx_export.py ausführen)."; exit 1; }
[[ -d "$KALIB" ]] || { echo "FEHLER: $KALIB fehlt (onnx_export.py ausführen)."; exit 1; }

# Anzahl der Klassen aus der zentralen Konfiguration lesen
KLASSEN=$(python3 -c "import yaml;print(len(yaml.safe_load(open('$PROJEKT/config/klassen.yaml',encoding='utf-8'))['klassen']))")
echo ">> Modell: $ARCH   Klassen: $KLASSEN   Zielchip: hailo8"

# Manche Model-Zoo-Pakete (pip) enthalten die NMS-Konfiguration nicht.
# Dann holen wir die passende Datei aus dem offiziellen GitHub-Repo von Hailo.
HMZ_DIR=$(python3 -c "import hailo_model_zoo, os; print(os.path.dirname(hailo_model_zoo.__file__))")
NMS_DIR="$HMZ_DIR/cfg/postprocess_config"
NMS_DATEI="$NMS_DIR/${ARCH}_nms_config.json"
if [[ ! -f "$NMS_DATEI" ]]; then
  HMZ_VERSION=$(python3 -c "import importlib.metadata as m; v=m.version('hailo_model_zoo').split('.'); print(f'v{v[0]}.{v[1]}')")
  echo ">> $(basename "$NMS_DATEI") fehlt im Model Zoo, lade sie für $HMZ_VERSION von GitHub ..."
  mkdir -p "$NMS_DIR"
  curl -fsSL -o "$NMS_DATEI" \
    "https://raw.githubusercontent.com/hailo-ai/hailo_model_zoo/$HMZ_VERSION/hailo_model_zoo/cfg/postprocess_config/${ARCH}_nms_config.json" \
    || { echo "FEHLER: Download fehlgeschlagen. Siehe README Schritt 4 (Häufige Probleme)."; exit 1; }
fi

ARBEIT="$MODELLE/hailo_arbeitsordner"
mkdir -p "$ARBEIT"
cd "$ARBEIT"

# --hw-arch hailo8   : Hailo-8 (26 TOPS). Für das kleinere AI-Kit wäre es hailo8l.
# --classes          : passt die Nachbearbeitung (NMS) an unsere Klassenzahl an.
hailomz compile "$ARCH" \
    --ckpt "$ONNX" \
    --hw-arch hailo8 \
    --calib-path "$KALIB" \
    --classes "$KLASSEN"

cp "$ARCH.hef" "$MODELLE/hornissen.hef"
echo
echo "======================================================"
echo " Fertig: $MODELLE/hornissen.hef"
echo " Diese Datei auf den Raspberry Pi kopieren (Schritt 5)."
echo "======================================================"
