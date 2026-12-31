#!/usr/bin/env bash
# Undo install.sh: bring back the previous login and lock screen. Run it without sudo.
#   ./restore.sh [login|lock]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

THEMES=/usr/share/sddm/themes
CONF=/etc/sddm.conf
SUDO=(sudo)
WHAT=all
while [ $# -gt 0 ]; do
    case "$1" in
        all|login|lock) WHAT="$1" ;;
        --themes) THEMES="$2"; shift ;;
        --conf) CONF="$2"; shift ;;
        --no-sudo) SUDO=() ;;
        *) sed -n '2,3p' "$0"; exit 1 ;;
    esac
    shift
done

[ "$(id -u)" != 0 ] || { echo "Run it without sudo: ./restore.sh"; exit 1; }
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"
BACKUP="$CONF.before-clareira"
"${SUDO[@]}" test -e "$BACKUP" || ! "${SUDO[@]}" test -e "$CONF.antes-clareira" || BACKUP="$CONF.antes-clareira"
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

if [ "$WHAT" != lock ]; then
    if "${SUDO[@]}" test -e "$BACKUP"; then
        conf_mode=644
        if "${SUDO[@]}" test -e "$CONF"; then
            conf_mode=$("${SUDO[@]}" stat -c '%a' "$CONF")
            "${SUDO[@]}" cat "$CONF" > "$TMP/conf.in"
        else
            : > "$TMP/conf.in"
        fi
        "${SUDO[@]}" cat "$BACKUP" > "$TMP/backup.in"
        # Only the keys changed by the theme go back; later edits to the file are kept.
        python3 tools/sddm_conf.py restore "$TMP/conf.in" "$TMP/backup.in" > "$TMP/sddm.conf"
        "${SUDO[@]}" install -m "$conf_mode" "$TMP/sddm.conf" "$CONF"
        "${SUDO[@]}" rm "$BACKUP"
        if grep -q '^Theme-Id=clareira$' "$THEMES/clareira/metadata.desktop" 2>/dev/null; then
            "${SUDO[@]}" rm -rf "$THEMES/clareira"
        fi
        echo "[login] previous configuration restored: $(grep '^Current=' "$TMP/sddm.conf" || echo "SDDM's default theme")"
    else
        echo "[login] no backup at $BACKUP; nothing to do."
    fi
fi

if [ "$WHAT" != login ]; then
    gtk="$CONFIG/gtk-3.0/gtk.css"
    if [ -f "$gtk" ]; then
        sed -i --follow-symlinks -E '/\/\* Clareira theme \*\/|clareira\/(lockscreen|bloqueio)\/lockscreen\.css/d' "$gtk"
        [ -s "$gtk" ] || [ -L "$gtk" ] || rm "$gtk"
    fi
    previous="$DATA/clareira/previous-lock-command"
    if [ -s "$previous" ]; then xfconf-query -c xfce4-session -p /general/LockCommand -n -t string -s "$(cat "$previous")"
    elif [ -e "$previous" ]; then xfconf-query -c xfce4-session -p /general/LockCommand -r; fi
    rm -rf "$DATA/clareira"
    rm -f "$DATA/fonts/GladePix.ttf"
    echo "[lock] default look restored."
fi
