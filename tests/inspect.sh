#!/bin/sh
# Build the optional package only inside a private, disposable consumer.
set -eu
cd "$(dirname "$0")/.."
root=$PWD
umask 077
. ./tests/environment.sh
if [ "${1:-test}" = profile ]; then rm -f build/inspector/paired.json; fi
python3 -B tests/inspect/compatibility.py
work=$(mktemp -d "${TMPDIR:-/tmp}/pulse-inspect.XXXXXXXX")
pulse_scratch
variant=memory
mode=${1:-test}
if [ "$mode" = test ]; then
    sh tests/inspect.sh durable
    sh tests/inspect.sh launch
    sh tests/inspect.sh stall
fi
case "$mode" in
    durable|launch-durable|stall) variant=durable ;;
    launch) sh tests/inspect.sh launch-durable ;;
esac
case "$mode" in
    qualify|engines)
        if [ "$mode" = qualify ]; then action=inspect; else action=inspect-browsers; fi
        python3 -B tests/qualification/runner.py "$action"
        exit ;;
    profile-controls|profile-check)
        python3 -B tests/inspect/paired.py "$mode"
        exit ;;
    profile)
        export PULSE_BROWSER=chromium
        . ./tests/browser_env.sh
        "$PULSE_PY" -B tests/browser_inputs.py test
        . ./tests/inspect/profile.sh
        exit ;;
    rehearse)
        python3 -B tests/inspect/rehearse.py
        exit ;;
    privacy-browser|browser|acceptance)
        . ./tests/browser_env.sh
        "$PULSE_PY" -B tests/browser_inputs.py test
        . ./tools/inspect_build.sh
        if [ "$mode" = acceptance ]; then
            python3 -B "$root/tools/inspect_workspace.py" memory
            python3 -B "$root/tests/inspect/counts.py"
            blood build --frozen client.main -o server
            blood build --frozen viewer.main -o inspector
            "$PULSE_PY" -B "$root/tests/inspect/acceptance.py"
            exit
        fi
        build_inspected_boards
        "$PULSE_PY" -B "$root/tests/inspect/privacy.py" browser
        if [ "$mode" = browser ]; then
            "$PULSE_PY" -B "$root/tests/inspect/dashboard.py"
        fi
        exit ;;
    stall)
        . ./tools/inspect_build.sh
        mv client/server.blood saved
        mv client/operations.blood ops
        cp "$root/tests/storage/command.blood.example" client/main.blood
        blood build --frozen client.main -o command
        rm client/main.blood
        mv saved client/server.blood
        mv ops client/operations.blood
        python3 -B "$root/tests/storage/barriers.py"
        python3 -B "$root/tests/inspect/failure.py"
        build_inspected_boards
        python3 -B "$root/tests/inspect/pending.py"
        python3 -B "$root/tests/inspect/durable.py"
        exit ;;
    launch|launch-durable)
        . ./tools/inspect_build.sh
        build_inspected_boards
        python3 -B "$root/tests/inspect/launch.py" "$variant"
        python3 -B "$root/tests/inspect/isolation.py" "$variant"
        if [ "$variant" = memory ]; then
            python3 -B "$root/tests/inspect/catalog.py"
            cp "$root/tests/inspect/privacy.blood.example" client/privacy_tests.blood
            sh "$root/tests/run-one.sh" "client.closed capture"
            python3 -B "$root/tests/inspect/privacy.py"
            cp "$root/tests/inspect/access.blood.example" viewer/access_tests.blood
            sh "$root/tests/run-one.sh" "viewer.viewer access"
            mv client saved-client
            mkdir client
            cp saved-client/package.blood client
            cp "$root/tests/inspect/backpressure.blood.example" client/main.blood
            blood build --frozen client.main -o pressure
            python3 -B "$root/tests/inspect/pressure.py"
        fi
        exit ;;
esac
. ./tools/inspect_workspace.sh
if [ "$variant" = durable ]; then
    . "$root/tests/storage/assemble.sh"
    cp "$root/tests/inspect/feed.blood.example" client/feed_tests.blood
    sh "$root/tests/run-one.sh" "client.durable observations"
    exit
fi
cp "$root/tests/inspect/client.blood.example" client/main.blood
if [ "$mode" = test ] || [ "$mode" = rules ]; then
    cp "$root/tests/inspect/rules.blood.example" client/rules_tests.blood
    for name in "viewer rules" "render diagnostic thresholds" "transport diagnostic thresholds" \
                "loss diagnostic thresholds" "diagnostic evidence" "diagnostic gaps"; do
        sh "$root/tests/run-one.sh" "client.$name"
    done
    if [ "$mode" = rules ]; then exit; fi
fi
if [ "${1:-test}" = test ] || [ "$1" = delivery ]; then
    cp "$root/tests/inspect/membership.blood.example" client/membership_tests.blood
    cp "$root/tests/inspect/delivery.blood.example" client/delivery_tests.blood
    sh "$root/tests/run-one.sh" "client.transport evidence"
    sh "$root/tests/run-one.sh" "client.encoded rejection"
    if [ "${1:-test}" = delivery ]; then exit; fi
