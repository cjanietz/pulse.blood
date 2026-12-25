#!/bin/sh
# Source from the checkout root to construct a disposable core client.
set -eu
root=$PWD
export GIT_ALLOW_PROTOCOL=file
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
export BLOOD_NO_VERDICT_CACHE=1
mkdir "$work/pulse" "$work/client" "$work/.blood"
cp ./*.blood "$work/pulse/"
cp package.lock "$work/"
cp -R .blood/pkgs "$work/.blood/" || { echo 'Run sh tests/prepare.sh' >&2; exit 1; }
cd "$work"
echo 'Workspace { members: ["pulse", "client"] }' > workspace.blood
echo 'Package { name: "client", deps: [Dep { name: "pulse", caps: [] }] }' > client/package.blood
blood pkg lock --offline
cmp package.lock "$root/package.lock"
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
    blood pkg lock --offline
    cmp package.lock "$root/package.lock"
}
