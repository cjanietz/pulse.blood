# Source from the checkout with root, work and variant set.
mkdir "$work/pulse" "$work/pulse_http" "$work/pulse_inspect" "$work/client" "$work/viewer"
cp ./*.blood "$work/pulse/"
cp http/*.blood "$work/pulse_http/"
cp inspect/*.blood "$work/pulse_inspect/"
cp tests/inspect/viewer.blood.example "$work/viewer/package.blood"
for src in examples/inspect/*.blood.example; do
    cp "$src" "$work/viewer/$(basename "$src" .example)"
done
mv "$work/viewer/viewer.blood" "$work/viewer/main.blood"
if [ "$variant" = durable ]; then
    mkdir "$work/pulse_sqlite"
    cp sqlite/*.blood "$work/pulse_sqlite/"
    sed '/^    deps: \[/r /dev/stdin' tests/storage/package.blood.example >"$work/client/package.blood" <<'EOF'
        Dep { name: "pulse_inspect", caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
EOF
    sed 's/"client"/"pulse_inspect", "client", "viewer"/' tests/storage/workspace.blood.example >"$work/workspace.blood"
    lock="$root/tests/storage/package.lock"
else
    cp tests/inspect/package.blood.example "$work/client/package.blood"
    cp tests/inspect/workspace.blood.example "$work/workspace.blood"
    lock="$root/tests/http/package.lock"
fi
cp "$lock" "$work/"
cd "$work"
pulse_graph "$lock"
pulse_replay "$lock"
