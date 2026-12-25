#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PKG_NAME="dsi-dlp160cp"
DRV_NAME="panel-ti-dlpc3421"
VERSION="${1:-0.1.0}"
OUT_DIR="$REPO_ROOT/dist"
STAGE="$(mktemp -d)"
trap 'rm -rf "$STAGE"' EXIT

echo "Building ${PKG_NAME}_${VERSION}_all.deb..."

# Layout
mkdir -p "$STAGE/DEBIAN"
mkdir -p "$STAGE/usr/share/${PKG_NAME}"
mkdir -p "$STAGE/usr/src/${DRV_NAME}-${VERSION}"
mkdir -p "$STAGE/usr/lib/python3/dist-packages/dlp160_dsi"
mkdir -p "$STAGE/usr/local/bin"
mkdir -p "$STAGE/etc/systemd/system"
mkdir -p "$OUT_DIR"

# 1. Precompiled Device Tree overlay (.dtbo)
# Stored under /usr/share (ext4) and copied to /boot/firmware/overlays (FAT32)
# in postinst to avoid dpkg hardlink/chown errors on vfat.
dtc -@ -I dts -O dtb \
  -o "$STAGE/usr/share/${PKG_NAME}/dlp160cp-dsi.dtbo" \
  "$REPO_ROOT/dtoverlay/dlp160cp-dsi.dts"

# 2. DKMS kernel module sources (auto-built for the installed RPi kernel)
cp "$REPO_ROOT/driver/panel-ti-dlpc3421.c" "$STAGE/usr/src/${DRV_NAME}-${VERSION}/"
cp "$REPO_ROOT/driver/Makefile" "$STAGE/usr/src/${DRV_NAME}-${VERSION}/"
sed "s/^PACKAGE_VERSION=.*/PACKAGE_VERSION=\"${VERSION}\"/" \
  "$REPO_ROOT/driver/dkms.conf" > "$STAGE/usr/src/${DRV_NAME}-${VERSION}/dkms.conf"

# 3. Python SDK & CLI
cp "$REPO_ROOT/dlp160_dsi/__init__.py" "$STAGE/usr/lib/python3/dist-packages/dlp160_dsi/"
cp "$REPO_ROOT/dlp160_dsi/cli.py" "$STAGE/usr/lib/python3/dist-packages/dlp160_dsi/"
cp "$REPO_ROOT/dlp160_dsi/dlpc3421.py" "$STAGE/usr/lib/python3/dist-packages/dlp160_dsi/"

cat > "$STAGE/usr/local/bin/dlp160-dsi" <<'EOF'
#!/usr/bin/env python3
import sys
from dlp160_dsi.cli import main

if __name__ == "__main__":
    sys.exit(main())
EOF
chmod 0755 "$STAGE/usr/local/bin/dlp160-dsi"

# 4. systemd unit
install -m 0644 "$REPO_ROOT/systemd/dlp160-dsi.service" \
  "$STAGE/etc/systemd/system/dlp160-dsi.service"

# 5. Debian control metadata
cat > "$STAGE/DEBIAN/control" <<EOF
Package: ${PKG_NAME}
Version: ${VERSION}
Section: misc
Priority: optional
Architecture: all
Depends: dkms, python3, python3-smbus2, raspberrypi-kernel-headers | linux-headers-rpi-2712 | linux-headers-arm64
Recommends: i2c-tools
Maintainer: Intellar <hardware@intellar.ca>
Homepage: https://github.com/intellar/dsi-dlp160cp
Description: Intellar DSI-DLP160CP driver, overlay and CLI for Raspberry Pi 5
 Installs the precompiled Device Tree overlay (dlp160cp-dsi.dtbo), the
 panel-ti-dlpc3421 DRM kernel driver via DKMS (automatically rebuilt on kernel
 updates), the dlp160-dsi Python SDK/CLI, and the systemd boot service.
EOF

# 6. postinst
cat > "$STAGE/DEBIAN/postinst" <<EOF
#!/bin/sh
set -e

if [ "\$1" = "configure" ]; then
  if command -v dkms >/dev/null 2>&1; then
    dkms add -m ${DRV_NAME} -v ${VERSION} >/dev/null 2>&1 || true
    dkms build -m ${DRV_NAME} -v ${VERSION} || echo "WARN: dkms build failed (are kernel headers installed?)"
    dkms install -m ${DRV_NAME} -v ${VERSION} --force || echo "WARN: dkms install failed"
  fi

  OVL_DIR="/boot/firmware/overlays"
  [ -d "\$OVL_DIR" ] || OVL_DIR="/boot/overlays"
  if [ -d "\$OVL_DIR" ] && [ -f "/usr/share/${PKG_NAME}/dlp160cp-dsi.dtbo" ]; then
    cp -f "/usr/share/${PKG_NAME}/dlp160cp-dsi.dtbo" "\$OVL_DIR/dlp160cp-dsi.dtbo"
  fi

  BOOT_CFG="/boot/firmware/config.txt"
  [ -f "\$BOOT_CFG" ] || BOOT_CFG="/boot/config.txt"
  if [ -f "\$BOOT_CFG" ] && ! grep -q "dtoverlay=dlp160cp-dsi" "\$BOOT_CFG"; then
    printf "\n# Intellar DSI-DLP160CP (4-lane MIPI DSI on CAM/DISP 1)\ndtoverlay=dlp160cp-dsi\n" >> "\$BOOT_CFG"
  fi

  if [ -d /run/systemd/system ]; then
    systemctl daemon-reload || true
    systemctl enable dlp160-dsi.service || true
  fi

  echo "Intellar DSI-DLP160CP installed. Reboot Raspberry Pi 5 to activate."
fi
exit 0
EOF
chmod 0755 "$STAGE/DEBIAN/postinst"

# 7. prerm
cat > "$STAGE/DEBIAN/prerm" <<EOF
#!/bin/sh
set -e

if [ "\$1" = "remove" ] || [ "\$1" = "deconfigure" ]; then
  if [ -d /run/systemd/system ]; then
    systemctl disable --now dlp160-dsi.service >/dev/null 2>&1 || true
  fi
  if command -v dkms >/dev/null 2>&1; then
    dkms remove -m ${DRV_NAME} -v ${VERSION} --all >/dev/null 2>&1 || true
  fi
  rm -f /boot/firmware/overlays/dlp160cp-dsi.dtbo /boot/overlays/dlp160cp-dsi.dtbo || true
fi
exit 0
EOF
chmod 0755 "$STAGE/DEBIAN/prerm"

# Build package
DEB_PATH="$OUT_DIR/${PKG_NAME}_${VERSION}_all.deb"
dpkg-deb --root-owner-group --build "$STAGE" "$DEB_PATH"
echo "Created: $DEB_PATH"
