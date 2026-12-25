"""Insert probes in disposable application copies only."""
from pathlib import Path
import sys


def inject(file, anchor, code):
    path = Path("client", file+".blood")
    text = path.read_text()
    assert text.count(anchor) == 1
    path.write_text(text.replace(anchor, code.replace("@", anchor)))


clock = '''
        let armed: Option<str> = try std.sys.Fs.read_text("arm")
        if armed is .Some(_) {
            let deadline = std.sys.Clock.now()+500000000
            let _ready = try std.sys.Fs.write("armed",std.bytes.of_str("1"))
            let last = ""
            while std.sys.Clock.now() < deadline {
                let probe: Option<str> = try std.sys.Fs.read_text("probe")
                if probe is .Some(token) && token != last {
                    if token == "stop" { break }
                    let t = std.sys.Clock.now()
                    let _probe = try std.sys.Fs.write("stamp",std.bytes.of_str("${token} ${t}"))
                    last = token.clone()
                }
            }
        }
'''
if sys.argv[1] == "memory":
    inject("server", "reactor.dispatch_stream_sockets(transport, mut s, now)?", '''
        let prev = s.models[0].version
        @
        let tick = std.sys.Clock.now()
        if s.models[0].version != prev {
            let version = s.models[0].version
            let _mark = try std.sys.Fs.write("commit",std.bytes.of_str("${version} ${tick}"))
        }
        '''+clock)
else:
    inject("server", "observe(mut host.app,r)", "@"+clock)
    inject("server","let now = clock.now()","""@
                let wake = if wait > 1000 { 1000u64 } else { wait }
                if now.ms > start + wake {
                    let late = now.ms-start-wake
                    let _late = try std.sys.Fs.write("late",std.bytes.of_str("${late}"))
                }""")
    inject("store", "let result = execute(cmd)", '''@
        let tick = std.sys.Clock.now()
        let version = cmd.input.version ?? 0
        let _mark = try std.sys.Fs.write("commit",std.bytes.of_str("${version} ${tick}"))''')
    inject("operations","let elapsed = std.sys.Clock.now()-start",'''@
        let _render = try std.sys.Fs.write("render",std.bytes.of_str("${elapsed}"))''')
