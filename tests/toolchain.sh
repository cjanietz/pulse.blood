#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
python3 -B tests/runtime.py show
python3 -B tests/runtime.py controls
work=$(mktemp -d)
pulse_scratch
cd "$work"
echo 'Package { name: "probe" }' >package.blood
cat >store_tests.blood <<'BLOOD'
namespace probe
test "store identity" { assert std.mem.size_of<u64>() == 8 }
BLOOD
blood pkg lock --offline
blood check --frozen
result=$(blood test --frozen --exact -k 'probe.store identity')
test "$result" = 'ok listed=0 picked=1 executed=1 passed=1 failed=0 skipped=0 refused=0'
echo "$result"
