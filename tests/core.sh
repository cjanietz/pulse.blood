#!/bin/sh
# Source from the checkout root to construct a disposable core client.
set -eu
root=$PWD
. ./tests/environment.sh
work=$(mktemp -d "${TMPDIR:-/tmp}/pulse-core.XXXXXXXX")
pulse_scratch
mkdir "$work/pulse" "$work/client"
cp ./*.blood "$work/pulse/"
cp package.lock "$work/"
cd "$work"
echo 'Workspace { members: ["pulse", "client"] }' > workspace.blood
echo 'Package { name: "client", deps: [Dep { name: "pulse", caps: [] }] }' > client/package.blood
pulse_replay "$root/package.lock"
render_client() {
    cat >client/package.blood <<EOF
Package {
    name: "client"
    deps: [
        Dep { name: "pulse", caps: [] }
        Dep { name: "html_dsl", source: .Git { url: "https://github.com/cjanietz/html.blood.git", rev: "$(awk -F '"' '/commit:/ {print $2}' package.lock)" }, caps: [] }
    ]
}
EOF
    pulse_replay "$root/package.lock"
}
