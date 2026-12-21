# Schritt 2: Bilder labeln

**Ziel:** Auf jedem Bild ist um jedes Insekt ein Rahmen gezeichnet und die Art eingetragen. Daraus entsteht ein fertiger Trainingsdatensatz.

**Dauer:** der aufwendigste Schritt. Rechnet mit 5–10 Sekunden pro Bild. 2000 Bilder ≈ 4 Stunden, gut aufteilbar auf die ganze Gruppe.

---

## Hintergrund: Was ist „Labeln“?

Wir wollen ein **Objekterkennungs-Modell** (engl. *object detection*) trainieren. Es soll nicht nur sagen „auf dem Bild ist eine Hornisse“, sondern auch **wo**. Dafür braucht das Modell beim Lernen Beispiele mit der richtigen Lösung: einen Rahmen (*bounding box*) um jedes Tier und die passende Klasse.

Im **YOLO-Format** wird jeder Rahmen als eine Textzeile gespeichert:

```
0 0.512 0.430 0.210 0.180
│   │     │     │     └─ Höhe des Rahmens   (Anteil der Bildhöhe)
│   │     │     └─────── Breite des Rahmens (Anteil der Bildbreite)
│   │     └───────────── y-Mitte            (0 = oben, 1 = unten)
│   └─────────────────── x-Mitte            (0 = links, 1 = rechts)
└─────────────────────── Klassennummer (0 = asiatische_hornisse, siehe klassen.yaml)
```

## Regeln für gutes Labeln (gemeinsam festlegen!)

1. **Jedes** Insekt der Klassen bekommt einen Rahmen, auch wenn es halb verdeckt oder unscharf ist.
2. Der Rahmen liegt **eng** am Tier an. Beine und Fühler gehören dazu, aber nicht übertrieben viel Hintergrund.
3. Ist die Art nicht sicher erkennbar oder das Bild unbrauchbar: Bild **löschen** (siehe unten), nicht raten.
4. Lieber weniger Bilder sauber als viele schlampig gelabelt. Fehler im Datensatz lernt das Modell mit!
5. Fotos ganz ohne Insekt (z. B. nur Blüte) ohne Rahmen abschicken (**Submit**). Sie zeigen dem Modell, wo *keine* Hornisse ist.

> 💡 Tipp: Ihr findet die Asiatische Hornisse an den **gelben Beinenden** („gelbe Socken“), dem fast **schwarzen Hinterleib** mit einem einzigen orangen Ring und der geringeren Größe. Die Europäische Hornisse hat einen überwiegend **gelben Hinterleib** und rotbraune Beine.

---

## Anleitung

### 1. + 2. Label Studio starten

