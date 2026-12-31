# Called from the two disposable client builders.
blood build --frozen --release client.main -o "$work/control"
python3 -B "$root/tests/qualification/instrument.py" "$1"
blood build --frozen --release client.main -o "$work/server"
"$root/.tools/browser/bin/python" -B "$root/tests/qualification/measure.py" "$1"
