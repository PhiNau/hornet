#!/usr/bin/env python3
"""
Schritt 2a: Label Studio vorbereiten
====================================

Erzeugt aus config/klassen.yaml die "Labeling-Oberfläche" für Label Studio
(Datei label_config.xml) und zeigt, wie Label Studio gestartet werden muss,
damit es die Bilder direkt aus dem Ordner daten/rohbilder lesen kann.

    python schritt2_labeln/label_studio_vorbereiten.py
"""

import platform
from pathlib import Path

import yaml

PROJEKT = Path(__file__).resolve().parents[1]
KONFIG = PROJEKT / "config" / "klassen.yaml"
AUSGABE = Path(__file__).resolve().parent / "label_config.xml"
DATEN = PROJEKT / "daten"

# Gut unterscheidbare Farben für die Rahmen
FARBEN = ["#e6194b", "#f58231", "#ffe119", "#3cb44b", "#4363d8", "#911eb4", "#42d4f4", "#f032e6"]


def main():
    with open(KONFIG, encoding="utf-8") as f:
        konfig = yaml.safe_load(f)

    zeilen = []
    for nr, k in enumerate(konfig["klassen"]):
        farbe = FARBEN[nr % len(FARBEN)]
        zeilen.append(f'    <Label value="{k["name"]}" background="{farbe}" '
                      f'hotkey="{nr + 1}"/>  <!-- {k["anzeige"]} -->')

    xml = (
        "<View>\n"
        '  <Header value="Zeichne um JEDES Insekt einen Rahmen und wähle die Art (Tasten 1, 2, 3 ...)."/>\n'
        '  <Image name="image" value="$image" zoom="true" zoomControl="true"/>\n'
        '  <RectangleLabels name="label" toName="image" strokeWidth="3">\n'
        + "\n".join(zeilen) + "\n"
        "  </RectangleLabels>\n"
        "</View>\n"
    )
    AUSGABE.write_text(xml, encoding="utf-8")
    print(f"Labeling-Oberfläche gespeichert in: {AUSGABE}\n")
    print(xml)

    # Startbefehl für Label Studio mit Zugriff auf lokale Dateien
    print("=" * 70)
    print("So startet ihr Label Studio (im Projektordner, Label-Studio-Umgebung .venv-label):\n")
    if platform.system() == "Windows":
        print(f'  .venv-label\\Scripts\\activate')
        print(f'  set LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true')
        print(f'  set LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT={DATEN}')
        print(f'  label-studio start\n')
        print("  (In PowerShell stattdessen:  $env:LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=\"true\"  usw.)")
    else:
        print(f'  source .venv-label/bin/activate')
        print(f'  export LABEL_STUDIO_LOCAL_FILES_SERVING_ENABLED=true')
        print(f'  export LABEL_STUDIO_LOCAL_FILES_DOCUMENT_ROOT="{DATEN}"')
        print(f'  label-studio start')
    print("\nFehlermeldung 'label-studio wurde nicht gefunden'? Dann ist .venv-label nicht aktiv")
    print("oder Label Studio nicht installiert (pip install label-studio "sentry-sdk<3"). Alternative:")
    print("  python -m label_studio.server start")
    print("\nBeim Einbinden der Bilder (Settings > Cloud Storage > Add Source Storage > Local files)")
    print("gebt ihr als 'Absolute local path' z. B. ein:")
    for k in konfig["klassen"]:
        print(f"  {DATEN / 'rohbilder' / k['name']}")
    print("=" * 70)


if __name__ == "__main__":
    main()
