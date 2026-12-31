#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-check}" in check|write) mode=${1:-check} ;; *) exit 2 ;; esac
. ./tests/environment.sh
blood check --frozen
python3 -B tools/api_reference.py pulse "$mode"
case "${2:-full}" in
    core) exit ;;
    full) sh tests/http.sh reference "$mode" ;;
    *) exit 2 ;;
esac
