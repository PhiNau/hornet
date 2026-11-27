#!/usr/bin/env bash
# =====================================================================
#  Schritt 5: Raspberry Pi 5 + Hailo-8 einrichten
# =====================================================================
#  Auf dem Raspberry Pi ausführen (Raspberry Pi OS Bookworm oder neuer, 64 Bit):
#
#      cd ~/hornissen-hailo
#      bash schritt5_raspberry_pi/install_pi.sh
#
#  Optional als Dienst, der beim Einschalten automatisch startet:
#      bash schritt5_raspberry_pi/install_pi.sh --dienst          # Pi-Kamera
#      bash schritt5_raspberry_pi/install_pi.sh --dienst --usb    # USB-Webcam
# =====================================================================
set -euo pipefail

PROJEKT="$(cd "$(dirname "$0")/.." && pwd)"
DIENST=false
OPTIONEN=""
for arg in "$@"; do
  case "$arg" in
    --dienst) DIENST=true ;;
    --usb)    OPTIONEN="--usb" ;;
  esac
done

echo "== 1/5 System prüfen =="
if ! grep -q "Raspberry Pi 5" /proc/device-tree/model 2>/dev/null; then
  echo "WARNUNG: Das ist anscheinend kein Raspberry Pi 5 ($(tr -d '\0' < /proc/device-tree/model 2>/dev/null || echo unbekannt))."
fi
if [[ "$(uname -m)" != "aarch64" ]]; then
  echo "FEHLER: Bitte ein 64-Bit-Raspberry-Pi-OS verwenden."; exit 1
fi

echo "== 2/5 System aktualisieren (dauert einige Minuten) =="
sudo apt-get update
sudo apt-get -y full-upgrade

echo "== 3/5 Hailo-Software und Kamera-Bibliotheken installieren =="
# hailo-all enthält: Treiber, Firmware, HailoRT, Python-Anbindung, Beispielmodelle
sudo apt-get install -y hailo-all python3-picamera2 python3-opencv python3-yaml python3-numpy

echo "== 4/5 PCIe Gen 3 aktivieren (doppelte Geschwindigkeit für den Hailo) =="
CONFIG=/boot/firmware/config.txt
if ! grep -q "^dtparam=pciex1_gen=3" "$CONFIG"; then
  echo "dtparam=pciex1_gen=3" | sudo tee -a "$CONFIG" >/dev/null
  echo "   eingetragen in $CONFIG"
else
  echo "   war schon aktiv"
fi

if $DIENST; then
  echo "== 5/5 Autostart-Dienst einrichten =="
  sed -e "s|__PROJEKT__|$PROJEKT|g" -e "s|__BENUTZER__|$USER|g" -e "s|__OPTIONEN__|$OPTIONEN|g" \
      "$PROJEKT/schritt5_raspberry_pi/hornissen.service" | sudo tee /etc/systemd/system/hornissen.service >/dev/null
  sudo systemctl daemon-reload
  sudo systemctl enable hornissen.service
  echo "   Dienst 'hornissen' startet nach dem Neustart automatisch."
  echo "   Status ansehen:   sudo systemctl status hornissen"
  echo "   Ausgaben ansehen: journalctl -u hornissen -f"
else
  echo "== 5/5 Autostart übersprungen (mit --dienst aktivierbar) =="
fi

echo
echo "================================================================"
echo " Fertig! Jetzt NEU STARTEN:   sudo reboot"
echo
echo " Danach prüfen:"
echo "   hailortcli fw-control identify     # zeigt den Hailo-8 an"
echo "   rpicam-hello -t 5000                # Kamera-Test (5 Sekunden)"
echo "   python3 schritt5_raspberry_pi/erkennen.py --demo --web"
echo "================================================================"
