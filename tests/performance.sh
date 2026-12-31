#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
export PULSE_BROWSER=chromium
python3 -B tests/qualification/prerequisites.py check
.tools/browser/bin/python -B tests/browser_inputs.py test
sh tests/http.sh board-performance
sh tests/storage.sh performance
case "${1:-check}" in
    check|observe) python3 -B tests/qualification/budget.py "${1:-check}" ;;
    *) exit 2 ;;
esac
