#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export PULSE_BROWSER=chromium
python3 -B tests/qualification/prerequisites.py check
.tools/browser/bin/python -B tests/browser_inputs.py test
sh tests/http.sh board-performance
sh tests/storage.sh performance
python3 -B tests/qualification/budget.py check
