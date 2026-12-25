#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
root=$PWD
case "${1:-}" in
    live|cluster|production|load|performance) .tools/browser/bin/python -B tests/browser_inputs.py test ;;
    build|serve|test|policy|reader|worker|schema|faults|lock|grants|fetch|all) ;;
    *) echo "Select a storage suite" >&2; exit 2 ;;
esac
if [ "${1:-}" = all ]; then
    exec python3 -B tests/storage/suite.py storage
fi
umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
trap 'exit 1' HUP INT TERM
mkdir "$work/pulse" "$work/pulse_http" "$work/pulse_sqlite" "$work/client"
cp ./*.blood "$work/pulse/"
cp http/*.blood "$work/pulse_http/"
cp sqlite/*.blood "$work/pulse_sqlite/"
cp tests/storage/package.blood.example "$work/client/package.blood"
cp tests/storage/workspace.blood.example "$work/workspace.blood"
lock=$root/tests/storage/package.lock
cd "$work"
if [ "$1" = lock ]; then
    blood pkg lock --offline
    cp package.lock "$lock"
    exit
fi
cp "$lock" .
if [ "$1" = fetch ]; then
    blood pkg fetch
    cmp package.lock "$lock"
    exit
fi
export GIT_ALLOW_PROTOCOL=file BLOOD_NO_VERDICT_CACHE=1
blood pkg fetch --offline
blood pkg lock --offline
cmp package.lock "$lock"
if [ "$1" = grants ]; then
    sed 's/\.Fs, //' "$root/sqlite/package.blood" >pulse_sqlite/package.blood
    if blood pkg lock --offline >log 2>&1; then exit 1; fi
    grep 'capability Fs' log || { cat log; exit 1; }
    exit
fi
case "$1" in
    live|serve|build|cluster|production|load|performance)
        . "$root/tests/storage/assemble.sh"
        if [ "$1" = performance ]; then
            set -- durable
            . "$root/tests/qualification/measure.sh"
            exit
        fi
        if [ "$1" = load ]; then
            blood build --release client.main -o "$work/server"
            "$root/.tools/browser/bin/python" -B "$root/tests/qualification/load.py"
            exit
        fi
        if [ "$1" = cluster ] || [ "$1" = production ]; then
            mv client/server.blood saved
            mv client/operations.blood ops
            cp "$root/tests/storage/command.blood.example" client/main.blood
            blood build client.main -o "$work/command"
            rm client/main.blood
            mv saved client/server.blood
            mv ops client/operations.blood
            python3 -B "$root/tests/storage/barriers.py"
            blood build client.main -o "$work/server"
            "$root/.tools/browser/bin/python" -B "$root/tests/storage/$1.py"
            exit
        fi
        if [ "$1" = live ]; then
            sed 's/batch.region(2, 16384)/batch.region(2, if query.q == "Los" \&\& board.version == 6 { 1u64 } else { 16384u64 })/' client/views.blood >views
            mv views client/views.blood
        fi
        blood build client.main -o "$work/server"
        if [ "$1" = serve ] || [ "$1" = build ]; then
            case "${PULSE_DIR:-}" in /*) ;; *) echo 'Set PULSE_DIR to an absolute private directory' >&2; exit 2 ;; esac
            mkdir -p "$PULSE_DIR"
            cp server pulse.js pulse.css "$PULSE_DIR/"
            if [ "$1" = build ]; then exit; fi
            cd "$PULSE_DIR"
        fi
        "$root/.tools/browser/bin/python" -B "$root/tests/storage/journeys.py" "$1"
        exit ;;
esac
if [ "$1" = policy ]; then
    cp "$root/tests/storage/policy.blood.example" client/policy.blood
    sh "$root/tests/run-one.sh" "client.sessions"
    sh "$root/tests/run-one.sh" "client.operations"
    exit
fi
if [ "$1" = reader ]; then
    cp "$root/tests/storage/reader.blood.example" client/reader.blood
    sh "$root/tests/run-one.sh" "client.reconciliation"
    exit
fi
if [ "$1" = faults ]; then
    . "$root/tests/storage/assemble.sh"
    rm -f client/server.blood client/operations.blood client/main.blood
    cp "$root/tests/storage/command.blood.example" client/main.blood
    python3 -B "$root/tests/storage/instrument.py"
    blood build client.main -o "$work/command"
    python3 -B "$root/tests/storage/faults.py"
    exit
fi
if [ "$1" = worker ]; then
    cp "$root/tests/storage/worker.blood.example" client/main.blood
    blood build client.main -o "$work/server"
    python3 -B "$root/tests/storage/worker.py"
    exit
fi
if [ "$1" = schema ]; then
    cp "$root/tests/storage/open.blood.example" client/main.blood
    blood build client.main -o "$work/open"
    python3 -B "$root/tests/storage/schema.py"
    exit
fi
cp "$root/tests/storage/client.blood.example" client/store_tests.blood
shift
sh "$root/tests/run-one.sh" "client.storage" "$@"
sh "$root/tests/run-one.sh" "client.transactions" "$@"
sh "$root/tests/run-one.sh" "client.operation guards" "$@"
