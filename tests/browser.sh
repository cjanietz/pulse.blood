#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
case "${1:-test}" in
    fetch)
        test "${PULSE_OFFLINE:-0}" != 1 || { echo 'Browser preparation disabled' >&2; exit 1; }
        for engine in chromium firefox; do
            case "$engine" in
                chromium) envdir=.tools/browser; version=1.58.0 ;;
                firefox) envdir=.tools/firefox; version=1.66.1 ;;
            esac
            python3 -m venv "$envdir"
            py=$envdir/bin/python
            "$py" -m pip install --disable-pip-version-check "playwright==$version"
            if [ "$engine" = chromium ]; then
                "$py" -m playwright install chromium --only-shell
            else
                "$py" -m playwright install firefox
            fi
            PULSE_BROWSER=$engine "$py" -B tests/browser_inputs.py fetch
        done
        exit ;;
    test) ;;
    serve) exec sh tests/http.sh serve ;;
    *) exit 2 ;;
esac
. ./tests/browser_env.sh
"$PULSE_PY" -B tests/browser_inputs.py test
exec sh tests/http.sh browser
