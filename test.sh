#!/usr/bin/env bash
# Preview the theme without installing anything.
#   ./test.sh              login             (quit: Alt+F4, or Ctrl+C here)
#   ./test.sh lock         XFCE lock screen  (quit: Esc or Cancel)
#   ./test.sh lock-sddm    REALLY LOCKS the session and opens SDDM (quit: log in)
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"
case "${1:-login}" in
login)
    python3 generate.py
    echo "Quit: Alt+F4 or Ctrl+C. In this mode the login never completes and the power items are greyed out."
    QT_IM_MODULE=qtvirtualkeyboard QML2_IMPORT_PATH="$PWD/sddm/components/" \
        sddm-greeter-qt6 --test-mode --theme "$PWD/sddm" ;;
lock)
    python3 generate.py
    tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
    mkdir -p "$tmp/config/gtk-3.0" "$tmp/data/fonts"
    cp sddm/fonts/GladePix.ttf "$tmp/data/fonts/"
    css_uri=$(python3 -c 'from pathlib import Path; import sys; print(Path(sys.argv[1]).resolve().as_uri())' "$PWD/lockscreen/lockscreen.css")
    printf '@import url("%s");\n' "$css_uri" > "$tmp/config/gtk-3.0/gtk.css"
    echo "Quit: Esc or Cancel. Do not type wrong passwords on purpose: they are really checked."
    python3 tools/show_lockscreen.py "$tmp/config" "$tmp/data" ${2:+"$2"} ;;
lock-sddm)
    echo "Locking the session and opening the SDDM screen in 3 seconds (Ctrl+C cancels). Save your work first."
    echo "If it gets stuck: Ctrl+Alt+F2 (or F1, F3...) goes back to the session, which will ask for your password."
    sleep 3; exec bash lockscreen/clareira-lock ;;
*) sed -n '2,5p' "$0"; exit 1 ;;
esac
