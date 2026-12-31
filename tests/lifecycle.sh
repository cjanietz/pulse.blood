#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
. tests/core.sh
for page in seat tasks; do
    cp "$root/examples/$page.blood.example" client/live_tests.blood
    sh "$root/tests/run-one.sh" "client.$page lifecycle" "$@"
done
reject() {
    printf 'namespace client\n@derive(Copy, Eq)\nenum Foreign { Other }\ntest "foreign" {\n%s\n}\n' "$1" >client/wrong_tests.blood
    if blood test --frozen -k 'foreign' --no-color >log 2>&1; then echo 'Accepted foreign type'; exit 1; fi
    grep -Eq 'rejected type_mismatch:.*client/wrong_tests.blood' log || { cat log; exit 1; }
}
reject 'let _ = change(Board {}, Foreign.Other, pulse.Scope { session: 1, principal: 1, tenant: 1, route: 1, build: 1 })'
reject 'let _invalid: pulse.Decision<Board,Topic> = .Commit { model: Board {}, topics: [Foreign.Other] }'
cp "$root/examples/topics.blood.example" client/live_tests.blood
rm client/wrong_tests.blood
sh "$root/tests/run-one.sh" "client.typed resources" "$@"
sh "$root/tests/run-one.sh" "client.background publisher" "$@"
reject 'let k = pulse.interest(viewer(1, 1), Resource.Board(7))
    let _ = k.matches(viewer(1, 1), Foreign.Other)'
rm client/wrong_tests.blood
cp "$root/examples/editor.blood.example" client/live_tests.blood
sh "$root/tests/run-one.sh" "client.private editors" "$@"
