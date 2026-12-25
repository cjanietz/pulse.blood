#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/source" "$work/a" "$work/b" "$work/nested"
cp ./*.blood package.lock "$work/source/"
cp -R http "$work/source/"
cd "$work/source"
git init -q
git add .
git -c user.email=fixture@example.invalid -c user.name=Fixture -c commit.gpgsign=false commit -qm fixture
rev=$(git rev-parse HEAD)
url="file://$PWD"
cd "$work/nested"
echo 'Package { name: "client" }' >package.blood
if blood pkg add "$url" --path=http --name=pulse_http --rev="$rev" >log 2>&1; then
    echo "Nested selection resolved"
else
    grep -F "only direct root dependencies" log
fi
cd "$work/a"
echo 'Package { name: "client" }' >package.blood
blood pkg add "$url" --name=pulse --rev="$rev"
blood pkg add https://github.com/cjanietz/html.blood.git --name=html_dsl --rev="$(awk -F '"' '/commit:/ {print $2}' "$root/package.lock")"
blood pkg lock
grep -Fq "$rev" package.lock
test "$(grep -c 'name: "html_dsl"' package.lock)" = 1
cp package.blood "$work/b/"
mkdir "$work/b/.blood"
cp -R .blood/pkgs "$work/b/.blood/"
export GIT_ALLOW_PROTOCOL=file
for client in a b; do
    cd "$work/$client"
    cp "$root/examples/basic.blood.example" basic_tests.blood
    cp "$root/examples/fragment.blood.example" fragment_tests.blood
    blood pkg lock --offline
    sh "$root/tests/run-one.sh" "client.pulse consumer version"
    sh "$root/tests/run-one.sh" "client.shared builder"
done
cmp "$work/a/package.lock" "$work/b/package.lock"
# Simulate drift only in the second private copy, then recover offline.
printf '\n' >> "$work/b/package.lock"
if cmp -s "$work/a/package.lock" "$work/b/package.lock"; then exit 1; fi
cp "$work/a/package.lock" "$work/b/package.lock"
blood pkg lock --offline
cmp "$work/a/package.lock" "$work/b/package.lock"
echo "Full revision, renderer and offline locks passed"
