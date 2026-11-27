# Schritt 5: Erkennung auf dem Raspberry Pi 5 mit Hailo-8

**Ziel:** Der Pi erkennt live mit der Kamera Hornissen, speichert Beweisfotos und löst einen Alarm aus.

**Dauer:** Einrichtung ca. 30 Minuten, danach läuft das System dauerhaft.

---

## Hardware

- Raspberry Pi 5 (4 oder 8 GB) mit **aktivem Kühler**
- Raspberry Pi **AI HAT+ (26 TOPS, Hailo-8)** bzw. M.2-HAT mit Hailo-8-Modul
- Raspberry Pi Kamera Modul 3 (oder USB-Webcam)
- offizielles 27-W-Netzteil
- microSD-Karte mit **Raspberry Pi OS (64 Bit, Bookworm oder neuer)**

## Hintergrund: Was passiert auf dem Pi?

```
 Kamera ──> Bild 1280x960 ──> Letterbox 640x640 ──> Hailo-8 ──> Rahmen + Art ──> Alarm / Foto / Livebild
            (CPU des Pi)       (CPU des Pi)          (ca. 10 ms)    (CPU des Pi)
```

Die eigentliche „Denkarbeit“ (Millionen von Multiplikationen) macht der Hailo-8. Der Pi kümmert sich um Kamera, Vor- und Nachbereitung.

**Letterbox:** Das Netz erwartet ein quadratisches Bild, die Kamera liefert 4:3. Statt das Bild zu verzerren (Hornissen würden dicker aussehen!), wird es verkleinert und oben/unten mit grauen Balken aufgefüllt, genau wie beim Training.

---

## Anleitung

### 5.1 Projekt auf den Pi kopieren

Der Pi braucht nur drei Dinge: `config/`, `modelle/hornissen.hef` und `schritt5_raspberry_pi/`. Vom PC aus (PowerShell oder Terminal, im Projektordner):

```bash
ssh <benutzer>@<IP-des-Pi> "mkdir -p ~/hornissen-hailo/modelle"
scp -r config schritt5_raspberry_pi <benutzer>@<IP-des-Pi>:~/hornissen-hailo/
scp modelle/hornissen.hef <benutzer>@<IP-des-Pi>:~/hornissen-hailo/modelle/
```

### 5.2 Software installieren (einmalig)

Per SSH auf dem Pi anmelden (`ssh <benutzer>@<IP-des-Pi>`), dann:

```bash
cd ~/hornissen-hailo
bash schritt5_raspberry_pi/install_pi.sh
sudo reboot
```

### 5.3 Hardware testen

```bash
hailortcli fw-control identify     # muss "Hailo-8" anzeigen
rpicam-hello -t 5000                # Kamera-Test
```

### 5.4 Demo mit dem Beispielmodell

Bevor ihr euer eigenes Modell testet, prüft die Kette mit Hailos fertigem COCO-Modell (erkennt Personen, Tassen, Handys ...):

```bash
cd ~/hornissen-hailo
python3 schritt5_raspberry_pi/erkennen.py --demo --web
```

Auf einem Laptop/Handy im selben Netz `http://<IP-des-Pi>:8000` öffnen. Ihr seht das Livebild mit Rahmen. 🎉

> Auf dem Pi immer `python3` **ohne** virtuelle Umgebung verwenden, weil die Hailo- und Kamera-Bibliotheken systemweit installiert sind.

### 5.5 Eigenes Modell

```bash
python3 schritt5_raspberry_pi/erkennen.py --web
```

Weitere Möglichkeiten:

| Option | Wirkung |
|---|---|
| `--bilder ordner/` | Bilder aus einem Ordner auswerten statt Kamera (gut zum Testen mit den Testbildern!) |
| `--usb` | USB-Webcam statt Pi-Kamera |
| `--schwelle 0.6` | nur Erkennungen mit mindestens 60 % Sicherheit |
| `--bestaetigung 5` | Alarm erst nach 5 Bildern in Folge |
| `--anzeige` | Fenster auf dem Pi-Desktop (nur mit Monitor) |

Bei einer Asiatischen Hornisse landen ein Foto in `aufnahmen/` und eine Zeile in `aufnahmen/erkennungen.csv`.

### 5.6 Dauerbetrieb

```bash
bash schritt5_raspberry_pi/install_pi.sh --dienst          # mit Pi-Kamera
bash schritt5_raspberry_pi/install_pi.sh --dienst --usb    # mit USB-Webcam
sudo reboot
```

Jetzt startet die Erkennung bei jedem Einschalten automatisch.

---

## Eure Erweiterungen

In `erkennen.py` gibt es die Funktion **`alarm_ausloesen()`**. Dort könnt ihr eigene Ideen einbauen:

- Summer/LED über GPIO (`from gpiozero import Buzzer`)
- Push-Nachricht aufs Handy (z. B. über [ntfy.sh](https://ntfy.sh))
- Statistik: Wann am Tag kommen die meisten Hornissen? (Auswertung der CSV-Datei)
- Kamera-Standort: Bienenstock-Flugloch, Köderstation, Hornissenfalle?

## Wichtig: Meldepflicht

Die Asiatische Hornisse ist eine invasive Art (EU-Verordnung 1143/2014). Funde sollten gemeldet werden. Recherchiert als Teil des Projekts, wie der aktuelle Meldeweg in NRW aussieht (Landesamt für Natur und Umwelt, Neobiota-Meldeportal, örtlicher Imkerverein). Ein Fotobeleg aus eurem System ist dafür ideal!

## Häufige Probleme

| Problem | Lösung |
|---|---|
| `hailortcli` findet kein Gerät | HAT richtig aufgesteckt? Flachbandkabel? `sudo reboot` nach Installation gemacht? |
| Versionsfehler beim Laden der `.hef` | HEF mit einer anderen Hailo-Version kompiliert als auf dem Pi installiert, siehe Schritt 4.3 |
| Kamera nicht gefunden | `rpicam-hello --list-cameras`; Kabel prüfen (Kontakte richtig herum?) |
| Viele Fehlalarme | `--schwelle` erhöhen, mehr Störbilder und eigene Fotos vom Standort labeln und neu trainieren |
