#!/usr/bin/env python3
"""
Schritt 2b: Aus den Label-Studio-Exporten einen Trainingsdatensatz bauen
=========================================================================

Label Studio exportiert eure Rahmen im YOLO-Format: pro Bild eine Textdatei,
in der jede Zeile ein Insekt beschreibt:

    <klassennummer> <x_mitte> <y_mitte> <breite> <höhe>      (alle Werte 0 bis 1)

Dieses Skript
  1. liest einen oder mehrere Exporte ein (z. B. von verschiedenen Laptops),
  2. bringt die Klassennummern in die Reihenfolge aus config/klassen.yaml,
  3. ordnet jedem Label das passende Bild aus daten/rohbilder zu,
  4. mischt Störbilder (ohne Insekt der gesuchten Klassen) als "Hintergrund" bei,
  5. teilt alles in Trainings-, Validierungs- und Testdaten auf (80/10/10),
  6. schreibt daten/datensatz/data.yaml für das Training
  7. und erzeugt eine Quellenliste QUELLEN.md für alle verwendeten Fotos.

Beispiel:
    python schritt2_labeln/datensatz_erstellen.py daten/exporte/team_a.zip daten/exporte/team_b.zip
"""

import argparse
import csv
import random
import re
import shutil
import sys
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import yaml

PROJEKT = Path(__file__).resolve().parents[1]
KONFIG = PROJEKT / "config" / "klassen.yaml"
ROHBILDER = PROJEKT / "daten" / "rohbilder"
ZIEL = PROJEKT / "daten" / "datensatz"
BILDENDUNGEN = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

# Label Studio setzt hochgeladenen Dateien oft eine Kennung voran, z. B.
# "3f2a9c1d-inat_12345_678.jpg". Diese Vorsilbe entfernen wir zum Vergleichen.
PRAEFIX = re.compile(r"^[0-9a-f]{8}-")


def grundname(dateiname):
    return PRAEFIX.sub("", Path(dateiname).stem)


def entpacke_falls_zip(pfad, tempordner):
    pfad = Path(pfad)
    if pfad.suffix.lower() == ".zip":
        ziel = Path(tempordner) / pfad.stem
        with zipfile.ZipFile(pfad) as z:
            z.extractall(ziel)
        return ziel
    return pfad


def lies_export(ordner, klassen_namen):
    """Liest einen YOLO-Export. Gibt {grundname: (labelzeilen, bildpfad_oder_None)} zurück."""
    klassen_txt = next(ordner.rglob("classes.txt"), None)
    if klassen_txt is None:
        sys.exit(f"In {ordner} gibt es keine classes.txt – ist das ein YOLO-Export aus Label Studio?")
    export_klassen = [z.strip() for z in klassen_txt.read_text(encoding="utf-8").splitlines() if z.strip()]

    # Umrechnungstabelle: Nummer im Export -> Nummer laut klassen.yaml
    umrechnung = {}
    for nr, name in enumerate(export_klassen):
        if name not in klassen_namen:
            sys.exit(f"Klasse '{name}' aus dem Export steht nicht in klassen.yaml! "
                     f"Bitte Labeling-Oberfläche prüfen.")
        umrechnung[nr] = klassen_namen.index(name)

    bilder_im_export = {grundname(b.name): b for b in ordner.rglob("*")
                        if b.suffix.lower() in BILDENDUNGEN}
    ergebnis = {}
    fehlerhaft = 0
    for label in ordner.rglob("*.txt"):
        if label.name == "classes.txt":
            continue
        zeilen = []
        for zeile in label.read_text(encoding="utf-8").splitlines():
            teile = zeile.split()
            if not teile:
                continue
            try:
                k = int(teile[0])
                x, y, b, h = map(float, teile[1:5])
            except (ValueError, IndexError):
                fehlerhaft += 1
                continue
            if k not in umrechnung or not all(0 <= v <= 1 for v in (x, y, b, h)) or b <= 0 or h <= 0:
                fehlerhaft += 1
                continue
            zeilen.append(f"{umrechnung[k]} {x:.6f} {y:.6f} {b:.6f} {h:.6f}")
        name = grundname(label.name)
        ergebnis[name] = (zeilen, bilder_im_export.get(name))
    if fehlerhaft:
        print(f"   ! {fehlerhaft} fehlerhafte Rahmen in {ordner.name} wurden ignoriert")
    return ergebnis


