#!/usr/bin/env python3
"""
Schritt 3b: Trainiertes Modell auf dem PC testen
================================================

Drei Möglichkeiten:

    python schritt3_training/testen.py                      # Bewertung auf den Testbildern (Kennzahlen)
    python schritt3_training/testen.py --quelle bild.jpg    # ein Bild oder ein Ordner mit Bildern
    python schritt3_training/testen.py --quelle 0           # Live mit der Webcam (Taste q beendet)

Die Kennzahlen:
  * Precision (Präzision): Von allen Erkennungen, wie viele waren richtig?
                           Niedrig = viele Fehlalarme.
  * Recall (Trefferquote): Von allen echten Insekten, wie viele wurden gefunden?
                           Niedrig = Hornissen werden übersehen.
  * mAP50: Gesamtnote für Erkennung + Lage des Rahmens (1.0 = perfekt).
"""

import argparse
import sys
from pathlib import Path

PROJEKT = Path(__file__).resolve().parents[1]
STANDARD_MODELL = PROJEKT / "modelle" / "hornissen_best.pt"
DATENSATZ = PROJEKT / "daten" / "datensatz" / "data.yaml"


def main():
    parser = argparse.ArgumentParser(description="Testet ein trainiertes YOLO-Modell.")
    parser.add_argument("--modell", default=str(STANDARD_MODELL))
    parser.add_argument("--quelle", help="Bild, Ordner, Video oder Webcam-Nummer (z. B. 0)")
    parser.add_argument("--schwelle", type=float, default=0.5, help="Mindest-Sicherheit (0 bis 1)")
    args = parser.parse_args()

    try:
        from ultralytics import YOLO
    except ImportError:
        sys.exit("Fehlende Pakete! Bitte zuerst ausführen:  pip install -r requirements-pc.txt")
    if not Path(args.modell).exists():
        sys.exit(f"Modell {args.modell} nicht gefunden. Erst trainieren (trainieren.py)!")

    modell = YOLO(args.modell)

    if args.quelle is None:
        # Ehrliche Endbewertung auf den Testbildern, die beim Training nie benutzt wurden
        ergebnis = modell.val(data=str(DATENSATZ), split="test",
                              project=str(PROJEKT / "ergebnisse"), name="test", exist_ok=True)
        print("\n" + "=" * 60)
        print(f"{'Klasse':28}{'Precision':>11}{'Recall':>9}{'mAP50':>8}")
        for i, name in modell.names.items():
            try:
                p, r, map50, _ = ergebnis.box.class_result(list(ergebnis.box.ap_class_index).index(i))
                print(f"{name:28}{p:>11.2f}{r:>9.2f}{map50:>8.2f}")
            except ValueError:
                print(f"{name:28}{'(keine Testbilder)':>28}")
        print(f"{'GESAMT':28}{ergebnis.box.mp:>11.2f}{ergebnis.box.mr:>9.2f}{ergebnis.box.map50:>8.2f}")
        print("=" * 60)
        print(f"Verwechslungsmatrix (confusion_matrix.png) in: {PROJEKT / 'ergebnisse' / 'test'}")
    else:
        quelle = int(args.quelle) if args.quelle.isdigit() else args.quelle
        live = isinstance(quelle, int)
        modell.predict(source=quelle, conf=args.schwelle, show=live, save=not live,
                       project=str(PROJEKT / "ergebnisse"), name="vorhersagen", exist_ok=True)
        if not live:
            print(f"Ergebnisbilder gespeichert in: {PROJEKT / 'ergebnisse' / 'vorhersagen'}")


if __name__ == "__main__":
    main()
