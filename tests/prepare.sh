#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
before=$(mktemp)
trap 'rm -f "$before"' EXIT
cp package.lock "$before"
blood pkg fetch
cmp package.lock "$before"
sh tests/consumer.sh
