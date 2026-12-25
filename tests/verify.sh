#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
export BLOOD_NO_VERDICT_CACHE=1

sh tests/toolchain.sh
if ! grep -Eq '^[[:space:]]*name:[[:space:]]*"pulse"[[:space:]]*$' package.blood ||
   ! grep -Eq '^[[:space:]]*version:[[:space:]]*"0\.1\.0"[[:space:]]*$' package.blood; then
    echo "Expected package.blood to declare pulse 0.1.0" >&2
    exit 1
fi

blood check
blood lint
sh tests/run-one.sh 'pulse.pulse package version'
sh tests/run-one.sh 'pulse.pulse package version' --release
sh tests/consumer.sh
