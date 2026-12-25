#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/pulse" "$work/pulse_http" "$work/client"
cp ./*.blood "$work/pulse/"
cp http/*.blood "$work/pulse_http/"
cp tests/http/package.blood.example "$work/client/package.blood"
cp tests/http/workspace.blood.example "$work/workspace.blood"
cp tests/http/response.blood.example "$work/client/response_tests.blood"
asset=$(cat tests/http/asset.txt)
test "$asset" = 'Pulse fixture'
printf 'namespace client\nconst asset: str = "%s"\n' "$asset" >"$work/client/asset.blood"
lock=$root/tests/http/package.lock
cache=$root/.blood/http
cd "$work"
case "${1:-test}" in
    lock) blood pkg lock; cp package.lock "$lock"; exit ;;
    fetch)
        cp "$lock" .
        blood pkg fetch
        cmp "$lock" package.lock
        mkdir -p "$cache"
        cp -R .blood/pkgs "$cache/"
        exit ;;
    test) ;;
    *) exit 2 ;;
esac
cp "$lock" .
export GIT_ALLOW_PROTOCOL=file
mkdir .blood
cp -R "$cache/pkgs" .blood/
blood pkg lock --offline
cmp "$lock" package.lock
sh "$root/tests/run-one.sh" "client.http response"
refuse() {
    label=$1
    pattern=$2
    shift 2
    if "$@" >log 2>&1; then echo "Unexpected acceptance of $label"; exit 1; fi
    grep -Eq "$pattern" log || { cat log; exit 1; }
    echo "$label rejected"
}
for edge in http pulse_http; do
    sed "/name: \"$edge\"/s/\.Clock, //" "$root/tests/http/package.blood.example" >client/package.blood
    refuse "$edge" "$edge.*(capability .?Clock)" blood test --no-color
done
cp "$root/tests/http/package.blood.example" client/package.blood
sed '/name: "http"/s/\.Clock, //' "$root/http/package.blood" >pulse_http/package.blood
refuse adapter "http.*capability .?Clock" blood test --no-color
cp "$root/http/package.blood" pulse_http/package.blood
for edge in schedule tls tls.io; do
    sed "/\"$edge\"/d" "$root/tests/http/workspace.blood.example" >workspace.blood
    refuse "$edge" "http -> $edge.*caps:" blood pkg lock --offline
done
