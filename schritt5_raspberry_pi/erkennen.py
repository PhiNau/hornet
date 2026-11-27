#!/usr/bin/env python3
"""
Schritt 5: Hornissen-Erkennung auf dem Raspberry Pi 5 mit Hailo-8
==================================================================

Das Programm
  1. holt Bilder von der Kamera (Pi-Kamera oder USB-Webcam) oder aus einem Ordner,
  2. lässt das neuronale Netz auf dem Hailo-8 laufen,
  3. zeichnet die erkannten Insekten ein,
  4. speichert bei einer Asiatischen Hornisse ein Foto + Protokolleintrag
     und ruft die Funktion alarm_ausloesen() auf (hier könnt ihr selbst etwas einbauen!),
  5. zeigt optional ein Livebild im Browser (http://<IP-des-Pi>:8000).

Beispiele:
    python3 erkennen.py --demo                   # Test mit Hailos Beispielmodell (erkennt Personen, Tassen ...)
    python3 erkennen.py                          # unser Modell, Pi-Kamera
    python3 erkennen.py --web                    # zusätzlich Livebild im Browser
    python3 erkennen.py --usb                    # USB-Webcam statt Pi-Kamera
    python3 erkennen.py --bilder testbilder/     # Bilder aus einem Ordner auswerten (ohne Kamera)
"""

import argparse
import csv
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np
import yaml

PROJEKT = Path(__file__).resolve().parents[1]
KONFIG = PROJEKT / "config" / "klassen.yaml"
STANDARD_HEF = PROJEKT / "modelle" / "hornissen.hef"
DEMO_HEF = Path("/usr/share/hailo-models/yolov8s_h8.hef")   # kommt mit dem Paket hailo-all
AUFNAHMEN = PROJEKT / "aufnahmen"
PROTOKOLL = AUFNAHMEN / "erkennungen.csv"

COCO = ["person", "bicycle", "car", "motorcycle", "airplane", "bus", "train", "truck", "boat",
        "traffic light", "fire hydrant", "stop sign", "parking meter", "bench", "bird", "cat", "dog",
        "horse", "sheep", "cow", "elephant", "bear", "zebra", "giraffe", "backpack", "umbrella",
        "handbag", "tie", "suitcase", "frisbee", "skis", "snowboard", "sports ball", "kite",
        "baseball bat", "baseball glove", "skateboard", "surfboard", "tennis racket", "bottle",
        "wine glass", "cup", "fork", "knife", "spoon", "bowl", "banana", "apple", "sandwich", "orange",
        "broccoli", "carrot", "hot dog", "pizza", "donut", "cake", "chair", "couch", "potted plant",
        "bed", "dining table", "toilet", "tv", "laptop", "mouse", "remote", "keyboard", "cell phone",
        "microwave", "oven", "toaster", "sink", "refrigerator", "book", "clock", "vase", "scissors",
        "teddy bear", "hair drier", "toothbrush"]


# =====================================================================
#  HIER KÖNNT IHR EIGENE IDEEN EINBAUEN
# =====================================================================
def alarm_ausloesen(art, sicherheit, bilddatei):
    """Wird aufgerufen, wenn eine Alarm-Art (siehe klassen.yaml, alarm: true)
    sicher erkannt wurde. Ideen:
      * Summer oder LED an einem GPIO-Pin (Bibliothek gpiozero)
      * Push-Nachricht aufs Handy (z. B. über ntfy.sh)
      * Eintrag in eine Online-Karte / Meldung an das Landesamt
    """
    print(f"   🚨 ALARM: {art} ({sicherheit:.0%}) -> {bilddatei}")


