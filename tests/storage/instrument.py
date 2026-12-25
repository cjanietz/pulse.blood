"""Install transaction barriers only in the disposable fault client."""
from pathlib import Path
src = Path("pulse_sqlite/transaction.blood")
s = src.read_text()
# Prove this connection sees the competing writer before letting the parent
# commit its revocation. Keep the actual authorization and write path intact.
begin = '    if (try db.exec("BEGIN IMMEDIATE"))'
assert s.count(begin) == 1
s = s.replace(begin, '''    if w.token == "queue" {
        let .Err(.Busy) = try db.exec("BEGIN IMMEDIATE") else {
            return .{ result: .Err(.Failure) }
        }
        let _signal = try std.sys.Fs.write("queue.ready",std.bytes.of_str("1"))
        let waiting: Option<str> = try std.sys.Fs.read_text("queue.ready")
        while waiting is .Some(_) {
            waiting = try std.sys.Fs.read_text("queue.ready")
        }
    }
''' + begin)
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
