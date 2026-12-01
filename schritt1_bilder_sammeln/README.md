# Schritt 1: Trainingsbilder sammeln

**Ziel:** Für jede Insektenart einige hundert Fotos auf dem eigenen Rechner haben, zusammen mit Angaben zu Fotograf und Lizenz.

**Dauer:** ca. 1 Doppelstunde (das Herunterladen selbst läuft 30–60 Minuten nebenbei)

---

## Hintergrund: Warum brauchen wir so viele Bilder?

Ein neuronales Netz lernt nur aus Beispielen. Damit es die Asiatische Hornisse sicher von der Europäischen Hornisse, Wespen und Bienen unterscheiden kann, muss es jede Art in vielen Situationen gesehen haben: von oben, von der Seite, im Flug, auf Blüten, am Bienenstock, unscharf, im Schatten ...

Als Faustregel gilt: **mindestens 300 gelabelte Bilder pro Klasse**, besser 1000.

## Woher kommen die Bilder?

Aus **iNaturalist**, einer Citizen-Science-Plattform. Dort laden Menschen auf der ganzen Welt Fotos von Tieren und Pflanzen hoch, und die Community bestimmt die Art. Wir laden nur Fotos mit dem Status *Research Grade* (von mehreren Personen bestätigt) und nur solche mit freier **Creative-Commons-Lizenz**.

> 💡 **Urheberrecht:** Die Fotos gehören weiterhin den Fotografinnen und Fotografen. Die Lizenz erlaubt uns die Nutzung, *wenn wir sie nennen*. Deshalb speichert das Skript alle Angaben in `daten/rohbilder/quellen.csv`. Diese Liste gehört später in eure Projektdokumentation!

Welche Arten geladen werden, steht in [`config/klassen.yaml`](../config/klassen.yaml).

---

## Anleitung

### 1. Python-Umgebung einrichten (einmalig)

Im Projektordner `hornissen-hailo`:

- **Windows:** Doppelklick auf `einrichten.bat`
- **Linux / WSL:** `bash einrichten.sh`

Das Skript installiert das Werkzeug *uv*, das automatisch Python 3.12 und alle Pakete in genau den getesteten Versionen besorgt (das dauert beim ersten Mal einige Minuten).

Danach in jedem neuen Terminal die Umgebung aktivieren:

```bash
# Windows:
.venv\Scripts\activate
# Linux / WSL:
source .venv/bin/activate
```

Vor dem Prompt steht jetzt `(hornissen-hailo)` bzw. `(.venv)`. Das bedeutet: Die virtuelle Umgebung ist aktiv.

### 2. Testlauf

```bash
python schritt1_bilder_sammeln/bilder_laden.py --test
```

Es werden nur 5 Bilder pro Art geladen. Schaut in den Ordner `daten/rohbilder/` und in die Datei `quellen.csv`. Klappt alles?

### 3. Alle Bilder laden

```bash
python schritt1_bilder_sammeln/bilder_laden.py
```

Das dauert eine Weile, weil wir die Server nicht überlasten wollen (ca. 1 Anfrage pro Sekunde). Ihr könnt das Skript jederzeit mit `Strg + C` abbrechen und später neu starten. Bereits geladene Bilder werden übersprungen.

Weitere Möglichkeiten:

| Befehl | Wirkung |
|---|---|
| `--klasse asiatische_hornisse` | nur eine Klasse laden |
| `--max 200` | höchstens 200 Bilder pro Art |
| `--quelle gbif` | Bilder von GBIF statt iNaturalist (ergibt zusätzliche Bilder) |
| `--alle-fotos` | alle Fotos einer Beobachtung statt nur des ersten |
| `--ohne-stoerbilder` | keine Verwechslungsarten laden |

### 4. Bilder aussortieren (wichtig!)

Nicht jedes Foto ist brauchbar. Teilt die Ordner unter euch auf und **löscht** Bilder, die

- nur ein Nest, eine Larve oder ein totes, zerdrücktes Tier zeigen (außer ihr wollt das erkennen),
- kein Insekt zeigen (z. B. Fotos von Fallen, Karten, Etiketten),
- extrem unscharf oder winzig sind,
- falsch bestimmt sind (kommt selten vor, aber kommt vor).

Gelöschte Bilder werden beim nächsten Aufruf **nicht** erneut geladen.

### 5. Kontrollfragen

- Wie viele Bilder habt ihr pro Klasse? Ist der Datensatz ausgewogen?
- Auf wie vielen Bildern sind **mehrere** Insekten zu sehen?
- Die meisten iNaturalist-Fotos sind Nahaufnahmen. Eure Kamera am Bienenstock wird die Tiere aber kleiner und aus anderem Winkel sehen. Was bedeutet das für die Erkennung? (→ Tipp: Ergänzt später eigene Fotos von eurem Kamerastandort!)

---

**Weiter geht es mit [Schritt 2: Labeln](../schritt2_labeln/README.md).**
