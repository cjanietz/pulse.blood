#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root=$(pwd -P)
workspace=$(mktemp -d "${TMPDIR:-/tmp}/pulse.XXXXXXXX")
trap 'rm -rf "$workspace"' EXIT
trap 'exit 1' HUP INT TERM

mkdir "$workspace/pulse" "$workspace/client"
cp package.blood lib.blood "$workspace/pulse/"
cp examples/basic.blood.example "$workspace/client/basic_tests.blood"

cd "$workspace"
echo 'Workspace { members: ["pulse", "client"] }' > workspace.blood
echo 'Package { name: "client", deps: [Dep { name: "pulse", caps: [] }] }' > client/package.blood
sh "$root/tests/run-one.sh" 'client.pulse consumer version'
