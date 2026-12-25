#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
py=.tools/browser/bin/python
case "${1:-test}" in
    fetch)
        python3 -m venv .tools/browser
        "$py" -m pip install --disable-pip-version-check playwright==1.58.0
        "$py" -m playwright install chromium --only-shell
        ;;
    test) ;;
    serve) exec sh tests/http.sh serve ;;
    *) exit 2 ;;
esac
test -x "$py" || { echo 'Run sh tests/browser.sh fetch' >&2; exit 1; }
"$py" -B tests/browser_inputs.py "${1:-test}"
if [ "${1:-test}" = test ]; then exec sh tests/http.sh browser; fi
