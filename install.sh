#!/usr/bin/env bash
set -euo pipefail

echo "=== Intellar DSI-DLP160CP — Raspberry Pi 5 Installer ==="

if [[ $EUID -ne 0 ]]; then
  echo "Please run as root: sudo ./install.sh"
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BOOT_CFG="/boot/firmware/config.txt"
[[ -f "$BOOT_CFG" ]] || BOOT_CFG="/boot/config.txt"

echo "[1/4] Building & installing Linux DRM MIPI DSI panel driver (panel-ti-dlpc3421)..."
make -C "$SCRIPT_DIR/driver" install

echo "[2/4] Compiling & installing Device Tree overlay (dlp160cp-dsi.dtbo)..."
dtc -@ -I dts -O dtb -o /boot/firmware/overlays/dlp160cp-dsi.dtbo "$SCRIPT_DIR/dtoverlay/dlp160cp-dsi.dts"

if ! grep -q "dtoverlay=dlp160cp-dsi" "$BOOT_CFG"; then
  echo -e "\n# Intellar DSI-DLP160CP (4-lane MIPI DSI on CAM/DISP 1)" >> "$BOOT_CFG"
  echo "dtoverlay=dlp160cp-dsi" >> "$BOOT_CFG"
fi

echo "[3/4] Installing Python SDK & CLI (dlp160-dsi)..."
pip3 install --break-system-packages "$SCRIPT_DIR"

echo "[4/4] Installing systemd init service..."
install -m 644 "$SCRIPT_DIR/systemd/dlp160-dsi.service" /etc/systemd/system/dlp160-dsi.service
systemctl daemon-reload
systemctl enable dlp160-dsi.service

echo ""
echo "Done! Reboot Raspberry Pi 5, turn EVM SW1 ON, then run: dlp160-dsi status"
