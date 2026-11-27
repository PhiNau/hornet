#!/usr/bin/env python3
"""
Schritt 1: Trainingsbilder aus dem Internet herunterladen
=========================================================

Dieses Skript lädt Fotos von Insekten aus zwei großen Citizen-Science-
Datenbanken herunter:

  * iNaturalist (https://www.inaturalist.org)  – Standard
  * GBIF        (https://www.gbif.org)         – Alternative

Es werden NUR Fotos mit freien Creative-Commons-Lizenzen geladen. Für jedes
Bild wird festgehalten, wer es fotografiert hat und unter welcher Lizenz es
steht (Datei daten/rohbilder/quellen.csv). Das ist wichtig, weil wir fremde
Fotos verwenden und die Urheber nennen müssen!

Welche Insekten geladen werden, steht in config/klassen.yaml.

Beispiele:
    python bilder_laden.py --test                 # nur 5 Bilder pro Art (zum Ausprobieren)
    python bilder_laden.py                        # alles laut klassen.yaml
    python bilder_laden.py --klasse asiatische_hornisse --max 100
    python bilder_laden.py --quelle gbif          # GBIF statt iNaturalist
"""

import argparse
import csv
import hashlib
import sys
import time
from pathlib import Path

try:
    import requests
    import yaml
except ImportError:
    sys.exit("Fehlende Pakete! Bitte zuerst ausführen:  pip install -r requirements-pc.txt")

# ---------------------------------------------------------------------------
# Pfade: Alles wird relativ zum Projektordner gespeichert.
# ---------------------------------------------------------------------------
PROJEKT = Path(__file__).resolve().parents[1]
KONFIG = PROJEKT / "config" / "klassen.yaml"
ZIEL = PROJEKT / "daten" / "rohbilder"
QUELLEN_CSV = ZIEL / "quellen.csv"

# Die Datenbanken möchten wissen, wer anfragt. Wir senden nur einen
# allgemeinen Namen (keine persönlichen Daten).
HEADERS = {"User-Agent": "Schulprojekt-Hornissenerkennung/1.0 (Bildungszwecke)"}

# iNaturalist bittet um höchstens ca. 1 Anfrage pro Sekunde. Wir sind höflich.
PAUSE_API = 1.0
PAUSE_DOWNLOAD = 0.3

CSV_SPALTEN = ["datei", "klasse", "art", "quelle", "beobachtung_url",
               "foto_url", "lizenz", "urheber"]


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------
def lade_konfig():
    with open(KONFIG, encoding="utf-8") as f:
        return yaml.safe_load(f)


def hole_json(url, params):
    """Fragt eine Web-API an und gibt die Antwort als Python-Dictionary zurück.
    Bei Fehlern wird bis zu 3x erneut versucht."""
    for versuch in range(3):
        try:
            antwort = requests.get(url, params=params, headers=HEADERS, timeout=30)
            if antwort.status_code == 429:          # "Too many requests"
                print("   ... Server bittet um Pause, warte 30 s")
                time.sleep(30)
                continue
            antwort.raise_for_status()
            return antwort.json()
        except requests.RequestException as fehler:
            print(f"   ! Anfrage fehlgeschlagen ({fehler}), neuer Versuch ...")
            time.sleep(5 * (versuch + 1))
    return None


def lade_datei(url, ziel):
    """Lädt ein Bild herunter. Gibt die Bytes zurück oder None bei Fehler."""
    try:
        antwort = requests.get(url, headers=HEADERS, timeout=60)
        antwort.raise_for_status()
        if not antwort.headers.get("Content-Type", "").startswith("image"):
            return None
        ziel.write_bytes(antwort.content)
        return antwort.content
    except requests.RequestException as fehler:
        print(f"   ! Download fehlgeschlagen: {fehler}")
        return None


def lizenz_aus_url(url):
    """GBIF gibt Lizenzen als Link an. Wir wandeln sie in Kurzform um (z. B. 'cc-by')."""
    url = (url or "").lower()
    if "publicdomain/zero" in url or url in ("cc0_1_0", "cc0"):
        return "cc0"
    for kurz in ("by-nc-sa", "by-nc-nd", "by-nc", "by-sa", "by-nd", "by"):
        if f"/licenses/{kurz}/" in url or url.startswith(f"cc_{kurz.replace('-', '_')}"):
            return "cc-" + kurz
    return url or "unbekannt"


# ---------------------------------------------------------------------------
# Quelle 1: iNaturalist
# ---------------------------------------------------------------------------
def inat_taxon_id(wissenschaftlicher_name):
    """Sucht die interne Nummer (taxon_id) einer Art/Gattung bei iNaturalist."""
    daten = hole_json("https://api.inaturalist.org/v1/taxa",
                      {"q": wissenschaftlicher_name, "is_active": "true"})
    time.sleep(PAUSE_API)
    if not daten:
        return None
    for taxon in daten.get("results", []):
        if taxon.get("name", "").lower() == wissenschaftlicher_name.lower():
            return taxon["id"]
    return None


