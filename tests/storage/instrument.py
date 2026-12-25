"""Install deterministic kill points only in the disposable fault client."""
from pathlib import Path
src = Path("pulse_sqlite/transaction.blood")
s = src.read_text()
needle = '    if (try db.exec("COMMIT"))'
assert s.count(needle) == 1
# A private transaction marker can only be seen by the writer. Spin at the
# chosen boundary until the supervising test sends SIGKILL.
for line, token in [(needle, "before"), ("    result.clone()", "after")]:
    assert s.count(line) == 1
    s = s.replace(line, f'''    if w.token == "{token}" {{
        let _signal = try std.sys.Fs.write("{token}.ready",std.bytes.of_str("1"))
        while true {{ let _tick = std.sys.Clock.now() }}
    }}
''' + line)
src.write_text(s)
