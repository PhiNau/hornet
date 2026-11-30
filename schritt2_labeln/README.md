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

### 1. Label Studio installieren (einmalig)

[Label Studio](https://labelstud.io) ist ein kostenloses Programm, das im Browser läuft. Es bringt viele eigene Pakete mit, deshalb bekommt es eine **eigene** virtuelle Umgebung:

```bash
# Windows (Python 3.12 verwenden, siehe Hinweis unten):
py -3.12 -m venv .venv-label
.venv-label\Scripts\activate
# Linux:
python3 -m venv .venv-label
source .venv-label/bin/activate
pip install label-studio "sentry-sdk<3" pyyaml
```

> ⚠️ Label Studio braucht **Python 3.11 oder 3.12**. Mit neueren Versionen bricht `pip install label-studio` mit einem Fehler beim Bauen von *numpy* ab (`metadata-generation-failed`). Welche Versionen installiert sind, zeigt `py --list`. Fehlt 3.12, könnt ihr es zusätzlich von python.org installieren.
>
> `"sentry-sdk<3"` ist nötig, weil Label Studio sonst beim Start mit `TypeError: Unknown option 'send_default_pii'` abbricht (Stand November 2026).
>
> Meldet Windows später *„Der Befehl label-studio … konnte nicht gefunden werden“*, ist `.venv-label` im aktuellen Fenster nicht aktiv (vor dem Prompt muss `(.venv-label)` stehen). Notlösung: `python -m label_studio.server start`.

### 2. Labeling-Oberfläche erzeugen und Label Studio starten

```bash
python schritt2_labeln/label_studio_vorbereiten.py
```

Das Skript erzeugt `schritt2_labeln/label_config.xml` und zeigt euch genau die Befehle an, mit denen ihr Label Studio startet (inkl. Zugriff auf den Bilderordner). Danach öffnet sich der Browser unter `http://localhost:8080`. Beim ersten Start legt ihr ein Konto an (bleibt nur auf eurem Rechner).

> 💡 **Gemeinsam labeln:** Startet Label Studio auf *einem* Rechner mit `label-studio start --host 0.0.0.0`. Die anderen öffnen im Browser `http://<IP-dieses-Rechners>:8080`, legen sich ein eigenes Konto an und labeln im selben Projekt. Dann gibt es keine Doppelarbeit.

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

### 7. Kontrollfragen

- Warum darf das Modell die Testbilder während des Trainings nie sehen?
- Warum mischen wir Bilder **ohne** Hornisse (Störbilder, Hummeln, Hornissenschwebfliegen) in den Datensatz?
- Was passiert vermutlich, wenn eine Klasse 1000 und eine andere nur 50 Rahmen hat?

---

**Weiter geht es mit [Schritt 3: Training](../schritt3_training/README.md).**
