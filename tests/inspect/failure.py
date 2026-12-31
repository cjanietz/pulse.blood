"""Pause the disposable application at the real post-commit frame failure."""
from pathlib import Path

p = Path("client/operations.blood")
source = p.read_text()
anchor = "            s.metrics.record(.Failed)"
assert source.count(anchor) == 1
p.write_text(source.replace(anchor, anchor + """
            let held: Option<str> = try std.sys.Fs.read_text("pause-failure")
            if held is .Some(_) {
                let _signal = try std.sys.Fs.write("frame-failed",std.bytes.of_str("1"))
                while held is .Some(_) { held = try std.sys.Fs.read_text("pause-failure") }
            }"""))
