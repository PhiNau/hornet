# Schritt 4: Modell für den Hailo-8 kompilieren

**Ziel:** Aus `hornissen_best.pt` wird `hornissen.hef`, eine Datei, die der Hailo-8-Chip direkt ausführen kann.

**Dauer:** Einrichtung einmalig ca. 1 Stunde, Kompilieren 20–90 Minuten.

> 👩‍🏫 **Hinweis für die Lehrkraft:** Dieser Schritt ist technisch der anspruchsvollste. Er braucht einen x86-Rechner mit Linux (Ubuntu 22.04) oder Windows mit WSL2, mindestens 16 GB RAM und ein kostenloses Konto im Hailo Developer Zone. Es reicht, wenn **ein** Rechner (z. B. der Lehrer-PC) dafür eingerichtet wird.

---

## Hintergrund: Was macht der Compiler?

```
 hornissen_best.pt ──(1)──> hornissen.onnx ──(2)──> Quantisierung ──(3)──> hornissen.hef
   PyTorch, 32 Bit         neutrales Format       8-Bit-Ganzzahlen        Hailo-Programm
```

1. **Export:** PyTorch-Modell → ONNX (neutrales Austauschformat).
2. **Quantisierung:** Statt mit 32-Bit-Kommazahlen rechnet der Hailo-8 mit 8-Bit-Ganzzahlen (Werte von 0 bis 255). Das macht ihn schnell und sparsam, kostet aber etwas Genauigkeit. Damit der Verlust klein bleibt, schaut sich der Compiler ~1000 **Kalibrierbilder** an und wählt die Zahlenbereiche passend.
3. **Kompilierung:** Die Schichten des Netzes werden auf die vielen kleinen Recheneinheiten des Chips verteilt, ähnlich wie ein Puzzle.

Diskussionsfrage: Warum ist die Quantisierung für batteriebetriebene Geräte im Feld so wichtig?

---

## Anleitung

### 4.1 ONNX-Export und Kalibrierbilder (auf dem normalen PC)

```bash
python schritt4_hailo_kompilieren/onnx_export.py
```

(Habt ihr in Colab trainiert und `hornissen.onnx` schon heruntergeladen: `--nur-kalibrierung` anhängen.)

Ergebnis: `modelle/hornissen.onnx` und `modelle/kalibrierung/` mit 1024 Bildern.

### 4.2 Linux-Umgebung bereitstellen (einmalig)

**Unter Windows:** WSL2 mit Ubuntu 22.04 installieren. In der PowerShell (als Administrator):

```powershell
wsl --install -d Ubuntu-22.04
```

Neustart, dann „Ubuntu 22.04“ aus dem Startmenü öffnen und Benutzer anlegen. Euer Windows-Laufwerk `F:` findet ihr in Ubuntu unter `/mnt/f/`.

**Unter Linux:** Ubuntu 22.04 (x86-64) direkt verwenden.

### 4.3 Hailo-Software herunterladen (einmalig)

1. Auf [hailo.ai/developer-zone](https://hailo.ai/developer-zone/) kostenlos registrieren.
2. Auf dem Raspberry Pi die HailoRT-Version nachsehen: `hailortcli --version` (z. B. 4.20.0).
3. Im Bereich *Software Downloads* die **AI Software Suite**-Version suchen, deren Release Notes diese HailoRT-Version nennen, und daraus herunterladen:
   - **Dataflow Compiler** – Python-Paket `hailo_dataflow_compiler-…-linux_x86_64.whl`
   - **Model Zoo** – Python-Paket `hailo_model_zoo-….whl`
4. Beide Dateien in den Ordner `schritt4_hailo_kompilieren/hailo_downloads/` legen.

> ⚠️ **Für den Hailo-8 nur den Dataflow Compiler 3.x verwenden!** Die neueren Versionen 5.x unterstützen ausschließlich Hailo-10 und Hailo-15 (Fehler: `--hw-arch: invalid choice: 'hailo8'`). Zu HailoRT 4.20 passen **DFC 3.30.0** und **Model Zoo 2.14.0** (AI Software Suite 2025-01). In der Developer Zone ggf. nach „Hailo-8“ bzw. „Archive“ filtern.

> Passt die Version nicht zusammen, meldet der Pi später beim Laden der `.hef` einen Versionsfehler. Dann entweder passend neu kompilieren oder HailoRT auf dem Pi aktualisieren.

> 🐳 **Alternative mit Docker:** Hailo bietet in der Developer Zone auch die komplette **AI Software Suite als Docker-Image** an (inkl. Compiler und Model Zoo in passenden Versionen, Startskript `hailo_ai_sw_suite_docker_run.sh`). Wer Docker in WSL/Linux nutzt, kann damit 4.4 überspringen und `kompilieren.sh` im Container ausführen. Auch hier die Version passend zu **HailoRT 4.20** auf dem Pi wählen.

### 4.4 Compiler installieren (einmalig, in Ubuntu/WSL)

```bash
cd /mnt/f/Claude/Projekte/hornissen-hailo        # euer Projektordner
bash schritt4_hailo_kompilieren/dfc_einrichten.sh
```

### 4.5 Kompilieren

```bash
source ~/hailo_dfc_venv/bin/activate
bash schritt4_hailo_kompilieren/kompilieren.sh             # bzw. ... kompilieren.sh yolov8n
```

Das dauert. Ohne NVIDIA-Grafikkarte in Linux meldet der Compiler, dass er eine einfachere Optimierungsstufe verwendet. Das ist in Ordnung.

Ergebnis: **`modelle/hornissen.hef`** 🎉

### Häufige Probleme

| Meldung | Lösung |
|---|---|
| `hailomz: command not found` | Umgebung aktivieren: `source ~/hailo_dfc_venv/bin/activate` |
| Fehler beim Parsen / „end node not found“ | Modell wurde nicht mit YOLOv8 trainiert oder nicht mit `opset=11` exportiert. Schritt 4.1 wiederholen. |
| `FileNotFoundError: … postprocess_config/yolov8s_nms_config.json` | Dem Model-Zoo-Paket fehlt eine Konfigurationsdatei. `kompilieren.sh` lädt sie inzwischen automatisch nach; sonst von github.com/hailo-ai/hailo_model_zoo (Tag passend zur Model-Zoo-Version, Ordner `hailo_model_zoo/cfg/postprocess_config/`) in denselben Ordner im venv kopieren. |
| Prozess wird abgebrochen („Killed“) | Zu wenig RAM. In WSL mehr Speicher zuweisen (Datei `%UserProfile%\.wslconfig`, `memory=16GB`) |

---

**Weiter geht es mit [Schritt 5: Erkennung auf dem Raspberry Pi](../schritt5_raspberry_pi/README.md).**
