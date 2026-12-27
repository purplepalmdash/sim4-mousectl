#!/bin/sh
# Install / uninstall sims4-mousectl, the graphical panel and the tray icon:
#   * udev rule so the mouse's hidraw interface is usable without root
#   * symlinks for sims4-mousectl, sims4-mouse-panel and sims4-mouse-tray in /usr/local/bin (or ~/.local/bin)
#   * desktop entries ("Sims 4 Mouse Panel" + "Sims 4 Mouse Tray") and icon
#
# Usage: ./install.sh [--uninstall] [--prefix DIR]
set -eu

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
RULE_NAME="60-sims4-mouse.rules"
RULE_SRC="$SCRIPT_DIR/udev/$RULE_NAME"
RULE_DST="/etc/udev/rules.d/$RULE_NAME"
CLI_NAME="sims4-mousectl"
PANEL_NAME="sims4-mouse-panel"
TRAY_NAME="sims4-mouse-tray"
UNINSTALL=0
PREFIX=""

usage() {
    cat <<'EOF'
Install / uninstall sims4-mousectl, sims4-mouse-panel and the tray icon:
  * udev rule so the mouse's hidraw interface is usable without root
  * symlinks in /usr/local/bin (or ~/.local/bin)
  * desktop entries ("Sims 4 Mouse Panel" / "Sims 4 Mouse Tray") and icon
  * optional tray autostart is toggled inside the tray menu ("Start on Login")

Usage: ./install.sh [--uninstall] [--prefix DIR]
EOF
}

while [ $# -gt 0 ]; do
    case "$1" in
        --uninstall) UNINSTALL=1 ;;
        --prefix) shift; [ $# -gt 0 ] || { usage >&2; exit 2; }; PREFIX=$1 ;;
        --prefix=*) PREFIX=${1#--prefix=} ;;
        -h|--help) usage; exit 0 ;;
        *) echo "install.sh: unknown argument: $1" >&2; usage >&2; exit 1 ;;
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
PREFIX=${PREFIX%/}
BIN_DIR="$PREFIX/bin"
SHARE_DIR="$PREFIX/share"
APPS_DIR="$SHARE_DIR/applications"
ICONS_DIR="$SHARE_DIR/icons/hicolor/scalable/apps"
CLI_LINK="$BIN_DIR/$CLI_NAME"
PANEL_LINK="$BIN_DIR/$PANEL_NAME"
TRAY_LINK="$BIN_DIR/$TRAY_NAME"
PANEL_DESKTOP="$APPS_DIR/$PANEL_NAME.desktop"
TRAY_DESKTOP="$APPS_DIR/$TRAY_NAME.desktop"
ICON_NAME="$PANEL_NAME.svg"
ICON_SRC="$SCRIPT_DIR/packaging/$ICON_NAME"
ICON_DST="$ICONS_DIR/$ICON_NAME"
PANEL_DESKTOP_SRC="$SCRIPT_DIR/packaging/$PANEL_NAME.desktop.in"
TRAY_DESKTOP_SRC="$SCRIPT_DIR/packaging/$TRAY_NAME.desktop.in"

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

is_root_writable() {
    [ "$(id -u)" -eq 0 ] || [ -w "$(dirname "$1")" ]
}

ensure_dir() {
    [ -d "$1" ] && return 0
    mkdir -p "$1" 2>/dev/null || as_root mkdir -p "$1"
}

install_file() { # mode src dst
    ensure_dir "$(dirname "$3")"
    if is_root_writable "$3"; then
        install -m "$1" "$2" "$3"
    else
        as_root install -m "$1" "$2" "$3"
    fi
}

remove_file() {
    if [ -e "$1" ] || [ -L "$1" ]; then
        if is_root_writable "$1"; then
            rm -f "$1"
        else
            as_root rm -f "$1"
        fi
        echo "Removed $1"
    fi
}

