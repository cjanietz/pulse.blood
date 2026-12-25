#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export BLOOD_NO_VERDICT_CACHE=1
export GIT_ALLOW_PROTOCOL=file

sh tests/toolchain.sh
python3 -B tests/versions.py

sh tests/consumer.sh
blood check
blood lint
sh tests/run-one.sh 'pulse.pulse package version'
sh tests/run-one.sh 'pulse.pulse package version' --release
sh tests/pages.sh
for mode in --dev --release; do
    result=$(blood test "$mode" -k 'pulse.') || { echo "$result"; exit 1; }
    echo "$result"
    echo "$result" | grep -q 'picked=20 executed=20 passed=20 failed=0 skipped=0 refused=0'
    sh tests/service.sh "$mode"
    sh tests/lifecycle.sh "$mode"
    sh tests/render.sh "$mode"
done