# =====================================================================
#  Bildvorbereitung: "Letterbox"
# =====================================================================
def letterbox(bild_bgr, groesse):
    """Verkleinert das Kamerabild auf groesse x groesse Pixel, OHNE es zu verzerren.
    Die freien Ränder werden grau aufgefüllt, genau wie beim Training.
    Gibt das RGB-Bild für das Netz und die Umrechnungswerte zurück."""
    h, w = bild_bgr.shape[:2]
    faktor = min(groesse / w, groesse / h)
    neu_w, neu_h = round(w * faktor), round(h * faktor)
    klein = cv2.resize(bild_bgr, (neu_w, neu_h), interpolation=cv2.INTER_LINEAR)
    rand_x, rand_y = (groesse - neu_w) // 2, (groesse - neu_h) // 2
    leinwand = np.full((groesse, groesse, 3), 114, dtype=np.uint8)
    leinwand[rand_y:rand_y + neu_h, rand_x:rand_x + neu_w] = klein
    # OpenCV und die Pi-Kamera liefern BGR, das Netz wurde mit RGB trainiert.
    return cv2.cvtColor(leinwand, cv2.COLOR_BGR2RGB), faktor, rand_x, rand_y


# =====================================================================
#  Das neuronale Netz auf dem Hailo-8
# =====================================================================
class HailoErkenner:
    def __init__(self, hef_pfad, klassennamen):
        try:
            from picamera2.devices import Hailo
        except ImportError:
            sys.exit("Hailo-Software fehlt. Bitte install_pi.sh ausführen (installiert hailo-all).")
        self.hailo = Hailo(str(hef_pfad))
        self.hoehe, self.breite, _ = self.hailo.get_input_shape()
        self.namen = klassennamen
        print(f"Modell geladen: {hef_pfad.name}  (Eingabe {self.breite}x{self.hoehe})")

    def erkenne(self, bild_bgr, schwelle):
        """Gibt eine Liste von (klassennummer, sicherheit, x1, y1, x2, y2) in Pixeln zurück."""
        eingabe, faktor, rand_x, rand_y = letterbox(bild_bgr, self.breite)
        ausgabe = self.hailo.run(eingabe)
        # Der Hailo-8 erledigt auch die "Non-Maximum Suppression" (doppelte Rahmen entfernen).
        # Die Ausgabe ist eine Liste: pro Klasse ein Array mit Zeilen [y1, x1, y2, x2, sicherheit],
        # Koordinaten als Anteil (0 bis 1) des 640x640-Eingabebildes.
        if isinstance(ausgabe, dict):
            ausgabe = next(iter(ausgabe.values()))
        if len(ausgabe) == 1 and len(self.namen) > 1 and isinstance(ausgabe[0], list):
            ausgabe = ausgabe[0]   # bei manchen Versionen zusätzlich verschachtelt
        h, w = bild_bgr.shape[:2]
        treffer = []
        for klasse, erkennungen in enumerate(ausgabe):
            for e in np.asarray(erkennungen).reshape(-1, 5):
                y1, x1, y2, x2, sicherheit = e
                if sicherheit < schwelle:
                    continue
                # zurückrechnen: Netz-Koordinaten -> Pixel im Originalbild
                px = lambda v, rand, grenze: int(np.clip((v * self.breite - rand) / faktor, 0, grenze))
                treffer.append((klasse, float(sicherheit),
                                px(x1, rand_x, w), px(y1, rand_y, h), px(x2, rand_x, w), px(y2, rand_y, h)))
        return treffer

    def schliessen(self):
        self.hailo.close()


# =====================================================================
#  Bildquellen
# =====================================================================
class PiKamera:
    def __init__(self, breite=1280, hoehe=960):
        from picamera2 import Picamera2
        self.cam = Picamera2()
        # "RGB888" liefert die Pixel in der Reihenfolge B, G, R (wie OpenCV).
        konfig = self.cam.create_video_configuration(main={"size": (breite, hoehe), "format": "RGB888"})
        self.cam.configure(konfig)
        self.cam.start()
        time.sleep(1)  # Belichtung einpendeln lassen

    def lies(self):
        return self.cam.capture_array("main")

    def schliessen(self):
        self.cam.stop()


class UsbKamera:
    def __init__(self, nummer=0):
        self.cap = cv2.VideoCapture(nummer)
        # MJPG anfordern: viele Webcams liefern 1280x720 mit 30 Bildern/s nur komprimiert,
        # sonst fällt OpenCV auf 640x480 (YUYV) zurück.
        self.cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        if not self.cap.isOpened():
            sys.exit("USB-Kamera nicht gefunden.")

    def lies(self):
        ok, bild = self.cap.read()
        return bild if ok else None

    def schliessen(self):
        self.cap.release()


