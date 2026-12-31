#!/bin/sh
# Each origin and selector prepares its own store. Only public probes use HTTPS.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
. ./tests/environment.sh
work=$(mktemp -d)
pulse_scratch
mode=${1:-fixture}
protocol=file
renderer=$(awk -F '"' '/commit:/ {print $2}' package.lock)
case "$mode" in
    fixture)
        mkdir "$work/source"
        cp ./*.blood package.lock "$work/source/"
        cp -R http "$work/source/"
        git -C "$work/source" init -q -b main
        git -C "$work/source" add .
        git -C "$work/source" -c user.email=fixture@example.invalid -c user.name=Fixture \
            -c commit.gpgsign=false commit -qm fixture
        rev=$(git -C "$work/source" rev-parse HEAD)
        url="file://$work/source" ;;
    candidate|sha|main)
        rev=${2:?Supply the reviewed full commit}
        test "$rev" = "$(git rev-parse HEAD)" || { echo "Revision mismatch" >&2; exit 1; }
        test -z "$(git status --porcelain --untracked-files=all)" || { echo "Dirty candidate" >&2; exit 1; }
        url="file://$root"
        if [ "$mode" != candidate ]; then
            test "${PULSE_OFFLINE:-0}" != 1 || { echo 'Public preparation disabled' >&2; exit 1; }
            url=https://github.com/cjanietz/pulse.blood.git
            protocol=https
            export HOME="$work/home" XDG_CACHE_HOME="$work/cache"
            mkdir "$HOME"
        fi ;;
    *) exit 2 ;;
esac

check_branch() {
    remote=$(GIT_ALLOW_PROTOCOL=$protocol git ls-remote --exit-code "$url" refs/heads/main) || return 1
    test "$remote" = "$(printf '%s\trefs/heads/main' "$1")"
}

prepare() (
    pulse_acquire "$protocol"
    blood pkg add "$url" --name=pulse "$selector"
    if [ "$variant" = builder ]; then
        blood pkg add https://github.com/cjanietz/html.blood.git --name=html_dsl --rev="$renderer"
    fi
    blood pkg lock
    cp package.lock "$work/expected"
    blood pkg fetch
    cmp package.lock "$work/expected"
)

# Exercise the real compiler child with the opposite ambient setting. Both
# refusal targets are local, even if a transport restriction regresses.
reject_transport() (
    allowed=$1
    denied=$2
    mkdir "$work/refuse-$allowed"
    cd "$work/refuse-$allowed"
    echo 'Package { name: "client" }' >package.blood
    export LC_ALL=C BLOOD_GIT="$pulse_git_program" PULSE_GIT_PROTOCOL="$allowed"
    export BLOOD_PKG_CACHE="$pulse_build/refuse-$allowed" GIT_ALLOW_PROTOCOL="$denied"
    unset BLOOD_OFFLINE
    if blood pkg add "$3" --name=pulse --rev="$rev" >log 2>&1; then
        echo "Unexpected access over $denied" >&2
        exit 1
    fi
    grep -Fq "transport '$denied' not allowed" log || { echo "Missing $denied refusal" >&2; exit 1; }
    test ! -f package.lock
)

# Local Git needs the already verified transitive HTTPS dependency. Copy its
# entire cache including receipts, then allow only the local file transport.
core=$BLOOD_PKG_CACHE
if [ "$mode" = fixture ]; then
    check_branch "$rev"
    reject_transport file https https://127.0.0.1:1/pulse-test.git
    reject_transport https file "$url"
    echo "Git transport refusals passed"
    if check_branch 0000000000000000000000000000000000000000; then exit 1; fi
    (
        mkdir "$work/nested"
        cd "$work/nested"
        echo 'Package { name: "client" }' >package.blood
        export BLOOD_PKG_CACHE="$pulse_build/nested"
        cp -R "$core" "$BLOOD_PKG_CACHE"
        pulse_acquire file
        if blood pkg add "$url" --path=http --name=pulse_http --rev="$rev" >log 2>&1; then
            echo "Unexpected nested file dependency" >&2
            exit 1
        fi
        grep -q "transitive dependency 'pulse' of 'pulse_http'.*only direct root dependencies" log
        echo "Nested file dependency refused"
    )
fi

selector=--rev=$rev
if [ "$mode" = main ]; then selector=--branch=main; fi
for variant in version builder; do
    mkdir "$work/$variant" "$work/$variant-offline"
    cd "$work/$variant"
    export BLOOD_PKG_CACHE="$pulse_build/$variant"
    if [ "$protocol" = file ]; then cp -R "$core" "$BLOOD_PKG_CACHE"; fi
    echo 'Package { name: "client" }' >package.blood
    if [ "$mode" = main ]; then check_branch "$rev"; fi
    prepare
    if [ "$mode" = main ]; then check_branch "$rev"; fi
    digest=$(python3 -B "$root/tests/install_lock.py" "$url" "$rev" "$mode")
    if [ "$variant" = builder ]; then
        test "$digest" = "$pulse_hash"
        cmp "$work/version/package.lock" package.lock
        sample=fragment
        name="client.shared builder"
    else
        pulse_hash=$digest
        sample=basic
        name="client.pulse consumer version"
    fi
    cp "$root/examples/$sample.blood.example" sample_tests.blood
    sh "$root/tests/run-one.sh" "$name"
    cmp package.lock "$work/expected"
    cp package.blood package.lock sample_tests.blood "$work/$variant-offline/"
    (
        cd "$work/$variant-offline"
        pulse_replay "$work/expected"
        sh "$root/tests/run-one.sh" "$name"
        cmp package.lock "$work/expected"
        if [ "$mode" = fixture ]; then
            printf '\n' >>package.lock
            if pulse_replay "$work/expected" >/dev/null 2>&1; then exit 1; fi
            cp "$work/expected" package.lock
            pulse_replay "$work/expected"
            if BLOOD_PKG_CACHE="$pulse_build/empty" blood pkg lock --offline >log 2>&1; then exit 1; fi
            grep -q 'unavailable offline' log
            cmp package.lock "$work/expected"
        fi
    )
done
echo "Full revision, renderer and offline locks passed"
