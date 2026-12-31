#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. tests/core.sh
render_client
cp "$root/examples/fragment.blood.example" client/fragment_tests.blood
sh "$root/tests/run-one.sh" "client.shared builder"
for page in seat task; do
    cp "$root/tests/experiments/$page.blood.example" client/probe_tests.blood
    sh "$root/tests/run-one.sh" "client.probe $page"
    sh "$root/tests/run-one.sh" "client.probe $page" --release
done
reject() {
    printf 'namespace client\ntest "invalid" {\n%s\n}\n' "$2" >client/bad_tests.blood
    if blood test --frozen -k 'invalid' --no-color >log 2>&1; then echo "Unexpected acceptance of $1"; exit 1; fi
    grep -E "(rejected|unsupported) $1:.*client/bad_tests.blood" log || { cat log; exit 1; }
}
reject closure 'let body = { mut child: html_dsl.Builder => child.text("stored") }
let _ = pulse.fragment(100, body)'
reject type_mismatch 'let m = Model {}
let _ = update(mut m, Topic.Board, "x")'
reject use_after_move 'let .Ok(card) = pulse.fragment(32) { h => h.p("a") } else { return }
let _ = card.take()
let _ = card.read()'