# =====================================================================
#  Livebild im Browser (MJPEG-Stream)
# =====================================================================
class WebAnzeige:
    def __init__(self, port):
        self.jpeg = None
        self.lock = threading.Lock()
        anzeige = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                if self.path == "/":
                    seite = ("<html><head><meta charset='utf-8'><title>Hornissen-Kamera</title></head>"
                             "<body style='background:#222;color:#eee;font-family:sans-serif;text-align:center'>"
                             "<h2>Hornissen-Erkennung live</h2><img src='/stream' style='max-width:100%'>"
                             "</body></html>").encode()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.end_headers()
                    self.wfile.write(seite)
                elif self.path == "/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=bild")
                    self.end_headers()
                    try:
                        while True:
                            with anzeige.lock:
                                daten = anzeige.jpeg
                            if daten:
                                self.wfile.write(b"--bild\r\nContent-Type: image/jpeg\r\n\r\n" + daten + b"\r\n")
                            time.sleep(0.1)
                    except (BrokenPipeError, ConnectionResetError):
                        pass
                else:
                    self.send_error(404)

        server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        print(f"Livebild im Browser: http://<IP-des-Pi>:{port}")

    def zeige(self, bild):
        ok, daten = cv2.imencode(".jpg", bild, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if ok:
            with self.lock:
                self.jpeg = daten.tobytes()


# =====================================================================
#  Hauptprogramm
# =====================================================================
FARBEN = [(0, 0, 255), (0, 165, 255), (0, 255, 255), (0, 200, 0), (255, 100, 0), (200, 0, 200)]


def zeichne(bild, treffer, namen):
    for klasse, sicherheit, x1, y1, x2, y2 in treffer:
        farbe = FARBEN[klasse % len(FARBEN)]
        cv2.rectangle(bild, (x1, y1), (x2, y2), farbe, 3)
        text = f"{namen[klasse]} {sicherheit:.0%}"
        (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2)
        cv2.rectangle(bild, (x1, max(0, y1 - th - 10)), (x1 + tw + 6, y1), farbe, -1)
        cv2.putText(bild, text, (x1 + 3, y1 - 6), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)
    return bild


def main():
    parser = argparse.ArgumentParser(description="Hornissen-Erkennung mit Hailo-8")
    parser.add_argument("--modell", default=str(STANDARD_HEF), help="Pfad zur .hef-Datei")
    parser.add_argument("--demo", action="store_true", help="Hailos Beispielmodell (COCO) zum Testen")
    parser.add_argument("--usb", action="store_true", help="USB-Webcam statt Pi-Kamera")
    parser.add_argument("--bilder", help="Ordner oder Bilddatei statt Kamera")
    parser.add_argument("--schwelle", type=float, default=0.5, help="Mindest-Sicherheit (0 bis 1)")
    parser.add_argument("--bestaetigung", type=int, default=3,
                        help="Alarm erst, wenn so viele Bilder hintereinander eine Alarm-Art zeigen")
    parser.add_argument("--pause", type=float, default=10, help="Sekunden zwischen zwei Alarmfotos")
    parser.add_argument("--web", action="store_true", help="Livebild im Browser anbieten")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--anzeige", action="store_true", help="Fenster mit Livebild (nur mit Desktop)")
    args = parser.parse_args()

    # ---- Klassen und Modell --------------------------------------------
    if args.demo:
        hef, namen, alarm_klassen = DEMO_HEF, COCO, set()
        anzeige_namen = COCO
    else:
        with open(KONFIG, encoding="utf-8") as f:
            konfig = yaml.safe_load(f)
        hef = Path(args.modell)
        namen = [k["name"] for k in konfig["klassen"]]
        anzeige_namen = [k["anzeige"] for k in konfig["klassen"]]
        alarm_klassen = {i for i, k in enumerate(konfig["klassen"]) if k.get("alarm")}
    if not hef.exists():
        sys.exit(f"Modell {hef} nicht gefunden. (Testen ohne eigenes Modell: --demo)")

    erkenner = HailoErkenner(hef, namen)
    AUFNAHMEN.mkdir(exist_ok=True)
    neues_protokoll = not PROTOKOLL.exists()
    protokoll = open(PROTOKOLL, "a", newline="", encoding="utf-8")
    schreiber = csv.writer(protokoll)
    if neues_protokoll:
        schreiber.writerow(["zeit", "art", "sicherheit", "x1", "y1", "x2", "y2", "bild"])

    # ---- Modus 1: Bilder aus einem Ordner -------------------------------
    if args.bilder:
        pfad = Path(args.bilder)
        dateien = sorted(pfad.glob("*")) if pfad.is_dir() else [pfad]
        ziel = AUFNAHMEN / "ordner_test"
        ziel.mkdir(exist_ok=True)
        for datei in dateien:
            bild = cv2.imread(str(datei))
            if bild is None:
                continue
            start = time.perf_counter()
            treffer = erkenner.erkenne(bild, args.schwelle)
            dauer = (time.perf_counter() - start) * 1000
            beschreibung = ", ".join(f"{anzeige_namen[k]} {s:.0%}" for k, s, *_ in treffer) or "nichts"
            print(f"{datei.name}: {beschreibung}  ({dauer:.0f} ms)")
            cv2.imwrite(str(ziel / datei.name), zeichne(bild, treffer, anzeige_namen))
        print(f"Ergebnisbilder in {ziel}")
        erkenner.schliessen()
        return

    # ---- Modus 2: Live-Kamera --------------------------------------------
    kamera = UsbKamera() if args.usb else PiKamera()
    web = WebAnzeige(args.port) if args.web else None
    print("Erkennung läuft. Beenden mit Strg + C.")

    serie, letzter_alarm = 0, 0.0
    bilder_gezaehlt, messbeginn = 0, time.time()
    try:
        while True:
            bild = kamera.lies()
            if bild is None:
                continue
            treffer = erkenner.erkenne(bild, args.schwelle)
            alarm_treffer = [t for t in treffer if t[0] in alarm_klassen]

            # Fehlalarme vermeiden: erst nach mehreren Bildern in Folge auslösen
            serie = serie + 1 if alarm_treffer else 0
            if serie >= args.bestaetigung and time.time() - letzter_alarm > args.pause:
                letzter_alarm = time.time()
                zeit = datetime.now()
                datei = AUFNAHMEN / f"{zeit:%Y-%m-%d_%H-%M-%S}.jpg"
                cv2.imwrite(str(datei.with_name(datei.stem + "_original.jpg")), bild)
                cv2.imwrite(str(datei), zeichne(bild.copy(), treffer, anzeige_namen))
                for k, s, x1, y1, x2, y2 in alarm_treffer:
                    schreiber.writerow([zeit.isoformat(timespec="seconds"), namen[k], f"{s:.3f}",
                                        x1, y1, x2, y2, datei.name])
                protokoll.flush()
                bester = max(alarm_treffer, key=lambda t: t[1])
                alarm_ausloesen(anzeige_namen[bester[0]], bester[1], datei)

            if web or args.anzeige:
                ansicht = zeichne(bild.copy(), treffer, anzeige_namen)
                if web:
                    web.zeige(ansicht)
                if args.anzeige:
                    cv2.imshow("Hornissen-Erkennung", ansicht)
                    if cv2.waitKey(1) & 0xFF == ord("q"):
                        break

            bilder_gezaehlt += 1
            if time.time() - messbeginn >= 10:
                print(f"{bilder_gezaehlt / (time.time() - messbeginn):.1f} Bilder/s | "
                      f"aktuell: {', '.join(anzeige_namen[k] for k, *_ in treffer) or '-'}")
                bilder_gezaehlt, messbeginn = 0, time.time()
    except KeyboardInterrupt:
        print("\nBeendet.")
    finally:
        kamera.schliessen()
        erkenner.schliessen()
        protokoll.close()
        cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
