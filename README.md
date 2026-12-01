# 🐝 Hornissen-Erkennung mit Raspberry Pi 5 und Hailo-8

Ein Projekt des Projektkurses **„Smarte Landwirtschaft“** (Q2): Wir bauen ein System, das die **Asiatische Hornisse** (*Vespa velutina*) per Kamera und künstlicher Intelligenz erkennt, bevor sie Bienenvölker schädigt.

Alle Schritte, vom Sammeln der Bilder bis zur Live-Erkennung, machen wir selbst.

---

## Warum?

Die Asiatische Hornisse breitet sich seit 2004 von Frankreich aus in Europa aus und ist inzwischen auch in NRW angekommen. Sie jagt vor allem **Honigbienen** direkt vor dem Bienenstock. Für Imkerinnen und Imker ist es wichtig, sie früh zu entdecken. Gleichzeitig ist die heimische **Europäische Hornisse** (*Vespa crabro*) geschützt und darf nicht bekämpft werden. Unser System muss beide also zuverlässig **unterscheiden**.

## Die Pipeline im Überblick

```
┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐   ┌─────────────────┐
│ 1. BILDER       │   │ 2. LABELN       │   │ 3. TRAINING     │   │ 4. KOMPILIEREN  │   │ 5. ERKENNEN     │
│ sammeln         │──>│ Rahmen zeichnen │──>│ YOLOv8          │──>│ ONNX -> .hef    │──>│ live mit Kamera │
│                 │   │                 │   │                 │   │                 │   │                 │
│ iNaturalist,    │   │ Label Studio    │   │ PC mit GPU oder │   │ Hailo Dataflow  │   │ Raspberry Pi 5  │
│ GBIF            │   │                 │   │ Google Colab    │   │ Compiler (Linux)│   │ + Hailo-8       │
└─────────────────┘   └─────────────────┘   └─────────────────┘   └─────────────────┘   └─────────────────┘
   automatisch          von Hand (Team)       automatisch           automatisch           dauerhaft
```

| Schritt | Ordner | Wo? | Ergebnis |
|---|---|---|---|
| 1 | [`schritt1_bilder_sammeln`](schritt1_bilder_sammeln/README.md) | Schul-PC/Laptop | `daten/rohbilder/` + Lizenzliste |
| 2 | [`schritt2_labeln`](schritt2_labeln/README.md) | Schul-PC/Laptop | `daten/datensatz/` |
| 3 | [`schritt3_training`](schritt3_training/README.md) | PC mit NVIDIA-GPU oder Google Colab | `modelle/hornissen_best.pt` |
| 4 | [`schritt4_hailo_kompilieren`](schritt4_hailo_kompilieren/README.md) | x86-PC mit Ubuntu oder WSL2 | `modelle/hornissen.hef` |
| 5 | [`schritt5_raspberry_pi`](schritt5_raspberry_pi/README.md) | Raspberry Pi 5 + Hailo-8 | Live-Erkennung, Alarmfotos |

> ⚠️ **Wichtig:** Der Hailo-8 kann neuronale Netze nur **ausführen**, nicht **trainieren**. Training braucht eine große Grafikkarte, deshalb findet Schritt 3 auf einem PC oder in der Cloud statt. Warum das so ist, steht in [Schritt 3](schritt3_training/README.md).

**Tipp zum Ausprobieren:** Mit `python3 schritt5_raspberry_pi/erkennen.py --demo --web` könnt ihr den Pi mit Hailos Beispielmodell schon testen, bevor ihr ein eigenes Modell habt.

---

## Schnellstart (PC)

