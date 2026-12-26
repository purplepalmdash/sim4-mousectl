#!/bin/sh
# Build all release assets into dist/:
#   dist/sims4-mousectl_<version>_all.deb
#   dist/sims4-mousectl-<version>.tar.gz    (git archive of HEAD)
#   dist/SHA256SUMS
#
# Run from a clean tree (all changes committed, ideally on the release tag).
set -eu

ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
cd "$ROOT"

if [ -z "${VERSION:-}" ]; then
    VERSION=$(python3 -c 'import re; print(re.search(r"__version__ = \"([^\"]+)\"", open("sims4_mousectl/__init__.py").read()).group(1))')
fi
export VERSION

if [ -n "$(git status --porcelain)" ] && [ "${ALLOW_DIRTY:-0}" != "1" ]; then
    echo "build-release.sh: working tree is dirty; commit your changes first (or set ALLOW_DIRTY=1 for a local test build)." >&2
    exit 1
fi

sh "$ROOT/scripts/build-deb.sh"

SRC_TGZ="$ROOT/dist/sims4-mousectl-${VERSION}.tar.gz"
git archive --format=tar.gz --prefix="sims4-mousectl-${VERSION}/" -o "$SRC_TGZ" HEAD

rm -f "$ROOT/dist/SHA256SUMS"
(
    cd "$ROOT/dist"
    sha256sum "sims4-mousectl_${VERSION}_all.deb" "sims4-mousectl-${VERSION}.tar.gz" > SHA256SUMS
)

echo
echo "Release assets for v${VERSION}:"
ls -l "$ROOT/dist/sims4-mousectl_${VERSION}_all.deb" "$SRC_TGZ" "$ROOT/dist/SHA256SUMS"
cat "$ROOT/dist/SHA256SUMS"