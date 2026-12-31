#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
. ./tests/browser_env.sh
case "${1:-test}" in
    serve|native|build|archive) ;;
    test)
        "$PULSE_PY" -B tests/browser_inputs.py test
        sh tests/http.sh board-test
        exec sh tests/http.sh board-archive-test ;;
    archive-test) "$PULSE_PY" -B tests/browser_inputs.py test ;;
    *) exit 2 ;;
esac
exec sh tests/http.sh "board-${1:-test}"