def inat_fotos(wissenschaftlicher_name, lizenzen, anzahl, alle_fotos):
    """Liefert nacheinander Foto-Informationen (als Dictionary) von iNaturalist."""
    taxon_id = inat_taxon_id(wissenschaftlicher_name)
    if taxon_id is None:
        print(f"   ! '{wissenschaftlicher_name}' wurde bei iNaturalist nicht gefunden.")
        return
    print(f"   iNaturalist taxon_id = {taxon_id}")

    geliefert = 0
    id_unter = None  # zum "Weiterblättern" durch die Ergebnisse
    while geliefert < anzahl:
        params = {
            "taxon_id": taxon_id,
            "photos": "true",
            "photo_license": ",".join(lizenzen),
            "quality_grade": "research",   # nur von der Community bestätigte Bestimmungen
            "per_page": 200,
            "order_by": "id",
            "order": "desc",
        }
        if id_unter:
            params["id_below"] = id_unter
        daten = hole_json("https://api.inaturalist.org/v1/observations", params)
        time.sleep(PAUSE_API)
        if not daten or not daten.get("results"):
            return  # keine weiteren Beobachtungen

        for beob in daten["results"]:
            id_unter = beob["id"]
            fotos = beob.get("photos", [])
            if not alle_fotos:
                fotos = fotos[:1]  # nur das erste Foto pro Beobachtung (vermeidet Fast-Duplikate)
            for foto in fotos:
                lizenz = (foto.get("license_code") or "").lower()
                if lizenz not in lizenzen or not foto.get("url"):
                    continue
                yield {
                    "id": f"inat_{beob['id']}_{foto['id']}",
                    # Die API liefert ein Mini-Vorschaubild ("square"). "large" = max. 1024 px.
                    "foto_url": foto["url"].replace("square", "large"),
                    "beobachtung_url": beob.get("uri", ""),
                    "lizenz": lizenz,
                    "urheber": foto.get("attribution", ""),
                }
                geliefert += 1
                if geliefert >= anzahl:
                    return


# ---------------------------------------------------------------------------
# Quelle 2: GBIF
# ---------------------------------------------------------------------------
def gbif_fotos(wissenschaftlicher_name, lizenzen, anzahl, alle_fotos):
    """Liefert nacheinander Foto-Informationen von GBIF."""
    treffer = hole_json("https://api.gbif.org/v1/species/match",
                        {"name": wissenschaftlicher_name})
    if not treffer or "usageKey" not in treffer:
        print(f"   ! '{wissenschaftlicher_name}' wurde bei GBIF nicht gefunden.")
        return
    taxon_key = treffer["usageKey"]
    print(f"   GBIF taxonKey = {taxon_key}")

    geliefert, offset = 0, 0
    while geliefert < anzahl:
        daten = hole_json("https://api.gbif.org/v1/occurrence/search", {
            "taxonKey": taxon_key, "mediaType": "StillImage",
            "limit": 300, "offset": offset,
        })
        time.sleep(PAUSE_API)
        if not daten or not daten.get("results"):
            return
        offset += len(daten["results"])

        for beob in daten["results"]:
            medien = [m for m in beob.get("media", []) if m.get("type") == "StillImage"]
            if not alle_fotos:
                medien = medien[:1]
            for nr, m in enumerate(medien):
                lizenz = lizenz_aus_url(m.get("license") or beob.get("license"))
                if lizenz not in lizenzen or not m.get("identifier"):
                    continue
                yield {
                    "id": f"gbif_{beob['key']}_{nr}",
                    "foto_url": m["identifier"],
                    "beobachtung_url": f"https://www.gbif.org/occurrence/{beob['key']}",
                    "lizenz": lizenz,
                    "urheber": m.get("rightsHolder") or m.get("creator") or beob.get("recordedBy", ""),
                }
                geliefert += 1
                if geliefert >= anzahl:
                    return
        if daten.get("endOfRecords"):
            return


