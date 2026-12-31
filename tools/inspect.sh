#!/bin/sh
# Explicitly launch a disposable demo, never a production service.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
variant=${1:-memory}
case "$variant" in memory|durable) ;; *) echo 'Usage: sh tools/inspect.sh [memory|durable]' >&2; exit 2 ;; esac
if [ "${PULSE_MODE-demo}" != demo ] || [ -n "${PULSE_PROXY:-}${PULSE_ORIGIN:-}" ]; then
    echo 'Invalid Pulse inspection configuration' >&2
    exit 2
fi
umask 077
. ./tests/environment.sh
work=$(mktemp -d "${TMPDIR:-/tmp}/pulse-development.XXXXXXXX")
pulse_scratch
pid=
cleanup() {
    if [ -n "$pid" ]; then
        kill -TERM "$pid" 2>/dev/null || true
        wait "$pid" 2>/dev/null || true
    fi
    rm -rf "$work" "$pulse_build"
}
trap cleanup EXIT
trap 'exit 1' HUP TERM
trap 'exit 0' INT
. ./tools/inspect_build.sh
build_inspected_boards
touch .pulse-development
python3 -B "$root/tools/inspect_board.py" "$variant" &
pid=$!
wait "$pid"
pid=
