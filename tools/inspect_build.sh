# Source from the checkout with root, work and variant set.
. "$root/tools/inspect_workspace.sh"
cp "$root"/examples/inspect/inspector.css "$root"/examples/inspect/inspector.js "$root"/examples/inspect/model.js .
if [ "$variant" = durable ]; then
    . "$root/tests/storage/assemble.sh"
else
    for src in "$root"/examples/board/*.blood.example; do
        cp "$src" "client/$(basename "$src" .example)"
    done
    cp "$root"/assets/pulse.js "$root"/assets/pulse.css .
fi
build_inspected_boards() {
    python3 -B "$root/tools/inspect_workspace.py" "$variant"
    blood build --frozen "$@" client.main -o server
    blood build --frozen "$@" viewer.main -o inspector
}
