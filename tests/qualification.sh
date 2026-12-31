#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
exec python3 -B tests/qualification/runner.py "${1:-routine}"