[Label Studio](https://labelstud.io) ist ein kostenloses Programm, das im Browser läuft. Es braucht eigene Pakete in ganz bestimmten Versionen. Darum kümmert sich das Startskript:

- **Windows:** Doppelklick auf `schritt2_labeln\label_studio_starten.bat`
- **Linux / WSL:** `bash schritt2_labeln/label_studio_starten.sh`

Voraussetzung: `einrichten.bat` bzw. `einrichten.sh` wurde einmal ausgeführt (siehe Schritt 1).

Das Skript
1. erzeugt aus `config/klassen.yaml` die Labeling-Oberfläche `schritt2_labeln/label_config.xml`,
2. erlaubt Label Studio den Zugriff auf den Bilderordner `daten/`,
3. startet Label Studio in einer festen Umgebung (Python 3.12, label-studio 1.23.2). Beim ersten Mal werden die Pakete geladen, das dauert etwas.

Danach im Browser `http://localhost:8080` öffnen. Beim ersten Start auf **Sign up** klicken und ein Konto anlegen (beliebige E-Mail-Adresse, bleibt nur auf eurem Rechner).

> 💡 **Gemeinsam labeln:** Auf *einem* Rechner `label_studio_starten.bat --host 0.0.0.0` (in der Eingabeaufforderung) starten. Die anderen öffnen im Browser `http://<IP-dieses-Rechners>:8080`, legen sich per *Sign up* ein eigenes Konto an und labeln im selben Projekt.

<details>
<summary>Alternative: Label Studio mit Docker</summary>

Wenn Docker Desktop installiert ist: `cd schritt2_labeln` und `docker compose up`. Die Pfade beim Einbinden der Bilder lauten dann `/label-studio/files/rohbilder/<klasse>`. Siehe `docker-compose.yml`.
</details>

<details>
<summary>Bekannte Probleme bei manueller Installation (ohne Startskript)</summary>

- Label Studio braucht **Python 3.11 oder 3.12**. Mit neueren Versionen bricht `pip install label-studio` beim Bauen von *numpy* ab (`metadata-generation-failed`).
- Mit **sentry-sdk 3** bricht der Start mit `TypeError: Unknown option 'send_default_pii'` ab. Lösung: `pip install "sentry-sdk<3"`.
</details>

### 3. Projekt anlegen

1. **Create Project** → Name z. B. „Hornissen“.
2. Reiter **Labeling Setup** → **Custom template** → den Inhalt von `label_config.xml` einfügen → **Save**.
3. **Settings → Cloud Storage → Add Source Storage**
   - Storage Type: **Local files**
   - Absolute local path: der Pfad, den das Skript angezeigt hat, z. B. `...\daten\rohbilder\asiatische_hornisse`
   - Haken bei **Treat every bucket object as a source file**
   - **Add Storage** → **Sync Storage**
   - Für jede Klasse wiederholen. Den Ordner `_stoerbilder` braucht ihr **nicht** (die nimmt das Skript automatisch dazu).

*Alternative bei Problemen:* Bilder einfach per **Import** im Browser hochladen (höchstens ca. 100 Bilder auf einmal).

### 4. Labeln

- Bild öffnen → Taste `1`, `2`, `3` … für die Klasse drücken → Rahmen aufziehen.
- **Submit** (oder `Strg + Enter`) → nächstes Bild.
- Unbrauchbare oder unklare Bilder **löschen**, und zwar beides:
  1. in Label Studio anhaken → Aktionsmenü **Delete tasks**,
  2. die Datei in `daten/rohbilder/<klasse>/` (sonst kommt sie beim nächsten *Sync Storage* zurück).
- **Nicht „Skip“ benutzen:** Übersprungene Bilder können ohne Rahmen im Export landen und gelten dann als „kein Insekt“.
- Tipp: Schrott schon vorher im Explorer (große Symbole) löschen, dann *Sync Storage*.

### 5. Exportieren

**Export** → Format **YOLO** (oder „YOLO with Images“) → ZIP-Datei herunterladen. Legt sie in den Ordner `daten/exporte/` und gebt ihr einen sprechenden Namen, z. B. `team_anna.zip`. Ihr könnt jederzeit neu exportieren; immer den neuesten Export verwenden.

### 6. Datensatz erstellen

Mit der normalen Projekt-Umgebung (`.venv`):

```bash
python schritt2_labeln/datensatz_erstellen.py daten/exporte/team_anna.zip daten/exporte/team_ben.zip
```

Das Skript fügt alle Exporte zusammen, teilt die Bilder auf in

| Teil | Anteil | Wofür? |
|---|---|---|
| `train` | 80 % | Daraus lernt das Modell. |
| `val` | 10 % | Damit wird *während* des Trainings geprüft, wie gut es ist. |
| `test` | 10 % | Bleibt bis zum Schluss unberührt, für eure ehrliche Endbewertung. |

und zeigt eine Statistik. Ergebnis: Ordner `daten/datensatz/` mit `data.yaml` und `QUELLEN.md` (Bildnachweise für eure Dokumentation).

### 7. Optional: Künstliche Fernaufnahmen erzeugen

Die iNaturalist-Fotos sind fast alle Nahaufnahmen. Am Bienenstock ist eine Hornisse im Kamerabild aber nur 20 bis 100 Pixel groß, und solche „kleinen“ Hornissen hat das Modell nie gesehen. Das Skript `fernaufnahmen_erzeugen.py` schneidet eure gelabelten Insekten aus, verkleinert sie und setzt sie auf Fotos von eurem Kamerastandort. Die Rahmen werden automatisch umgerechnet, ihr müsst nichts neu labeln.

1. Mit der echten Kamera **20–50 Fotos vom Standort ohne Insekten** machen (verschiedene Tageszeiten und Lichtverhältnisse) und in `daten/hintergruende/` legen.
2. Nach Schritt 6 ausführen:
   ```bash
   python schritt2_labeln/fernaufnahmen_erzeugen.py
   ```
   Optionen: `--pro-bild 2` (zwei Fernaufnahmen pro Bild), `--min-groesse 15 --max-groesse 80` (Insektenlänge in Pixeln bei 1280 px Bildbreite, am besten an eurer echten Kamera ausmessen).
3. **Kontrollbilder ansehen** in `ergebnisse/fernaufnahmen_beispiele/`: Sitzen die roten Rahmen richtig? Wirken die Insekten glaubwürdig?
4. Danach weitertrainieren (Schritt 3, Option `--weiter`).

Die künstlichen Bilder heißen `fern_…` und kommen nur in `train` und `val`. Die Testbilder bleiben unverändert, damit ihr ehrlich vergleichen könnt. Achtung: `datensatz_erstellen.py` löscht beim nächsten Aufruf den Datensatz, danach dieses Skript erneut ausführen.

> 💡 Gutes Experiment für die Dokumentation: Modell vorher und nachher an **echten Fotos vom Standort** vergleichen, z. B. mit `testen.py --quelle ordner/`.

### 8. Kontrollfragen

- Warum darf das Modell die Testbilder während des Trainings nie sehen?
- Warum mischen wir Bilder **ohne** Hornisse (Störbilder, Hummeln, Hornissenschwebfliegen) in den Datensatz?
- Was passiert vermutlich, wenn eine Klasse 1000 und eine andere nur 50 Rahmen hat?

---

**Weiter geht es mit [Schritt 3: Training](../schritt3_training/README.md).**
