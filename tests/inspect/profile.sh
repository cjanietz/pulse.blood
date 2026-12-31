# Sourced by tests/inspect.sh. Build all binaries before taking any samples.
scratch=$work
if [ -n "${PULSE_INSPECT_CONTROL:-}" ]; then
    control=$(cd "$PULSE_INSPECT_CONTROL" && pwd)
else
    revision=$(python3 -B -c 'import json; print(json.load(open("tests/inspect/control.json"))["commit"])')
    control=$scratch/source
    mkdir "$control"
    git archive "$revision" >"$scratch/control.tar" || {
        echo 'Inconclusive. Supply the pre-change export in PULSE_INSPECT_CONTROL.' >&2
        exit 1
    }
    tar -xf "$scratch/control.tar" -C "$control"
fi
python3 -B tests/inspect/paired.py prepare "$control" "$scratch/adjusted"
control=$scratch/adjusted
python3 -B tests/inspect/paired.py inputs "$control" >"$scratch/source.txt"

for variant in memory durable; do
    work=$scratch/$variant
    mkdir "$work" "$work/plain"
    (
        root=$control
        cd "$work/plain"
        mkdir pulse pulse_http client
        cp "$root"/*.blood pulse/
        cp "$root"/http/*.blood pulse_http/
        if [ "$variant" = durable ]; then
            suite=storage
            mkdir pulse_sqlite
            cp "$root"/sqlite/*.blood pulse_sqlite/
            . "$root/tests/storage/assemble.sh"
        else
            suite=http
            for src in "$root"/examples/board/*.blood.example; do
                cp "$src" "client/$(basename "$src" .example)"
            done
        fi
        inputs=$root/tests/$suite
        cp "$inputs/package.blood.example" client/package.blood
        cp "$inputs/workspace.blood.example" workspace.blood
        cp "$inputs/package.lock" .
        pulse_graph "$inputs/package.lock"
        pulse_replay "$inputs/package.lock"
        blood build --frozen --release client.main -o "$work/control"
    )
    (
        . "$root/tools/inspect_build.sh"
        build_inspected_boards --release
    )
done
"$PULSE_PY" -B tests/inspect/measure_pair.py "$scratch"
python3 -B tests/inspect/paired.py profile-check