def lies_quellen():
    """Lizenzangaben aus Schritt 1, Schlüssel = Grundname der Bilddatei."""
    quellen = {}
    csv_datei = ROHBILDER / "quellen.csv"
    if csv_datei.exists():
        with open(csv_datei, encoding="utf-8") as f:
            for zeile in csv.DictReader(f):
                quellen[Path(zeile["datei"]).stem] = zeile
    return quellen


def main():
    parser = argparse.ArgumentParser(description="Baut aus Label-Studio-Exporten einen YOLO-Datensatz.")
    parser.add_argument("exporte", nargs="+", help="Export-Ordner oder ZIP-Dateien aus Label Studio")
    parser.add_argument("--hintergrund", type=float, default=0.10,
                        help="Anteil Störbilder ohne Rahmen (Standard 0.10 = 10 %%)")
    parser.add_argument("--aufteilung", default="80/10/10", help="train/val/test in Prozent")
    parser.add_argument("--seed", type=int, default=42, help="Zufallszahl für reproduzierbare Aufteilung")
    args = parser.parse_args()

    with open(KONFIG, encoding="utf-8") as f:
        konfig = yaml.safe_load(f)
    klassen_namen = [k["name"] for k in konfig["klassen"]]

    # Alle Rohbilder nach Grundname auffindbar machen
    rohbilder = {grundname(b.name): b for b in ROHBILDER.rglob("*") if b.suffix.lower() in BILDENDUNGEN}

    # ---- 1.-3. Exporte einlesen und Bilder zuordnen -----------------------
    # Entpackte ZIP-Dateien landen in einem temporären Ordner, der am Ende gelöscht wird.
    temp = tempfile.mkdtemp(prefix="hornissen_export_")
    try:
        erstelle_datensatz(args, klassen_namen, rohbilder, temp)
    finally:
        shutil.rmtree(temp, ignore_errors=True)


