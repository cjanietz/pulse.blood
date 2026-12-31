#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
. ./tests/browser_env.sh
py=$PULSE_PY
"$py" -B tests/browser_inputs.py test
sh tests/http.sh test
sh tests/http/pressure.sh
sh tests/http.sh live
"$py" -B tests/http/wire_browser.py
sh tests/http.sh board-traces
