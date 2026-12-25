#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-run}" in
    online) exec python3 -B tools/docs.py online ;;
    check) python3 -B tools/docs.py check; exec sh tests/reference.sh check ;;
    run) exec python3 -B tests/qualification/runner.py docs ;;
    *) exit 2 ;;
esac
