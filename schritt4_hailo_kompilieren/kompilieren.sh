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
