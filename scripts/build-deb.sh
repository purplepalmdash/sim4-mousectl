#!/bin/sh
# Build dist/sims4-mousectl_<version>_all.deb from the working tree.
#
# Usage: scripts/build-deb.sh            (VERSION defaults to sims4_mousectl.__version__)
#        VERSION=1.1.1 scripts/build-deb.sh
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

if [ -z "${VERSION:-}" ]; then
    VERSION=$(python3 -c 'import re; print(re.search(r"__version__ = \"([^\"]+)\"", open("sims4_mousectl/__init__.py").read()).group(1))')
fi
DIST="$ROOT/dist"
STAGE=$(mktemp -d "${TMPDIR:-/tmp}/sims4-mousectl-deb.XXXXXX")
trap 'rm -rf "$STAGE"' EXIT INT TERM
chmod 0755 "$STAGE"

mkdir -p "$STAGE/DEBIAN" \
         "$STAGE/usr/bin" \
         "$STAGE/usr/lib/sims4-mousectl" \
         "$STAGE/usr/lib/udev/rules.d" \
         "$STAGE/usr/share/applications" \
         "$STAGE/usr/share/icons/hicolor/scalable/apps" \
         "$STAGE/usr/share/doc/sims4-mousectl"

# Python package (source + panel static assets; no __pycache__)
(cd "$ROOT" && tar -cf - --exclude='__pycache__' --exclude='*.pyc' --owner=0 --group=0 sims4_mousectl) \
    | (cd "$STAGE/usr/lib/sims4-mousectl" && tar -xf -)

# Launchers
install -m 0755 packaging/launchers/sims4-mousectl "$STAGE/usr/bin/sims4-mousectl"
install -m 0755 packaging/launchers/sims4-mouse-panel "$STAGE/usr/bin/sims4-mouse-panel"
install -m 0755 packaging/launchers/sims4-mouse-tray "$STAGE/usr/bin/sims4-mouse-tray"

# udev rule (helps hidraw permissions on desktop systems)
install -m 0644 udev/60-sims4-mouse.rules "$STAGE/usr/lib/udev/rules.d/60-sims4-mouse.rules"

# Desktop entries + icon ("Sims 4 Mouse Panel" opens the browser + keeps a tray icon;
# "Sims 4 Mouse Tray" starts the resident tray icon only)
sed -e 's|@TRAY@|/usr/bin/sims4-mouse-tray|g' \
    -e 's|@LINK@|/usr/bin/sims4-mouse-panel|g' \
    -e 's|@ICON@|sims4-mouse-panel|g' \
    packaging/sims4-mouse-panel.desktop.in > "$STAGE/usr/share/applications/sims4-mouse-panel.desktop"
sed -e 's|@TRAY@|/usr/bin/sims4-mouse-tray|g' \
    -e 's|@LINK@|/usr/bin/sims4-mouse-tray|g' \
    -e 's|@ICON@|sims4-mouse-panel|g' \
    packaging/sims4-mouse-tray.desktop.in > "$STAGE/usr/share/applications/sims4-mouse-tray.desktop"
chmod 0644 "$STAGE/usr/share/applications/sims4-mouse-panel.desktop" \
           "$STAGE/usr/share/applications/sims4-mouse-tray.desktop"
install -m 0644 packaging/sims4-mouse-panel.svg "$STAGE/usr/share/icons/hicolor/scalable/apps/sims4-mouse-panel.svg"

# Documentation
for f in README.md README.en.md README.zh-TW.md README.ja.md README.fr.md README.es.md README.pt.md README.ru.md README.ar.md CHANGELOG.md; do
    [ -f "$f" ] && install -m 0644 "$f" "$STAGE/usr/share/doc/sims4-mousectl/$f"
done
for f in protocol.md IMPLEMENTATION.md TECHNICAL.md TESTING.md RELEASE.md; do
    [ -f "docs/$f" ] && install -m 0644 "docs/$f" "$STAGE/usr/share/doc/sims4-mousectl/$f"
done
install -m 0644 packaging/deb/copyright "$STAGE/usr/share/doc/sims4-mousectl/copyright"
gzip -9 -n -c CHANGELOG.md > "$STAGE/usr/share/doc/sims4-mousectl/changelog.gz"
chmod 0644 "$STAGE/usr/share/doc/sims4-mousectl/changelog.gz"

# Control file + maintainer scripts
SIZE=$(du -sk --apparent-size "$STAGE/usr" | cut -f1)
sed -e "s/@VERSION@/$VERSION/g" -e "s/@SIZE@/$SIZE/g" packaging/deb/control.in > "$STAGE/DEBIAN/control"
install -m 0755 packaging/deb/postinst "$STAGE/DEBIAN/postinst"
install -m 0755 packaging/deb/postrm "$STAGE/DEBIAN/postrm"

# Normalise permissions (directories 0755, files 0644, launchers 0755)
chmod -R u+rwX,go+rX,go-w "$STAGE/usr"

# md5sums
(cd "$STAGE" && find usr -type f -print0 | sort -z | xargs -0 md5sum > DEBIAN/md5sums)

mkdir -p "$DIST"
OUT="$DIST/sims4-mousectl_${VERSION}_all.deb"
dpkg-deb --root-owner-group -Zxz --build "$STAGE" "$OUT" >/dev/null
echo "Built $OUT"