# Source from a disposable workspace. Reuse the board's guarded domain and views.
cp "$root/examples/board/query.blood.example" client/query.blood
for src in "$root"/examples/durable/*.blood.example; do
    cp "$src" "client/$(basename "$src" .example)"
done
cp "$root"/assets/pulse.js "$root"/assets/pulse.css .
cp "$root/examples/board/app.blood.example" client/app.blood
patch -s -p0 < "$root/examples/durable/board.patch"
cp "$root/examples/board/views.blood.example" client/views.blood
patch -s -p0 < "$root/examples/durable/views.patch"