fi
if [ "${1:-test}" = test ] || [ "$1" = actions ] || [ "$1" = render ]; then
    mv client/main.blood saved-client
    for src in "$root"/examples/board/*.blood.example; do
        cp "$src" "client/$(basename "$src" .example)"
    done
    cp "$root/tests/inspect/actions.blood.example" client/actions_tests.blood
    python3 -B "$root/tools/inspect_workspace.py" timing
    cp "$root/tests/inspect/render.blood.example" client/render_tests.blood
    sh "$root/tests/run-one.sh" "client.measured board"
    if [ "${1:-test}" = render ]; then exit; fi
    sh "$root/tests/run-one.sh" "client.board decisions"
    if [ "${1:-test}" = actions ]; then exit; fi
    rm client/app.blood client/query.blood client/server.blood client/views.blood client/actions_tests.blood client/render_tests.blood client/timed.blood
    mv saved-client client/main.blood
fi
if [ "${1:-test}" = test ] || [ "$1" = attribution ] || [ "$1" = hub ] || [ "$1" = audience ]; then
    cp "$root/tests/inspect/membership.blood.example" client/membership_tests.blood
    if [ "${1:-test}" = audience ]; then
        cp "$root/tests/inspect/audience.blood.example" client/audience_tests.blood
        sh "$root/tests/run-one.sh" "client.independent audience"
        exit
    fi
    cp "$root/tests/inspect/causes.blood.example" client/causes_tests.blood
    sh "$root/tests/run-one.sh" "client.merged reasons"
    sh "$root/tests/run-one.sh" "client.observed lifetime"
    if [ "${1:-test}" = hub ]; then exit; fi
    sh "$root/tests/run-one.sh" "client.observed membership"
    sh "$root/tests/run-one.sh" "client.observed scheduling"
    cp "$root/tests/inspect/audience.blood.example" client/audience_tests.blood
    cp "$root/tests/http/stream.blood.example" client/stream_tests.blood
    sh "$root/tests/run-one.sh" "client.independent audience"
    sh "$root/tests/run-one.sh" "client.indexed audience"
    (cd "$root" && . ./tests/environment.sh && sh tests/run-one.sh "pulse.indexed overflow")
    if [ "${1:-test}" = attribution ]; then exit; fi
fi
cp "$root/tests/inspect/timing.blood.example" client/timing_tests.blood
cp "$root/tests/inspect/codec.blood.example" client/codec_tests.blood
if [ "${1:-test}" = test ] || [ "$1" = capture ]; then
    (cd "$root"
     . ./tests/core.sh
     cp "$root/tests/inspect/ordinary.blood.example" client/ordinary_tests.blood
     sh "$root/tests/run-one.sh" "client.zero grant observer off")
fi
if [ "${1:-test}" = test ] || [ "$1" = capture ] || [ "$1" = checkpoint ]; then
    cp "$root/tests/inspect/checkpoint.blood.example" client/checkpoint_tests.blood
    sh "$root/tests/run-one.sh" "client.checkpoint boundary"
    sh "$root/tests/run-one.sh" "client.loss while idle"
    if [ "${1:-test}" = checkpoint ]; then exit; fi
    sh "$root/tests/run-one.sh" "client.inspection wire"
    cp "$root/tests/inspect/aliases.blood.example" client/aliases_tests.blood
    sh "$root/tests/run-one.sh" "client.temporary references"
    cp "$root/tests/inspect/bounds.blood.example" client/bounds_tests.blood
    sh "$root/tests/run-one.sh" "client.capture bounds"
    sh "$root/tests/run-one.sh" "client.capture projection"
    if [ "${1:-test}" = capture ]; then exit; fi
fi
if [ "${1:-test}" = test ] || [ "$1" = timing ]; then
    sh "$root/tests/run-one.sh" "client.timed region"
    cat >client/invalid_tests.blood <<'BLOOD'
namespace client
fn escape(mut b: pulse.Batch<u64>) needs { std.sys.Clock } {
    let stored = { mut v: pulse.View<u64> => v.watch(8) }
    let _elapsed = pulse_inspect.timed_region(mut b, 1, 100, stored)
}
BLOOD
    if blood check --frozen --no-color >diagnostics 2>&1; then echo 'Accepted an escaping callback'; exit 1; fi
    grep -Eq 'unsupported closure:.*client/invalid_tests.blood' diagnostics || { cat diagnostics; exit 1; }
    rm client/invalid_tests.blood
    (cd "$root" && sh tests/consumer.sh)
    if [ "${1:-test}" = timing ]; then exit; fi
fi
if [ "${1:-test}" = test ] || [ "$1" = socket ]; then
    for src in "$root"/examples/board/*.blood.example; do
        cp "$src" "client/$(basename "$src" .example)"
    done
    mv client/main.blood saved-client
    cp "$root/tests/inspect/socket.blood.example" client/socket.blood
    sed -e 's/needs { std.sys.Net, std.sys.Poll/needs { std.sys.Process, std.sys.Net, std.sys.Poll/' \
        -e '/^pub fn main()/a\
    exercise_socket()?
' client/server.blood >checked
    mv checked client/server.blood
    cp "$root"/assets/pulse.js "$root"/assets/pulse.css .
    blood build --frozen client.main -o server
    python3 -B "$root/tests/inspect/socket_probe.py"
    if [ "${1:-test}" = socket ]; then exit; fi
    rm client/app.blood client/query.blood client/server.blood client/views.blood client/socket.blood
    mv saved-client client/main.blood
fi
case "${1:-test}" in
    workspace|test)
        blood build --frozen client.main -o consumer
        blood build --frozen viewer.main -o viewer_check
        ./consumer
        code=0
        ./viewer_check </dev/null || code=$?
        [ "$code" = 2 ] || { echo 'Viewer started without an authorized source' >&2; exit 1; }
        echo 'Inspector workspace passed' ;;
    *) echo 'Unknown inspection check' >&2; exit 2 ;;
esac
