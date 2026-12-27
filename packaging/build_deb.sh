#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-only
# Turn the PyInstaller folder in dist/sweetspot into a .deb package.
set -euo pipefail

version="$1"
root="$(mktemp -d)"
trap 'rm -rf "$root"' EXIT
chmod 755 "$root"

install -d "$root/DEBIAN" "$root/opt" "$root/usr/bin" "$root/usr/share/applications" \
    "$root/usr/share/icons/hicolor/256x256/apps" "$root/usr/share/doc/sweetspot"
cp -r dist/sweetspot "$root/opt/sweetspot"
ln -s /opt/sweetspot/sweetspot "$root/usr/bin/sweetspot"
install -m 644 packaging/sweetspot.desktop "$root/usr/share/applications/"
install -m 644 packaging/sweetspot.png "$root/usr/share/icons/hicolor/256x256/apps/"
install -m 644 LICENSE "$root/usr/share/doc/sweetspot/copyright"

cat > "$root/DEBIAN/control" <<CONTROL
Package: sweetspot
Version: $version
Architecture: amd64
Maintainer: adamjeiel <adamjeiel@users.noreply.github.com>
Section: utils
Priority: optional
Depends: libc6 (>= 2.35), libgl1, libegl1, libfontconfig1, libdbus-1-3, libxkbcommon0, libxkbcommon-x11-0, libxcb-cursor0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-render-util0, libxcb-shape0
Description: Local-first cycling activity analysis
 Organizes and analyzes road, gravel and XC rides on your own computer.
CONTROL

dpkg-deb --root-owner-group --build "$root" "dist/sweetspot_${version}_amd64.deb"
