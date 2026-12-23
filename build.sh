#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Builds the patched labwc package and its complete source package.
# Installs nothing and restarts nothing.
set -eu
version='0.20.2-1~bpo13+1'
suffix='+nyanaudio1'
pool='http://archive.raspberrypi.com/debian/pool/main/l/labwc'

if [ "$#" -lt 1 ] || [ "$#" -gt 2 ]; then
	echo "Usage: $0 NEW_OUTPUT_DIRECTORY [DIRECTORY_WITH_THE_OFFICIAL_SOURCE]" >&2
	exit 2
fi
repo=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
output=$(realpath -m -- "$1")
official=${2:+$(realpath -- "$2")}
if [ -e "$output" ]; then
	echo "$output already exists." >&2
	exit 2
fi
mkdir -p "$output/official"
cd "$output/official"
cat > SHA256SUMS <<SUMS
b44e3e24f0500132fc9891d9834f70ca8e8705d1f816b410d4518e5835232ee3  labwc_$version.dsc
5804cea5bc1a23b8649f2c9e83f0aae5d5576abe32a6bc4404f031ce7aed07e3  labwc_0.20.2.orig.tar.xz
0104db61e6d5cd4a7bf84d2e4f23bbebfda338e6585a1aab0a70c6953cfd3b26  labwc_$version.debian.tar.xz
SUMS
for file in "labwc_$version.dsc" labwc_0.20.2.orig.tar.xz "labwc_$version.debian.tar.xz"; do
	if [ -n "$official" ]; then
		cp -- "$official/$file" .
	else
		curl -fsSLO "$pool/$file"
	fi
done
sha256sum --check SHA256SUMS

cd "$output"
cp official/labwc_0.20.2.orig.tar.xz .
dpkg-source -x "official/labwc_$version.dsc" labwc
dpkg-checkbuilddeps labwc/debian/control

# The change goes in as one Debian patch, so that the source package holds it.
cp -r labwc a
cp -r labwc b
patch --batch --fuzz=0 -d b -p1 < "$repo/src/labwc-0.20.2.patch"
cp "$repo/src/window-position.c" b/src/
cp "$repo/src/window-position.h" b/include/
cp "$repo/protocol/nyan-window-position-v1.xml" b/protocols/
mkdir -p labwc/debian/patches
{
	cat <<'HEADER'
Description: Optional read-only window position protocol
 Adds nyan_window_position_v1, which reports the position of each window.
 It is offered only when labwc starts with LABWC_NYAN_WINDOW_POSITION=1.
Author: 8796n <info@8796.jp>
Forwarded: no
Last-Update: 2026-10-02

HEADER
	diff -Nrup a b || [ "$?" -eq 1 ]
} > labwc/debian/patches/nyan-window-position.patch
echo nyan-window-position.patch >> labwc/debian/patches/series
rm -r a b
cat >> labwc/debian/copyright <<'COPYRIGHT'

Files:     src/window-position.c include/window-position.h
Copyright: 2026 8796n <info@8796.jp>
License:   GPL-2

Files:     protocols/nyan-window-position-v1.xml
Copyright: 2026 8796n <info@8796.jp>
License:   Expat
COPYRIGHT

cd labwc
DEBFULLNAME='8796n' DEBEMAIL='info@8796.jp' \
	dch --newversion "$version$suffix" --distribution trixie --force-distribution \
	'Unofficial build: add the optional read-only window position protocol.'
# meson asks git for the version; keep it from finding an enclosing checkout.
GIT_CEILING_DIRECTORIES="$output" dpkg-buildpackage -us -uc -j"$(nproc)"
echo "Built in $output (not installed)."
