#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
root=$PWD
(
    work=$(mktemp -d)
    trap 'rm -rf "$work"' EXIT
    trap 'exit 1' HUP INT TERM
    cp package.blood package.lock "$work/"
    cd "$work"
    pulse_fetch
    pulse_replay "$root/package.lock"
)
sh tests/consumer.sh
