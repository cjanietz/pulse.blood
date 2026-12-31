#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. tests/core.sh
render_client
for page in seat tasks; do
    cp "$root/examples/$page.blood.example" client/live_tests.blood
    cp "$root/examples/$page-view.blood.example" client/view_tests.blood
    sh "$root/tests/run-one.sh" "client.$page markup" "$@"
done
cat >client/nested_tests.blood <<'TEST'
namespace client
test "nested region" {
    let p = pulse.Pages.new(1, 10, 5)
    let a = pulse.Scope { session: 1, principal: 1, tenant: 1, route: 1, build: 1 }
    let .Ok(m) = p.mount(1, a, true, 0) { _ => } else { return }
    let b = pulse.screen<u64>(m).begin()
    b.region(1, 500) { v => v.region(2, 100) { _ => } }
}
TEST
if blood test --frozen -k 'nested region' --no-color >log 2>&1; then exit 1; fi
grep -q "rejected dot_call: region .*client/nested_tests.blood" log || { cat log; exit 1; }
