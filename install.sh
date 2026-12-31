#!/usr/bin/env bash
# Generate and install the theme. Run it WITHOUT sudo: it asks for the password only for the system part.
#   ./install.sh          login + lock screen
#   ./install.sh login    login only
#   ./install.sh lock     lock screen only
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
        *) sed -n '2,5p' "$0"; exit 1 ;;
    esac
    shift
done

[ "$(id -u)" != 0 ] || { echo "Run it without sudo: ./install.sh"; exit 1; }
DEST="$THEMES/clareira"
BACKUP="$CONF.before-clareira"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}"

python3 generate.py
MODE=$(python3 generate.py --mode)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT

is_ours() { grep -q '^Theme-Id=clareira$' "$1/metadata.desktop" 2>/dev/null; }

install_login() {
    command -v sddm-greeter-qt6 >/dev/null || { echo "SDDM (Qt 6 version) is not installed."; return 1; }
    if [ -e "$DEST" ] && ! is_ours "$DEST"; then
        echo "$DEST exists and is not this theme; nothing was changed."; return 1
    fi
    if [ -n "$(find sddm -type l -print -quit)" ]; then
        echo "Refusing to install: symbolic links found inside sddm/." >&2; return 1
    fi
    # Copy next to the old version first, then swap: a failure midway leaves the login as it was.
    "${SUDO[@]}" rm -rf "$DEST.new"
    "${SUDO[@]}" mkdir -p "$DEST.new"
    "${SUDO[@]}" cp -rP sddm/. LICENSE "$DEST.new/"
    "${SUDO[@]}" chown -R "$("${SUDO[@]}" id -u):$("${SUDO[@]}" id -g)" "$DEST.new"
    "${SUDO[@]}" chmod -R u=rwX,go=rX "$DEST.new"
    "${SUDO[@]}" rm -rf "$DEST"
    "${SUDO[@]}" mv "$DEST.new" "$DEST"

    # Keep the config from before the theme (empty if there was none); never overwrite it.
    if "${SUDO[@]}" test -e "$CONF.antes-clareira" && ! "${SUDO[@]}" test -e "$BACKUP"; then
        "${SUDO[@]}" mv "$CONF.antes-clareira" "$BACKUP"
    fi
    local conf_mode=644
    if "${SUDO[@]}" test -e "$CONF"; then
        conf_mode=$("${SUDO[@]}" stat -c '%a' "$CONF")
        "${SUDO[@]}" test -e "$BACKUP" || "${SUDO[@]}" cp -p "$CONF" "$BACKUP"
        "${SUDO[@]}" cat "$CONF" > "$TMP/conf.in"
    else
        "${SUDO[@]}" test -e "$BACKUP" || "${SUDO[@]}" touch "$BACKUP"
        : > "$TMP/conf.in"
    fi
    # Python runs as a regular user; root only installs the result with original permissions.
    python3 tools/sddm_conf.py enable "$TMP/conf.in" "$DEST" > "$TMP/sddm.conf"
    "${SUDO[@]}" install -m "$conf_mode" "$TMP/sddm.conf" "$CONF"
    echo "[login] installed. It shows up at the next logout."
}

restore_lock_command() {
    local file="$DATA/clareira/previous-lock-command"
    [ -e "$file" ] || return 0
    if [ -s "$file" ]; then xfconf-query -c xfce4-session -p /general/LockCommand -n -t string -s "$(cat "$file")"
    else xfconf-query -c xfce4-session -p /general/LockCommand -r; fi
    rm "$file"
}

install_lock() {
    local css="$DATA/clareira/lockscreen" gtk="$CONFIG/gtk-3.0/gtk.css" css_uri
    if [ "$MODE" = none ]; then restore_lock_command; echo "[lock] mode = none; skipped."; return; fi
    if command -v xfce4-screensaver >/dev/null; then
        mkdir -p "$css" "$CONFIG/gtk-3.0"
        rm -rf "$DATA/clareira/bloqueio"
        cp lockscreen/*.png lockscreen/*.css "$css/"
        install -Dm644 sddm/fonts/GladePix.ttf "$DATA/fonts/GladePix.ttf"
        fc-cache -f "$DATA/fonts" || true
        touch "$gtk"
        css_uri=$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve().as_uri())' "$css/lockscreen.css")
        # @import must come first; writing with "cat >" keeps gtk.css a symlink if it is one.
        { printf '@import url("%s"); /* Clareira theme */\n' "$css_uri"
          sed -E '/\/\* Clareira theme \*\/|clareira\/(lockscreen|bloqueio)\/lockscreen\.css/d' "$gtk"; } > "$TMP/gtk.css"
        cat "$TMP/gtk.css" > "$gtk"
        echo "[lock] XFCE password screen dressed up. Try it with: xflock4"
    elif [ "$MODE" = theme ]; then
        echo "[lock] mode = theme needs xfce4-screensaver; skipped. See mode = sddm in theme.conf."
        return
    fi
    if [ "$MODE" = sddm ]; then
        local lock="$DATA/clareira/clareira-lock" previous
        install -Dm755 lockscreen/clareira-lock "$lock"
        if command -v xfconf-query >/dev/null && [[ "${XDG_CURRENT_DESKTOP:-}" == *XFCE* ]]; then
            previous=$(xfconf-query -c xfce4-session -p /general/LockCommand 2>/dev/null || true)
            [ "$previous" = "$lock" ] || printf '%s' "$previous" > "$DATA/clareira/previous-lock-command"
            xfconf-query -c xfce4-session -p /general/LockCommand -n -t string -s "$lock"
            echo "[lock] the XFCE lock command now opens SDDM."
        else
            echo "[lock] create a keyboard shortcut in your desktop for: $lock"
        fi
    else
        restore_lock_command
    fi
}

if [ "$WHAT" != lock ]; then install_login; fi
if [ "$WHAT" != login ]; then install_lock; fi
echo "To undo: ./restore.sh"
