#!/usr/bin/env python3
"""
Schritt 4a: Modell ins ONNX-Format exportieren und Kalibrierbilder bereitstellen
================================================================================

ONNX ("Open Neural Network Exchange") ist ein neutrales Austauschformat für
neuronale Netze. Der Hailo-Compiler kann PyTorch-Dateien (.pt) nicht direkt
lesen, wohl aber ONNX.

Außerdem braucht der Compiler "Kalibrierbilder": Der Hailo-8 rechnet mit
8-Bit-Ganzzahlen statt mit Kommazahlen (Quantisierung). Um die Zahlenbereiche
richtig zu wählen, schaut sich der Compiler einige hundert typische Bilder an.

    python schritt4_hailo_kompilieren/onnx_export.py

Hinweis: Wer in Colab trainiert hat, hat hornissen.onnx schon. Dann einfach
    python schritt4_hailo_kompilieren/onnx_export.py --nur-kalibrierung
"""

import argparse
import random
import shutil
import sys
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[1]
MODELLE = PROJEKT / "modelle"
TRAINBILDER = PROJEKT / "daten" / "datensatz" / "images" / "train"
KALIB = MODELLE / "kalibrierung"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--modell", default=str(MODELLE / "hornissen_best.pt"))
    parser.add_argument("--anzahl-kalibrierbilder", type=int, default=1024)
    parser.add_argument("--nur-kalibrierung", action="store_true",
                        help="kein ONNX-Export, nur Kalibrierbilder kopieren")
    args = parser.parse_args()

    if not args.nur_kalibrierung:
        try:
            from ultralytics import YOLO
        except ImportError:
            sys.exit("Fehlende Pakete! Bitte zuerst ausführen:  pip install -r requirements-pc.txt")
        if not Path(args.modell).exists():
            sys.exit(f"{args.modell} fehlt. Erst Schritt 3 ausführen!")
        # opset=11 und 640x640 sind die Einstellungen, die der Hailo Model Zoo erwartet.
        pfad = YOLO(args.modell).export(format="onnx", imgsz=640, opset=11, simplify=True)
        shutil.copy2(pfad, MODELLE / "hornissen.onnx")
        print(f"ONNX-Modell: {MODELLE / 'hornissen.onnx'}")

    bilder = sorted(p for p in TRAINBILDER.glob("*") if p.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if not bilder:
        sys.exit(f"Keine Trainingsbilder in {TRAINBILDER} gefunden (Schritt 2).")
    random.Random(0).shuffle(bilder)
    if KALIB.exists():
        shutil.rmtree(KALIB)
    KALIB.mkdir(parents=True)
    for b in bilder[: args.anzahl_kalibrierbilder]:
        shutil.copy2(b, KALIB / b.name)
    print(f"{min(len(bilder), args.anzahl_kalibrierbilder)} Kalibrierbilder in {KALIB}")
    print("\nNächster Schritt: Ordner 'modelle' auf den Linux-Rechner bzw. in WSL kopieren")
    print("und dort  bash schritt4_hailo_kompilieren/kompilieren.sh  ausführen.")


if __name__ == "__main__":
    main()
