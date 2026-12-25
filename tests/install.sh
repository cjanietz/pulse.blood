#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root=$PWD
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mode=${1:-fixture}
case "$mode" in
    fixture)
        mkdir "$work/source" "$work/nested"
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
            grep -q "only direct root dependencies" log
        fi ;;
    candidate|sha|main)
        rev=${2:?Supply the reviewed full commit}
        test "$rev" = "$(git rev-parse HEAD)" || { echo "Revision mismatch" >&2; exit 1; }
        url="file://$root"
        if [ "$mode" != candidate ]; then
            url=https://github.com/cjanietz/pulse.blood.git
            unset GIT_ASKPASS SSH_ASKPASS GIT_CONFIG_PARAMETERS GIT_CONFIG_COUNT BLOOD_PKG_ALLOW_LOCAL
            export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null GIT_TERMINAL_PROMPT=0
            export HOME="$work/home" XDG_CACHE_HOME="$work/cache" GIT_ALLOW_PROTOCOL=https
            mkdir "$HOME"
        fi ;;
    *) exit 2 ;;
esac
selector=--rev=$rev
if [ "$mode" = main ]; then selector=--branch=main; fi
renderer=$(awk -F '"' '/commit:/ {print $2}' "$root/package.lock")
for variant in version builder; do
    mkdir "$work/$variant" "$work/$variant-offline"
    cd "$work/$variant"
    echo 'Package { name: "client" }' >package.blood
    blood pkg add "$url" --name=pulse "$selector"
    if [ "$variant" = builder ]; then
        blood pkg add https://github.com/cjanietz/html.blood.git --name=html_dsl --rev="$renderer"
        sample=fragment
        name="client.shared builder"
    else
        sample=basic
        name="client.pulse consumer version"
    fi
    blood pkg lock
    python3 -B "$root/tests/install_lock.py" "$url" "$rev" "$renderer"
    cp "$root/examples/$sample.blood.example" sample_tests.blood
    cp package.lock "$work/expected"
    sh "$root/tests/run-one.sh" "$name"
    cmp package.lock "$work/expected"
    cp package.blood sample_tests.blood "$work/$variant-offline/"
    mkdir "$work/$variant-offline/.blood"
    cp -R .blood/pkgs "$work/$variant-offline/.blood/"
    (
        cd "$work/$variant-offline"
        export GIT_ALLOW_PROTOCOL=file
        blood pkg lock --offline
        cmp package.lock "$work/expected"
        sh "$root/tests/run-one.sh" "$name"
        cmp package.lock "$work/expected"
        if [ "$mode" = fixture ]; then
            printf '\n' >>package.lock
            if cmp -s package.lock "$work/expected"; then exit 1; fi
            cp "$work/expected" package.lock
            blood pkg lock --offline
            cmp package.lock "$work/expected"
        fi
    )
done
echo "Full revision, renderer and offline locks passed"
