#!/usr/bin/env python3
"""
Schritt 3a: YOLO-Modell trainieren
==================================

Trainiert ein YOLOv8-Objekterkennungsmodell auf eurem Datensatz aus Schritt 2.
Das Training braucht eine NVIDIA-Grafikkarte (CUDA). Ohne Grafikkarte läuft es
zwar auch, aber extrem langsam. Dann besser Google Colab benutzen
(siehe training_colab.ipynb).

Wir starten NICHT bei null, sondern mit einem Modell, das bereits auf dem
großen COCO-Datensatz (80 Alltagsobjekte) vortrainiert ist. Es "kennt" also
schon Kanten, Formen und Farben und muss nur noch unsere Insekten lernen.
Das nennt man Transfer-Lernen (engl. transfer learning).

Beispiele:
    python schritt3_training/trainieren.py                     # Standard: yolov8s, 100 Epochen
    python schritt3_training/trainieren.py --modell yolov8n --epochen 50 --batch 8
    python schritt3_training/trainieren.py --weiter --epochen 40   # eigenes Modell weitertrainieren
"""

import argparse
import shutil
import sys
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[1]
DATENSATZ = PROJEKT / "daten" / "datensatz" / "data.yaml"
ERGEBNISSE = PROJEKT / "ergebnisse" / "training"
MODELLE = PROJEKT / "modelle"


def main():
    parser = argparse.ArgumentParser(description="Trainiert ein YOLOv8-Modell.")
    parser.add_argument("--modell", default="yolov8s", choices=["yolov8n", "yolov8s", "yolov8m"],
                        help="Modellgröße: n = klein/schnell, s = Standard, m = genauer/langsamer")
    parser.add_argument("--epochen", type=int, default=100,
                        help="Wie oft das Modell den ganzen Datensatz durchläuft")
    parser.add_argument("--batch", type=int, default=16,
                        help="Bilder pro Lernschritt. Bei 'out of memory' kleiner wählen (8 oder 4)")
    parser.add_argument("--bildgroesse", type=int, default=640)
    parser.add_argument("--weiter", action="store_true",
                        help="Vom eigenen Modell modelle/hornissen_best.pt aus weitertrainieren "
                             "(z. B. nach dem Hinzufügen von Fernaufnahmen)")
    parser.add_argument("--name", default="hornissen", help="Name des Trainingslaufs")
    parser.add_argument("--daten", default=str(DATENSATZ), help="Pfad zur data.yaml")
    args = parser.parse_args()

    try:
        import torch
        from ultralytics import YOLO
    except ImportError:
        sys.exit("Fehlende Pakete! Bitte zuerst ausführen:  einrichten.bat bzw. einrichten.sh")

    if not Path(args.daten).exists():
        sys.exit(f"{args.daten} fehlt. Habt ihr Schritt 2 (datensatz_erstellen.py) ausgeführt?")

    if torch.cuda.is_available():
        geraet = 0
        print(f"Grafikkarte gefunden: {torch.cuda.get_device_name(0)}")
    else:
        geraet = "cpu"
        print("WARNUNG: Keine NVIDIA-Grafikkarte gefunden. Das Training läuft auf dem Prozessor")
        print("         und kann viele Stunden bis Tage dauern. Tipp: Google Colab benutzen!")

    if args.weiter:
        # Feintuning: Das eigene Modell kennt die Insekten schon und lernt nur dazu.
        start = MODELLE / "hornissen_best.pt"
        if not start.exists():
            sys.exit(f"{start} fehlt. Für --weiter muss schon einmal trainiert worden sein.")
        sicherung = MODELLE / "hornissen_best_vorher.pt"
        shutil.copy2(start, sicherung)
        print(f"Starte vom eigenen Modell {start.name} (Sicherung: {sicherung.name})")
        modell = YOLO(str(start))
    else:
        # Vortrainiertes Modell laden (wird beim ersten Mal automatisch heruntergeladen)
        modell = YOLO(f"{args.modell}.pt")

    modell.train(
        data=args.daten,
        epochs=args.epochen,
        imgsz=args.bildgroesse,
        batch=args.batch,
        device=geraet,
        project=str(ERGEBNISSE),
        name=args.name,
        exist_ok=True,
        patience=25,      # Abbruch, wenn sich 25 Epochen lang nichts verbessert
        # Datenaugmentation: Bilder werden beim Training zufällig verändert,
        # damit das Modell robuster wird. Wichtig: Farben NUR leicht ändern,
        # denn die Farbe unterscheidet Asiatische und Europäische Hornisse!
        hsv_h=0.005,
        hsv_s=0.5,
        hsv_v=0.4,
        fliplr=0.5,
        flipud=0.2,       # Insekten sitzen auch kopfüber
        degrees=15,
        mosaic=1.0,
    )

    bestes = ERGEBNISSE / args.name / "weights" / "best.pt"
    MODELLE.mkdir(exist_ok=True)
    ziel = MODELLE / "hornissen_best.pt"
    shutil.copy2(bestes, ziel)
    print("\n" + "=" * 60)
    print(f"Training fertig! Bestes Modell: {ziel}")
    print(f"Diagramme und Beispielbilder: {ERGEBNISSE / args.name}")
    print("Nächster Schritt: python schritt3_training/testen.py")
    print("=" * 60)


if __name__ == "__main__":
    main()