Alle Python-Pakete und die passende Python-Version (3.12) werden vom Werkzeug **[uv](https://docs.astral.sh/uv/)** in **festen Versionen** eingerichtet (Datei `uv.lock`). Administratorrechte sind nicht nötig, und eine vorhandene Python-Installation stört nicht.

```bash
git clone https://github.com/PhiNau/hornet.git hornissen-hailo
cd hornissen-hailo
```

| | Windows | Linux / WSL / macOS |
|---|---|---|
| **Einmalig einrichten** | Doppelklick auf `einrichten.bat` | `bash einrichten.sh` |
| **Umgebung aktivieren** (jedes neue Terminal) | `.venv\Scripts\activate` | `source .venv/bin/activate` |
| **Label Studio starten** (Schritt 2) | Doppelklick auf `schritt2_labeln\label_studio_starten.bat` | `bash schritt2_labeln/label_studio_starten.sh` |

Danach z. B. `python schritt1_bilder_sammeln/bilder_laden.py --test` und den READMEs der einzelnen Schritte folgen.

> Ohne uv geht es auch klassisch mit `pip install -r requirements-pc.txt` in einer eigenen Umgebung mit Python 3.12. Dann müsst ihr die Versionen aber selbst im Griff behalten.

## Ordnerstruktur

```
hornissen-hailo/
├── config/klassen.yaml          <- WELCHE Insekten erkannt werden (zentral für alle Schritte)
├── schritt1_bilder_sammeln/     <- Bilder-Downloader
├── schritt2_labeln/             <- Label Studio + Datensatz bauen
├── schritt3_training/           <- Training (lokal oder Colab) + Testen
├── schritt4_hailo_kompilieren/  <- ONNX-Export und Hailo-Compiler
├── schritt5_raspberry_pi/       <- Erkennung, Installationsskript, Autostart
├── daten/                       <- (entsteht) Rohbilder, Exporte, Datensatz
├── modelle/                     <- (entsteht) .pt, .onnx, .hef
├── ergebnisse/                  <- (entsteht) Trainingskurven, Testergebnisse
└── aufnahmen/                   <- (entsteht, auf dem Pi) Alarmfotos und Protokoll
```

## Vorschlag für die Arbeitsteilung

| Rolle | Aufgaben |
|---|---|
| **Daten-Team** | Schritt 1, Bilder aussortieren, Labelregeln festlegen, Qualitätskontrolle |
| **Label-Team** (alle) | Schritt 2 – jede/r labelt einen Teil |
| **KI-Team** | Schritte 3 und 4, Kennzahlen auswerten, Experimente (n vs. s, Epochen, Schwelle) |
| **Hardware-Team** | Schritt 5, Gehäuse, Stromversorgung, Kamerastandort, Alarm-Erweiterungen |
| **Doku-Team** | Projekttagebuch, Bildnachweise (`QUELLEN.md`), Präsentation |

## Ideen für Experimente und die Facharbeit/Dokumentation

- Wie verändern sich Precision und Recall mit der Schwelle? (Diagramm!)
- Wie viele gelabelte Bilder braucht man wirklich? Training mit 25 %, 50 %, 100 % der Daten vergleichen.
- Wie viel Genauigkeit kostet die 8-Bit-Quantisierung? (`testen.py` am PC vs. `erkennen.py --bilder` auf dem Pi mit denselben Testbildern)
- Funktioniert das Modell mit eigenen Fotos vom Bienenstock genauso gut wie mit iNaturalist-Fotos?
- Stromverbrauch des Systems messen: Wäre ein Betrieb mit Solarpanel und Akku möglich?

## Lizenz und Quellen

- Fotos: Creative-Commons-Lizenzen der jeweiligen Urheber, siehe `daten/rohbilder/quellen.csv` und `daten/datensatz/QUELLEN.md`.
- [Ultralytics YOLOv8](https://github.com/ultralytics/ultralytics) (AGPL-3.0), [Label Studio](https://labelstud.io), [Hailo](https://hailo.ai) Software.
- Inspiriert von [VespAI](https://github.com/andrw3000/vespai) (Universität Exeter), hier aber vollständig neu für die Hailo-Pipeline aufgebaut.
