#!/usr/bin/env python3
"""
Schritt 2c (optional): Künstliche Fernaufnahmen erzeugen
=========================================================

Problem: Fast alle Fotos von iNaturalist sind Nahaufnahmen. Die Hornisse füllt
das halbe Bild. Am Bienenstock ist sie im Kamerabild aber winzig. Das Modell
hat "kleine" Hornissen deshalb nie gesehen.

Idee: Wir schneiden die gelabelten Insekten (mit etwas Umgebung) aus den
Trainingsbildern aus, verkleinern sie stark und setzen sie auf Fotos von
EUREM Kamerastandort. Die Rahmen (Labels) rechnet das Skript automatisch um.
So entstehen viele realistischere Trainingsbilder, ohne neu zu labeln.

Vorbereitung:
  1. Mit der echten Kamera 20–50 Fotos vom Standort machen, auf denen KEIN
     Insekt zu sehen ist (verschiedene Tageszeiten, Licht, Wetter).
  2. Die Fotos in den Ordner  daten/hintergruende/  legen.
  3. Schritt 2 (datensatz_erstellen.py) muss schon gelaufen sein.

Aufruf:
    python schritt2_labeln/fernaufnahmen_erzeugen.py
    python schritt2_labeln/fernaufnahmen_erzeugen.py --pro-bild 2 --min-groesse 15 --max-groesse 60

Achtung: datensatz_erstellen.py löscht beim nächsten Aufruf den ganzen
Datensatz, also auch die Fernaufnahmen. Danach dieses Skript erneut ausführen.
"""

import argparse
import random
import sys
from pathlib import Path

try:
    import cv2
    import numpy as np
except ImportError:
    sys.exit("Fehlende Pakete! Bitte zuerst einrichten.bat bzw. einrichten.sh ausführen.")

PROJEKT = Path(__file__).resolve().parents[1]
DATENSATZ = PROJEKT / "daten" / "datensatz"
HINTERGRUENDE = PROJEKT / "daten" / "hintergruende"
BILDENDUNGEN = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
PRAEFIX = "fern_"          # so erkennt man die künstlichen Bilder am Dateinamen
HINTERGRUND_BREITE = 1280  # so breit liefert auch die Kamera ihre Bilder


def lies_labels(datei):
    """Liest eine YOLO-Labeldatei: Liste von (klasse, x_mitte, y_mitte, breite, höhe)."""
    rahmen = []
    if datei.exists():
        for zeile in datei.read_text(encoding="utf-8").splitlines():
            teile = zeile.split()
            if len(teile) == 5:
                rahmen.append((int(teile[0]), *map(float, teile[1:])))
    return rahmen


def lade_hintergruende():
    bilder = []
    for datei in sorted(HINTERGRUENDE.glob("*")):
        if datei.suffix.lower() not in BILDENDUNGEN:
            continue
        bild = cv2.imread(str(datei))
        if bild is None:
            continue
        h, w = bild.shape[:2]
        faktor = HINTERGRUND_BREITE / w
        bilder.append(cv2.resize(bild, (HINTERGRUND_BREITE, round(h * faktor)), interpolation=cv2.INTER_AREA))
    return bilder