# ---------------------------------------------------------------------------
# Hauptprogramm
# ---------------------------------------------------------------------------
def lade_art(ordnername, wissenschaft, anzahl, quelle, lizenzen, alle_fotos,
             bekannte_dateien, bekannte_hashes, csv_schreiber):
    ordner = ZIEL / ordnername
    ordner.mkdir(parents=True, exist_ok=True)
    print(f"\n>> {wissenschaft}  ->  {ordner.relative_to(PROJEKT)}  (Ziel: {anzahl} Bilder)")

    quellen_funktion = inat_fotos if quelle == "inat" else gbif_fotos
    neu, uebersprungen = 0, 0
    for foto in quellen_funktion(wissenschaft, lizenzen, anzahl, alle_fotos):
        datei = ordner / f"{foto['id']}.jpg"
        relativ = datei.relative_to(ZIEL).as_posix()
        if relativ in bekannte_dateien:
            uebersprungen += 1
            continue
        inhalt = lade_datei(foto["foto_url"], datei)
        time.sleep(PAUSE_DOWNLOAD)
        if inhalt is None:
            continue
        # Doppelte Bilder (gleicher Inhalt) erkennen und wieder löschen
        pruefsumme = hashlib.md5(inhalt).hexdigest()
        if pruefsumme in bekannte_hashes:
            datei.unlink()
            continue
        bekannte_hashes.add(pruefsumme)
        bekannte_dateien.add(relativ)
        csv_schreiber.writerow({
            "datei": relativ, "klasse": ordnername, "art": wissenschaft,
            "quelle": "iNaturalist" if quelle == "inat" else "GBIF",
            "beobachtung_url": foto["beobachtung_url"], "foto_url": foto["foto_url"],
            "lizenz": foto["lizenz"], "urheber": foto["urheber"],
        })
        neu += 1
        if neu % 25 == 0:
            print(f"   {neu} Bilder geladen ...")
    print(f"   fertig: {neu} neu, {uebersprungen} waren schon vorhanden")


def main():
    parser = argparse.ArgumentParser(description="Lädt frei lizenzierte Insektenfotos herunter.")
    parser.add_argument("--quelle", choices=["inat", "gbif"], default="inat",
                        help="Bilddatenbank (Standard: inat = iNaturalist)")
    parser.add_argument("--klasse", help="nur diese Klasse laden (Name aus klassen.yaml)")
    parser.add_argument("--max", type=int, help="maximale Bildanzahl pro Art (überschreibt klassen.yaml)")
    parser.add_argument("--test", action="store_true", help="nur 5 Bilder pro Art (zum Ausprobieren)")
    parser.add_argument("--ohne-stoerbilder", action="store_true", help="keine Verwechslungs-Arten laden")
    parser.add_argument("--alle-fotos", action="store_true",
                        help="alle Fotos einer Beobachtung laden (sonst nur das erste)")
    args = parser.parse_args()

    konfig = lade_konfig()
    lizenzen = [l.lower() for l in konfig["lizenzen"]]

    # Aufgabenliste zusammenstellen: (Ordnername, wissenschaftlicher Name, Anzahl)
    aufgaben = []
    for k in konfig["klassen"]:
        if args.klasse and k["name"] != args.klasse:
            continue
        aufgaben.append((k["name"], k["wissenschaft"], k["max_bilder"]))
    if not args.ohne_stoerbilder and not args.klasse:
        for s in konfig.get("stoerbilder", []):
            aufgaben.append(("_stoerbilder", s["wissenschaft"], s["max_bilder"]))
    if not aufgaben:
        sys.exit(f"Klasse '{args.klasse}' gibt es nicht in {KONFIG}")

    # Bereits geladene Bilder merken, damit ein Neustart nichts doppelt lädt.
    # Auch Bilder, die ihr beim Aussortieren gelöscht habt, bleiben in der
    # quellen.csv stehen und werden deshalb NICHT erneut heruntergeladen.
    ZIEL.mkdir(parents=True, exist_ok=True)
    bekannte_dateien, bekannte_hashes = set(), set()
    if QUELLEN_CSV.exists():
        with open(QUELLEN_CSV, encoding="utf-8") as f:
            for zeile in csv.DictReader(f):
                bekannte_dateien.add(zeile["datei"])
                pfad = ZIEL / zeile["datei"]
                if pfad.exists():
                    bekannte_hashes.add(hashlib.md5(pfad.read_bytes()).hexdigest())

    neue_csv = not QUELLEN_CSV.exists()
    with open(QUELLEN_CSV, "a", newline="", encoding="utf-8") as f:
        schreiber = csv.DictWriter(f, fieldnames=CSV_SPALTEN)
        if neue_csv:
            schreiber.writeheader()
        for ordnername, wissenschaft, anzahl in aufgaben:
            if args.test:
                anzahl = 5
            elif args.max:
                anzahl = args.max
            lade_art(ordnername, wissenschaft, anzahl, args.quelle, lizenzen,
                     args.alle_fotos, bekannte_dateien, bekannte_hashes, schreiber)
            f.flush()

    print(f"\nFertig! Bilder liegen in: {ZIEL}")
    print(f"Quellen- und Lizenzangaben: {QUELLEN_CSV}")
    print("Nächster Schritt: Bilder durchsehen und unbrauchbare löschen (siehe README).")


if __name__ == "__main__":
    main()
