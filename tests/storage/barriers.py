"""Inject deterministic crash and snapshot boundaries into the exported test host only."""
from pathlib import Path
p = Path("client/store.blood")
s = p.read_text()
needle = "        let result = execute(cmd)"
assert s.count(needle) == 1
p.write_text(s.replace(needle, needle + '''
        if cmd.input.fields.len() == 1 && cmd.input.fields[0].value == "Cut" {
            let _marker = try std.sys.Fs.write("committed",std.bytes.of_str("1"))
            while true { let _tick = std.sys.Clock.now() }
        }'''))
p = Path("client/server.blood")
s = p.read_text()
needle = "    s.users = move users"
assert s.count(needle) == 1
p.write_text(s.replace(needle, '''
    let pause: Option<str> = try std.sys.Fs.read_text("pause-gap")
    if gap && pause is .Some(_) {
        let _marker = try std.sys.Fs.write("reading",std.bytes.of_str("1"))
        while pause is .Some(_) { pause = try std.sys.Fs.read_text("pause-gap") }
    }
''' + needle))

p = Path("client/operations.blood")
s = p.read_text()
needle = "        for event in events {"
assert s.count(needle) == 1
p.write_text(s.replace(needle, '''
        let wait: Option<str> = try std.sys.Fs.read_text("pause-handoff")
        if wait is .Some(_) {
            let _marker = try std.sys.Fs.write("candidate",std.bytes.of_str("1"))
            while wait is .Some(_) { wait = try std.sys.Fs.read_text("pause-handoff") }
        }
''' + needle))
p = Path("client/store.blood")
s = p.read_text()
needle = "        let result = execute(cmd)"
assert s.count(needle) == 1
p.write_text(s.replace(needle, '''
        let wait: Option<str> = try std.sys.Fs.read_text("pause-worker")
        if wait is .Some(_) {
            let _marker = try std.sys.Fs.write("admitted",std.bytes.of_str("1"))
            while wait is .Some(_) { wait = try std.sys.Fs.read_text("pause-worker") }
        }
''' + needle))

# A one-byte region forces the actual publication failure path after a commit.
p = Path("client/views.blood")
s = p.read_text()
needle = "batch.region(2, 16384)"
assert s.count(needle) == 1
p.write_text(s.replace(needle, 'batch.region(2, if query.q == "PULSE_PRIVATE_fail" && board.version > 0 { 1u64 } else { 16384u64 })'))

# Simulate a rolling change in the application's declared build.
p = Path("client/server.blood")
s = p.read_text()
needle = "    let boards: Vec<Board> = []"
assert s.count(needle) == 1
p.write_text(s.replace(needle, '''
    let incompatible: Option<str> = try std.sys.Fs.read_text("next-build")
    if incompatible is .Some(_) {
        for i in 0..users.len() { users[i].who.build = 2 }
    }
''' + needle))
