#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
# The cluster and production prerequisites cover crash, revocation,
# socket pressure, grace expiry and rolling replacement on this tree.
python3 -B tests/qualification/prerequisites.py check
export PULSE_BROWSER=chromium
sh tests/storage.sh load
