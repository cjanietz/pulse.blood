#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec python3 -B tests/qualification/runner.py "${1:-routine}"
