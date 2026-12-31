#!/usr/bin/env bash
# Run every check. Nothing is installed and nothing shows up on the screen.
cd "$(dirname "$(readlink -f "$0")")/.." || exit 1
export PYTHONDONTWRITEBYTECODE=1
status=0
if command -v shellcheck >/dev/null; then
    shellcheck ./*.sh tests/run.sh lockscreen/clareira-lock || status=1
else
    echo "shellcheck is not installed; skipped."
fi
python3 -m unittest discover -s tests "$@" || status=1
exit $status