if [ "$UNINSTALL" -eq 1 ]; then
    remove_file "$CLI_LINK"
    remove_file "$PANEL_LINK"
    remove_file "$TRAY_LINK"
    remove_file "$PANEL_DESKTOP"
    remove_file "$TRAY_DESKTOP"
    remove_file "$ICON_DST"
    if [ -e "$RULE_DST" ]; then
        remove_file "$RULE_DST"
        as_root udevadm control --reload-rules >/dev/null 2>&1 || true
        as_root udevadm trigger --subsystem-match=hidraw >/dev/null 2>&1 || true
    fi
    if command -v update-desktop-database >/dev/null 2>&1 && [ -d "$APPS_DIR" ]; then
        update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
    fi
    echo "Uninstalled. (The tray autostart entry, if enabled, is in ~/.config/autostart/sims4-mouse-tray.desktop.)"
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

# 2. launchers
chmod +x "$SCRIPT_DIR/bin/$CLI_NAME" "$SCRIPT_DIR/bin/$PANEL_NAME" "$SCRIPT_DIR/bin/$TRAY_NAME"
ensure_dir "$BIN_DIR"
if is_root_writable "$CLI_LINK"; then
    ln -sfn "$SCRIPT_DIR/bin/$CLI_NAME" "$CLI_LINK"
    ln -sfn "$SCRIPT_DIR/bin/$PANEL_NAME" "$PANEL_LINK"
    ln -sfn "$SCRIPT_DIR/bin/$TRAY_NAME" "$TRAY_LINK"
else
    as_root ln -sfn "$SCRIPT_DIR/bin/$CLI_NAME" "$CLI_LINK"
    as_root ln -sfn "$SCRIPT_DIR/bin/$PANEL_NAME" "$PANEL_LINK"
    as_root ln -sfn "$SCRIPT_DIR/bin/$TRAY_NAME" "$TRAY_LINK"
fi
echo "Installed $CLI_LINK -> $SCRIPT_DIR/bin/$CLI_NAME"
echo "Installed $PANEL_LINK -> $SCRIPT_DIR/bin/$PANEL_NAME"
echo "Installed $TRAY_LINK -> $SCRIPT_DIR/bin/$TRAY_NAME"

# 3. desktop entries + icon
if [ -f "$ICON_SRC" ]; then
    install_file 0644 "$ICON_SRC" "$ICON_DST"
fi
if [ -f "$PANEL_DESKTOP_SRC" ]; then
    TMP_DESKTOP=$(mktemp)
    sed -e "s|@TRAY@|$TRAY_LINK|g" -e "s|@LINK@|$PANEL_LINK|g" -e "s|@ICON@|$ICON_DST|g" "$PANEL_DESKTOP_SRC" > "$TMP_DESKTOP"
    install_file 0644 "$TMP_DESKTOP" "$PANEL_DESKTOP"
    rm -f "$TMP_DESKTOP"
    echo "Installed $PANEL_DESKTOP"
fi
if [ -f "$TRAY_DESKTOP_SRC" ]; then
    TMP_DESKTOP=$(mktemp)
    sed -e "s|@TRAY@|$TRAY_LINK|g" -e "s|@LINK@|$TRAY_LINK|g" -e "s|@ICON@|$ICON_DST|g" "$TRAY_DESKTOP_SRC" > "$TMP_DESKTOP"
    install_file 0644 "$TMP_DESKTOP" "$TRAY_DESKTOP"
    rm -f "$TMP_DESKTOP"
    echo "Installed $TRAY_DESKTOP"
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database "$APPS_DIR" >/dev/null 2>&1 || true
fi

case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) echo "Note: $BIN_DIR is not in your PATH; add it or run the launchers directly." ;;
esac

echo
echo "Done."
echo "  App menu:  \"Sims 4 Mouse Panel\"  (opens the panel + keeps a tray icon)"
echo "             \"Sims 4 Mouse Tray\"   (resident tray icon only; quit from its menu)"
echo "  CLI:       $CLI_NAME info  |  $PANEL_NAME  |  $TRAY_NAME"
echo "  Tray menu: Open Control Panel · Quick Lighting · Start on Login · Quit"
echo "  Tray needs python3-gi + gir1.2-ayatanaappindicator3-0.1 (already present on Ubuntu GNOME)."