def weiche_maske(breite, hoehe, rand):
    """Maske, die zum Rand hin weich ausläuft. So sieht man keine harten Kanten
    um das eingesetzte Bildstück."""
    maske = np.zeros((hoehe, breite), np.float32)
    r = max(1, min(rand, breite // 3, hoehe // 3))
    maske[r:hoehe - r, r:breite - r] = 1.0
    k = 2 * r + 1
    return cv2.GaussianBlur(maske, (k, k), 0)[..., None]


def erzeuge(quelle, rahmen, hintergrund, ziel_px, zufall):
    """Setzt das Insekt aus 'quelle' verkleinert auf 'hintergrund'.
    ziel_px = gewünschte Länge (längste Seite) des größten Insekts in Pixeln.
    Gibt (neues Bild, neue Rahmen) zurück oder None, wenn es nicht passt."""
    qh, qw = quelle.shape[:2]
    # Rahmen in Pixel umrechnen
    boxen = [(k, (x - b / 2) * qw, (y - h / 2) * qh, (x + b / 2) * qw, (y + h / 2) * qh)
             for k, x, y, b, h in rahmen]
    # Ausschnitt: alle Insekten plus 25 % Rand (damit etwas Umgebung mitkommt)
    x1 = min(b[1] for b in boxen); y1 = min(b[2] for b in boxen)
    x2 = max(b[3] for b in boxen); y2 = max(b[4] for b in boxen)
    rand_x, rand_y = 0.25 * (x2 - x1), 0.25 * (y2 - y1)
    ax1, ay1 = int(max(0, x1 - rand_x)), int(max(0, y1 - rand_y))
    ax2, ay2 = int(min(qw, x2 + rand_x)), int(min(qh, y2 + rand_y))
    ausschnitt = quelle[ay1:ay2, ax1:ax2]
    if ausschnitt.size == 0:
        return None

    # Verkleinerungsfaktor: größtes Insekt soll ziel_px lang werden
    groesste = max(max(b[3] - b[1], b[4] - b[2]) for b in boxen)
    faktor = ziel_px / groesste
    if faktor >= 1:
        return None  # Insekt ist schon klein genug, nichts zu tun
    neu_w, neu_h = max(2, round(ausschnitt.shape[1] * faktor)), max(2, round(ausschnitt.shape[0] * faktor))
    klein = cv2.resize(ausschnitt, (neu_w, neu_h), interpolation=cv2.INTER_AREA)

    hh, hw = hintergrund.shape[:2]
    if neu_w >= hw or neu_h >= hh:
        return None
    px, py = zufall.randint(0, hw - neu_w), zufall.randint(0, hh - neu_h)
    ergebnis = hintergrund.copy()
    stelle = ergebnis[py:py + neu_h, px:px + neu_w].astype(np.float32)

    # Helligkeit leicht an die Umgebung anpassen (wirkt natürlicher)
    klein = klein.astype(np.float32)
    klein *= (0.6 + 0.4 * stelle.mean() / max(1.0, klein.mean()))
    klein = np.clip(klein, 0, 255)

    maske = weiche_maske(neu_w, neu_h, rand=max(2, min(neu_w, neu_h) // 6))
    ergebnis[py:py + neu_h, px:px + neu_w] = (maske * klein + (1 - maske) * stelle).astype(np.uint8)

    # Leichte Unschärfe, wie bei einer echten Kamera aus der Entfernung
    if zufall.random() < 0.5:
        ergebnis = cv2.GaussianBlur(ergebnis, (3, 3), 0)

    neue_rahmen = []
    for k, bx1, by1, bx2, by2 in boxen:
        nx1 = px + (bx1 - ax1) * faktor; ny1 = py + (by1 - ay1) * faktor
        nx2 = px + (bx2 - ax1) * faktor; ny2 = py + (by2 - ay1) * faktor
        nx1, nx2 = max(0, nx1), min(hw, nx2)
        ny1, ny2 = max(0, ny1), min(hh, ny2)
        if nx2 - nx1 < 2 or ny2 - ny1 < 2:
            continue
        neue_rahmen.append((k, (nx1 + nx2) / 2 / hw, (ny1 + ny2) / 2 / hh, (nx2 - nx1) / hw, (ny2 - ny1) / hh))
    return (ergebnis, neue_rahmen) if neue_rahmen else None


def main():
    parser = argparse.ArgumentParser(description="Erzeugt künstliche Fernaufnahmen für das Training.")
    parser.add_argument("--pro-bild", type=int, default=1,
                        help="Wie viele Fernaufnahmen pro gelabeltem Bild (Standard 1)")
    parser.add_argument("--min-groesse", type=int, default=20,
                        help="Kleinste Insektenlänge in Pixeln (bei 1280 px Bildbreite)")
    parser.add_argument("--max-groesse", type=int, default=120,
                        help="Größte Insektenlänge in Pixeln (bei 1280 px Bildbreite)")
    parser.add_argument("--beispiele", type=int, default=6,
                        help="So viele Ergebnisbilder mit eingezeichneten Rahmen zur Kontrolle speichern")
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    if not (DATENSATZ / "data.yaml").exists():
        sys.exit("Kein Datensatz gefunden. Zuerst schritt2_labeln/datensatz_erstellen.py ausführen.")
    HINTERGRUENDE.mkdir(parents=True, exist_ok=True)
    hintergruende = lade_hintergruende()
    if not hintergruende:
        sys.exit(f"Keine Hintergrundbilder gefunden. Bitte 20–50 Fotos vom Kamerastandort "
                 f"(ohne Insekten) in {HINTERGRUENDE} legen.")
    print(f">> {len(hintergruende)} Hintergrundbilder geladen")

    zufall = random.Random(args.seed)
    kontrolle = PROJEKT / "ergebnisse" / "fernaufnahmen_beispiele"
    kontrolle.mkdir(parents=True, exist_ok=True)
    for alt in kontrolle.glob("*.jpg"):
        alt.unlink()
    beispiele = 0

    # Nur train und val: Die Testbilder bleiben unverändert für eine ehrliche Bewertung.
    for teil in ("train", "val"):
        bildordner = DATENSATZ / "images" / teil
        labelordner = DATENSATZ / "labels" / teil
        # Alte Fernaufnahmen entfernen, damit ein erneuter Aufruf nichts verdoppelt
        for alt in list(bildordner.glob(PRAEFIX + "*")) + list(labelordner.glob(PRAEFIX + "*")):
            alt.unlink()

        neu = 0
        for bilddatei in sorted(bildordner.glob("*")):
            if bilddatei.suffix.lower() not in BILDENDUNGEN:
                continue
            rahmen = lies_labels(labelordner / f"{bilddatei.stem}.txt")
            if not rahmen:
                continue  # Hintergrundbilder ohne Insekt überspringen
            quelle = cv2.imread(str(bilddatei))
            if quelle is None:
                continue
            for nr in range(args.pro_bild):
                ziel_px = zufall.uniform(args.min_groesse, args.max_groesse)
                ergebnis = erzeuge(quelle, rahmen, zufall.choice(hintergruende), ziel_px, zufall)
                if ergebnis is None:
                    continue
                bild, neue_rahmen = ergebnis
                name = f"{PRAEFIX}{bilddatei.stem}_{nr}"
                cv2.imwrite(str(bildordner / f"{name}.jpg"), bild, [cv2.IMWRITE_JPEG_QUALITY, 92])
                (labelordner / f"{name}.txt").write_text(
                    "".join(f"{k} {x:.6f} {y:.6f} {b:.6f} {h:.6f}\n" for k, x, y, b, h in neue_rahmen),
                    encoding="utf-8")
                neu += 1
                if beispiele < args.beispiele:
                    vorschau = bild.copy()
                    bh, bw = vorschau.shape[:2]
                    for k, x, y, b, h in neue_rahmen:
                        p1 = (int((x - b / 2) * bw) - 3, int((y - h / 2) * bh) - 3)
                        p2 = (int((x + b / 2) * bw) + 3, int((y + h / 2) * bh) + 3)
                        cv2.rectangle(vorschau, p1, p2, (0, 0, 255), 2)
                    cv2.imwrite(str(kontrolle / f"{name}.jpg"), vorschau)
                    beispiele += 1
        print(f"   {teil}: {neu} Fernaufnahmen erzeugt")

    print(f"\nFertig! Kontrollbilder mit Rahmen: {kontrolle}")
    print("Bitte ansehen: Sehen die eingesetzten Insekten glaubwürdig aus? Stimmen die Rahmen?")
    print("Nächster Schritt: Weitertrainieren, siehe schritt3_training/README.md (Option --weiter).")


if __name__ == "__main__":
    main()
