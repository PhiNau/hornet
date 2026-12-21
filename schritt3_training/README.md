# Schritt 3: Das Modell trainieren

**Ziel:** Ein YOLOv8-Modell, das die Insekten auf euren Bildern erkennt (Datei `modelle/hornissen_best.pt`).

**Dauer:** 30–90 Minuten Rechenzeit mit Grafikkarte (läuft nebenbei).

---

## Hintergrund

### Warum nicht auf dem Raspberry Pi / Hailo-8 trainieren?

Der **Hailo-8** ist ein *Inferenz*-Beschleuniger: Er kann ein fertiges neuronales Netz extrem schnell **ausführen** (26 Billionen Rechenoperationen pro Sekunde bei nur ca. 2,5 Watt), aber er kann es **nicht trainieren**. Beim Training müssen Millionen von Gewichten immer wieder rückwärts angepasst werden (*Backpropagation*), dafür braucht man eine große Grafikkarte mit viel Speicher. Arbeitsteilung wie in der Industrie:

| | Training | Ausführung (Inferenz) |
|---|---|---|
| Wo? | PC mit NVIDIA-Grafikkarte oder Google Colab | Raspberry Pi 5 + Hailo-8 |
| Wie oft? | einmal (bzw. bei neuen Daten) | dauerhaft, 24/7 am Bienenstock |
| Rechenart | 32-Bit-Kommazahlen | 8-Bit-Ganzzahlen (schneller, sparsamer) |

### Was ist YOLO?

**YOLO** („You Only Look Once“) ist eine Familie von Objekterkennungs-Netzen, die das ganze Bild in *einem* Durchgang analysieren. Deshalb sind sie schnell genug für Live-Video. Wir verwenden **YOLOv8s** (s = small), weil Hailo es offiziell unterstützt und es auf dem Hailo-8 locker 60+ Bilder pro Sekunde schafft.

### Was passiert beim Training?

Das Modell sieht ein Trainingsbild, rät die Rahmen, vergleicht mit euren Labels und berechnet den Fehler (*Loss*). Dann werden alle Gewichte ein kleines Stück so verändert, dass der Fehler kleiner wird. Einmal durch alle Trainingsbilder = **eine Epoche**. Nach jeder Epoche wird mit den Validierungsbildern geprüft, wie gut das Modell gerade ist. Das beste Zwischenergebnis wird als `best.pt` gespeichert.

---

## Weg A: Google Colab (empfohlen, wenn kein PC mit NVIDIA-Grafikkarte da ist)

1. Ordner `daten/datensatz` als ZIP-Datei packen → `datensatz.zip`.
2. [colab.research.google.com](https://colab.research.google.com) öffnen → *Datei → Notebook hochladen* → `schritt3_training/training_colab.ipynb`.
3. *Laufzeit → Laufzeittyp ändern → T4 GPU*.
4. Zellen der Reihe nach ausführen.
5. Am Ende werden `hornissen_best.pt` und `hornissen.onnx` heruntergeladen. Beide in den Ordner `modelle/` legen.

> ⚠️ Die kostenlose Colab-Version hat Zeitlimits. Bei sehr großen Datensätzen ggf. `EPOCHEN = 50` wählen.

## Weg B: Eigener PC mit NVIDIA-Grafikkarte

`einrichten.bat` installiert unter Windows nur die CPU-Version von PyTorch. Für die Grafikkarte einmalig in der aktivierten Umgebung die CUDA-Version nachinstallieren:

```bash
uv pip install --reinstall torch torchvision --index-url https://download.pytorch.org/whl/cu128
```

(Den passenden CUDA-Index zeigt [pytorch.org](https://pytorch.org/get-started/locally/). Achtung: Ein erneutes `einrichten.bat` stellt wieder auf die CPU-Version zurück.) Danach:

```bash
python schritt3_training/trainieren.py
```

Bei der Fehlermeldung `CUDA out of memory`: `--batch 8` oder `--batch 4` verwenden.

---

## Weitertrainieren (z. B. nach dem Hinzufügen von Fernaufnahmen)

Statt bei null anzufangen, trainiert ihr euer vorhandenes Modell weiter. Es kennt die Insekten schon und lernt nur dazu, deshalb reichen weniger Epochen:

```bash
python schritt3_training/trainieren.py --weiter --epochen 40
```

Das alte Modell wird vorher als `modelle/hornissen_best_vorher.pt` gesichert, so könnt ihr vergleichen.

**In Colab:** zusätzlich `hornissen_best.pt` hochladen (Ordnersymbol links → Hochladen) und in Zelle 4 `MODELL = "/content/hornissen_best"` sowie `EPOCHEN = 40` setzen.

Danach wie gewohnt ONNX-Export und Kompilieren (Schritt 4) und die neue `.hef` auf den Pi kopieren.

---

## Modell testen

```bash
python schritt3_training/testen.py                         # Kennzahlen auf den Testbildern
python schritt3_training/testen.py --quelle meinfoto.jpg   # eigenes Foto
python schritt3_training/testen.py --quelle 0              # Webcam live
```

Schaut euch auch die Diagramme in `ergebnisse/training/hornissen/` an:

- `results.png`: Verlauf von Loss und mAP über die Epochen
- `confusion_matrix_normalized.png`: Welche Klasse wird mit welcher verwechselt?
- `val_batch0_pred.jpg`: Beispielbilder mit den Vorhersagen

## Kontrollfragen

- Was ist für einen Hornissen-Alarm schlimmer: ein Fehlalarm (niedrige Precision) oder eine übersehene Hornisse (niedriger Recall)? Wie würdet ihr die Schwelle einstellen?
- Wird Asiatische mit Europäischer Hornisse verwechselt? Woran könnte das liegen?
- **Overfitting:** Der Trainings-Loss sinkt immer weiter, der Validierungs-Loss steigt aber wieder. Was bedeutet das?

---

**Weiter geht es mit [Schritt 4: Für den Hailo-8 kompilieren](../schritt4_hailo_kompilieren/README.md).**
