#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. ./tests/environment.sh
. ./tests/browser_env.sh
root=$PWD
work=$(mktemp -d "${TMPDIR:-/tmp}/pulse-http.XXXXXXXX")
pulse_scratch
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
pulse_graph "$lock"
cd "$work"
case "${1:-test}" in
    fetch)
        cp "$lock" .
        pulse_fetch
        pulse_replay "$lock"
        exit ;;
    lock|replay|test|reference|migration|serve|live|native|browser|build|board-*) ;;
    *) exit 2 ;;
esac
cp "$lock" .
pulse_replay "$lock"
case "${1:-test}" in lock|replay) exit ;; esac
if [ "${1:-test}" = reference ]; then
    blood check --frozen
    python3 -B "$root/tools/api_reference.py" pulse_http "$2"
    exit
fi
if [ "${1:-test}" != test ]; then
    example=live
    case "$1" in board-*) example=board ;; esac
    for src in "$root"/examples/"$example"/*.blood.example; do
        cp "$src" "client/$(basename "$src" .example)"
    done
    cp "$root"/assets/pulse.js "$root"/assets/pulse.css .
    case "$1" in
        board-guide*) python3 -B "$root/tools/archive_guide.py" ;;
        board-archive*) patch -s -p0 < "$root/examples/board/archive.patch" ;;
    esac
    if [ "$1" = board-performance ]; then
        set -- memory
        . "$root/tests/qualification/measure.sh"
        exit
    fi
    blood build --frozen client.main -o "$work/server"
    case "$1" in
        build|board-build) exit ;;
        board-guide-test|board-archive-test) "$PULSE_PY" -B "$root/tests/http/archive.py" & ;;
        board-guide|board-archive|board-serve) ./server & ;;
        board-native) python3 -B "$root/tests/http/board.py" & ;;
        board-traces) "$PULSE_PY" -B "$root/tests/http/traces.py" & ;;
        board-test) "$PULSE_PY" -B "$root/tests/http/board_browser.py" & ;;
        board-*) exit 2 ;;
        serve) ./server & ;;
        native) python3 -B "$root/tests/http/native.py" & ;;
        live) python3 -B "$root/tests/http/live.py" & ;;
        migration) "$PULSE_PY" -B "$root/tests/http/migration.py" & ;;
        browser) "$PULSE_PY" -B "$root/tests/browser.py" & ;;
    esac
    child=$!
    trap 'kill "$child" 2>/dev/null || true; wait "$child" || true; exit 1' HUP INT TERM
    wait "$child"
    exit
fi
python3 "$root/tests/http/fixtures.py" >client/wire_tests.blood
cp "$root/tests/http/stream.blood.example" client/stream_tests.blood
for name in "indexed producer" "indexed recovery" "indexed audience" "indexed commits" "indexed teardown" "typed hub" "wire fixtures" "stream budgets" "attachment lifecycle"; do
    sh "$root/tests/run-one.sh" "client.$name"
done
sh "$root/tests/run-one.sh" "client.http response"
sh "$root/tests/run-one.sh" "client.http response" --release
sh "$root/tests/run-one.sh" "client.request boundaries"
sh "$root/tests/run-one.sh" "client.policy"
sh "$root/tests/run-one.sh" "client.failure recovery"
refuse() {
    label=$1
    pattern=$2
    shift 2
    if "$@" >log 2>&1; then echo "Unexpected acceptance of $label"; exit 1; fi
    grep -Eq "$pattern" log || { cat log; exit 1; }
    echo "$label rejected"
}
cat >client/reject_tests.blood <<'BLOOD'
namespace client
test "raw response" { let _ = pulse_http.response(200, "<p>raw</p>") }
BLOOD
refuse raw-response 'type_mismatch:.*client/reject_tests.blood' blood test --frozen --exact -k 'client.raw response' --no-color
cat >client/reject_tests.blood <<'BLOOD'
namespace client
test "used response" {
    let .Ok(page) = pulse.fragment(100) { h => h.p(asset) } else { return }
    let _ = pulse_http.response(200, move page)
    let _ = page.read()
}
BLOOD
refuse moved-page 'use_after_move:.*client/reject_tests.blood' blood test --frozen --exact -k 'client.used response' --no-color
rm client/reject_tests.blood
for edge in http pulse_http; do
    sed "/name: \"$edge\"/s/\.Clock, //" "$root/tests/http/package.blood.example" >client/package.blood
    refuse "$edge" "$edge.*(capability .?Clock)" blood test --frozen --no-color
done
cp "$root/tests/http/package.blood.example" client/package.blood
sed '/name: "http"/s/\.Clock, //' "$root/http/package.blood" >pulse_http/package.blood
refuse adapter "http.*capability .?Clock" blood test --frozen --no-color
cp "$root/http/package.blood" pulse_http/package.blood
for edge in schedule tls tls.io; do
    sed "/\"$edge\"/d" "$root/tests/http/workspace.blood.example" >workspace.blood
    refuse "$edge" "http -> $edge.*caps:" blood pkg lock --offline
done
