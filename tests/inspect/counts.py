"""Count actual region body entries independently in the disposable board."""
from pathlib import Path
import re

source = Path("client/timed.blood")
text = source.read_text()
assert text.count("needs { std.sys.Clock }") == 2
text = text.replace("needs { std.sys.Clock }", "needs { std.sys.Clock, std.sys.Fs }")
text, bodies = re.subn(r"(pulse_inspect[.]measure\(mut times, mut batch, ([1-6]), [0-9]+\) \{ v =>)",
                       r'\1 count_body("\2");', text)
assert bodies == 6
# One byte per entered body. No app strings, identifiers or timing facts.
source.write_text(text + """
fn count_body(key: str) needs { std.sys.Fs } {
    let calls = std.sys.Fs.read_text("counts") ?? ""
    let _out = try std.sys.Fs.write("counts", std.bytes.of_str("${calls}${key}"))
}
""")

# The disabled and post-disconnect loops use the ordinary view callback.
# Run the same instrumented bodies there, discarding the timing result, so
# the independent count also covers every unobserved refresh.
server = Path("client/server.blood")
program = server.read_text()
call = "view(mut b, ctx, models[slot(ctx.scope)])"
program, calls = re.subn(r"(?m)^( +)"+re.escape(call), r"\1let _probe = timed_"+call, program)
assert calls == 2
server.write_text(program)
