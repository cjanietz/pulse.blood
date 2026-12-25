#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. tests/core.sh
cp "$root/examples/service.blood.example" client/service_tests.blood
sh "$root/tests/run-one.sh" "client.service types" "$@"
sh "$root/tests/run-one.sh" "client.memory trace" "$@"
sh "$root/tests/run-one.sh" "client.service settlement" "$@"
