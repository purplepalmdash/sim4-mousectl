#!/bin/sh
# Install / uninstall sims4-mousectl:
#   * udev rule so the mouse's hidraw interface is usable without root
#   * a symlink to the launcher in /usr/local/bin (or ~/.local/bin)
#
# Usage: ./install.sh [--uninstall] [--prefix DIR]
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
RULE_NAME="60-sims4-mouse.rules"
RULE_SRC="$SCRIPT_DIR/udev/$RULE_NAME"
RULE_DST="/etc/udev/rules.d/$RULE_NAME"
BIN_NAME="sims4-mousectl"
PREFIX=""
UNINSTALL=0

usage() {
    cat <<'EOF'
Install / uninstall sims4-mousectl:
  * udev rule so the mouse's hidraw interface is usable without root
  * a symlink to the launcher in /usr/local/bin (or ~/.local/bin)

Usage: ./install.sh [--uninstall] [--prefix DIR]
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --uninstall) UNINSTALL=1 ;;
        --prefix) shift; [ $# -gt 0 ] || { usage >&2; exit 2; }; PREFIX=$1 ;;
        --prefix=*) PREFIX=${1#--prefix=} ;;
        -h|--help) usage; exit 0 ;;
        *) echo "install.sh: unknown argument: $1" >&2; usage >&2; exit 2 ;;
    esac
    shift
done

if [ -z "$PREFIX" ]; then
    if [ -w /usr/local/bin ] || [ "$(id -u)" -eq 0 ]; then
        PREFIX=/usr/local
    else
        PREFIX="$HOME/.local"
    fi
fi
LINK="$PREFIX/bin/$BIN_NAME"

as_root() {
    if [ "$(id -u)" -eq 0 ]; then
        "$@"
    elif command -v sudo >/dev/null 2>&1; then
        sudo "$@"
    else
        echo "install.sh: need root for: $*" >&2
        return 1
    fi
}

if [ "$UNINSTALL" -eq 1 ]; then
    if [ -e "$LINK" ] || [ -L "$LINK" ]; then
        as_root rm -f "$LINK"
        echo "Removed $LINK"
    fi
    if [ -e "$RULE_DST" ]; then
        as_root rm -f "$RULE_DST"
        echo "Removed $RULE_DST"
        as_root udevadm control --reload-rules >/dev/null 2>&1 || true
        as_root udevadm trigger --subsystem-match=hidraw >/dev/null 2>&1 || true
    fi
    echo "Uninstalled."
    exit 0
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "install.sh: python3 is required" >&2
    exit 1
fi

# 1. udev rule (device permissions)
if [ -f "$RULE_SRC" ]; then
    as_root install -m 0644 "$RULE_SRC" "$RULE_DST"
    echo "Installed $RULE_DST"
    if command -v udevadm >/dev/null 2>&1; then
        as_root udevadm control --reload-rules || true
        as_root udevadm trigger --subsystem-match=hidraw || true
    fi
    echo "Replug the mouse if it is already connected."
else
    echo "install.sh: missing $RULE_SRC" >&2
    exit 1
fi

# 2. launcher symlink
if [ ! -d "$PREFIX/bin" ]; then
    mkdir -p "$PREFIX/bin" 2>/dev/null || as_root mkdir -p "$PREFIX/bin"
fi
chmod +x "$SCRIPT_DIR/bin/$BIN_NAME"
if [ -w "$PREFIX/bin" ]; then
    ln -sfn "$SCRIPT_DIR/bin/$BIN_NAME" "$LINK"
else
    as_root ln -sfn "$SCRIPT_DIR/bin/$BIN_NAME" "$LINK"
fi
echo "Installed $LINK -> $SCRIPT_DIR/bin/$BIN_NAME"

case ":$PATH:" in
    *":$PREFIX/bin:"*) ;;
    *) echo "Note: $PREFIX/bin is not in your PATH; add it or run $LINK directly." ;;
esac

echo
echo "Done. Try:  $BIN_NAME info"
echo "            $BIN_NAME color '#19ff00'"
echo "            $BIN_NAME preset aurora"