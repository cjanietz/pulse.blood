#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. tests/core.sh
cp "$root/examples/basic.blood.example" client/basic_tests.blood
sh "$root/tests/run-one.sh" 'client.pulse consumer version'
