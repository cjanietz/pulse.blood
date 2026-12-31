#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh

sh tests/toolchain.sh
python3 -B tests/versions.py

sh tests/consumer.sh
blood check --frozen
blood lint --frozen
sh tests/run-one.sh 'pulse.pulse package version'
sh tests/run-one.sh 'pulse.pulse package version' --release
sh tests/pages.sh
for mode in --dev --release; do
    result=$(blood test --frozen "$mode" -k 'pulse.') || { echo "$result"; exit 1; }
    echo "$result"
    sh tests/summary.sh 20 "$result"
    sh tests/service.sh "$mode"
    sh tests/lifecycle.sh "$mode"
    sh tests/render.sh "$mode"
done