def erstelle_datensatz(args, klassen_namen, rohbilder, temp):
    eintraege = {}  # grundname -> (labelzeilen, bildpfad)
    for export in args.exporte:
        ordner = entpacke_falls_zip(export, temp)
        print(f">> lese Export {export}")
        for name, (zeilen, bild) in lies_export(ordner, klassen_namen).items():
            # Bevorzugt das Originalbild aus daten/rohbilder verwenden
            bild = rohbilder.get(name) or bild
            if bild is None:
                print(f"   ! kein Bild zu Label '{name}' gefunden – übersprungen")
                continue
            if name in eintraege:
                print(f"   ! '{name}' wurde mehrfach gelabelt – nehme die Version aus {Path(export).name}")
            eintraege[name] = (zeilen, bild)

    gelabelt = len(eintraege)
    if gelabelt == 0:
        sys.exit("Keine gelabelten Bilder gefunden.")

    # ---- 4. Störbilder als Hintergrund --------------------------------------
    stoer = sorted((ROHBILDER / "_stoerbilder").glob("*")) if (ROHBILDER / "_stoerbilder").exists() else []
    stoer = [b for b in stoer if b.suffix.lower() in BILDENDUNGEN and grundname(b.name) not in eintraege]
    zufall = random.Random(args.seed)
    zufall.shuffle(stoer)
    anzahl_hg = min(len(stoer), int(gelabelt * args.hintergrund / max(1e-9, 1 - args.hintergrund)))
    for b in stoer[:anzahl_hg]:
        eintraege[grundname(b.name)] = ([], b)

    # ---- 5. Aufteilen (je Klasse getrennt, damit alle Teile ausgewogen sind) ---
    gruppen = defaultdict(list)
    for name, (zeilen, _bild) in eintraege.items():
        hauptklasse = int(zeilen[0].split()[0]) if zeilen else -1
        gruppen[hauptklasse].append(name)

    anteile = [int(p) for p in args.aufteilung.split("/")]
    teil_von = {}
    for namen in gruppen.values():
        namen.sort()
        zufall.shuffle(namen)
        n = len(namen)
        n_train = round(n * anteile[0] / 100)
        n_val = round(n * anteile[1] / 100)
        for i, name in enumerate(namen):
            teil_von[name] = "train" if i < n_train else ("val" if i < n_train + n_val else "test")

    # ---- Dateien schreiben ---------------------------------------------------
    if ZIEL.exists():
        print(f">> lösche alten Datensatz {ZIEL}")
        shutil.rmtree(ZIEL)
    for teil in ("train", "val", "test"):
        (ZIEL / "images" / teil).mkdir(parents=True)
        (ZIEL / "labels" / teil).mkdir(parents=True)

    statistik = {t: Counter() for t in ("train", "val", "test")}
    bilder_pro_teil = Counter()
    for name, (zeilen, bildpfad) in eintraege.items():
        teil = teil_von[name]
        shutil.copy2(bildpfad, ZIEL / "images" / teil / f"{name}{bildpfad.suffix.lower()}")
        (ZIEL / "labels" / teil / f"{name}.txt").write_text("\n".join(zeilen) + ("\n" if zeilen else ""), encoding="utf-8")
        bilder_pro_teil[teil] += 1
        for z in zeilen:
            statistik[teil][klassen_namen[int(z.split()[0])]] += 1
        if not zeilen:
            statistik[teil]["(Hintergrund-Bilder)"] += 1

    data_yaml = {
        # Kein "path"-Eintrag: Die Ordner werden relativ zu dieser Datei gesucht.
        # So funktioniert der Datensatz auch nach dem Kopieren (z. B. in Google Colab).
        "train": "images/train",
        "val": "images/val",
        "test": "images/test",
        "nc": len(klassen_namen),
        "names": klassen_namen,
    }
    with open(ZIEL / "data.yaml", "w", encoding="utf-8") as f:
        f.write("# Automatisch erzeugt von schritt2_labeln/datensatz_erstellen.py\n")
        yaml.safe_dump(data_yaml, f, allow_unicode=True, sort_keys=False)

    # ---- 7. Quellenangaben --------------------------------------------------
    quellen = lies_quellen()
    with open(ZIEL / "QUELLEN.md", "w", encoding="utf-8") as f:
        f.write("# Bildnachweise\n\nDieser Datensatz verwendet folgende Fotos:\n\n")
        f.write("| Datei | Art | Urheber/in | Lizenz | Quelle |\n|---|---|---|---|---|\n")
        for name in sorted(eintraege):
            q = quellen.get(name)
            if q:
                urheber = q["urheber"].replace("|", "/")
                f.write(f"| {name} | {q['art']} | {urheber} | {q['lizenz'].upper()} | {q['beobachtung_url']} |\n")
            else:
                f.write(f"| {name} | – | eigenes Foto / unbekannt | – | – |\n")

    # ---- Zusammenfassung ----------------------------------------------------
    print("\n" + "=" * 62)
    print(f"Datensatz erstellt in {ZIEL}")
    print(f"{'':28}{'train':>10}{'val':>10}{'test':>10}")
    print(f"{'Bilder':28}" + "".join(f"{bilder_pro_teil[t]:>10}" for t in ("train", "val", "test")))
    for name in klassen_namen + ["(Hintergrund-Bilder)"]:
        print(f"{name:28}" + "".join(f"{statistik[t][name]:>10}" for t in ("train", "val", "test")))
    print("=" * 62)
    zu_wenig = [n for n in klassen_namen if sum(statistik[t][n] for t in statistik) < 100]
    if zu_wenig:
        print(f"Hinweis: Für {', '.join(zu_wenig)} gibt es weniger als 100 Rahmen. "
              "Das Modell wird diese Klassen kaum lernen. Mehr labeln!")
    print("Nächster Schritt: schritt3_training/README.md")


if __name__ == "__main__":
    main()
