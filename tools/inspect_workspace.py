"""Assemble the optional development entry points in a disposable workspace."""
from pathlib import Path
import sys
from textwrap import indent


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Inspector fixture changed near {before.splitlines()[0]}")
    return text.replace(before, after)


def timed_view():
    # Keep one source for the board and its durable variant. Add a clock
    # only around the existing checked call. Native drawing stays pure.
    text = Path("client/views.blood").read_text()
    view = text[text.index("fn view("):]
    if view.count("batch.region(") not in (6, 7):
        raise ValueError("Check the board timing boundaries")
    view = replace_once(view, "fn view(", "fn render_timed(mut times: pulse_http.RenderTimes, ")
    view = replace_once(view, ") {\n    let .Ok(bindings)", ") needs { std.sys.Clock } {\n    let .Ok(bindings)")
    view = view.replace("batch.region(", "pulse_inspect.measure(mut times, mut batch, ")
    issuer = ", signer: Issuer" if "signer: Issuer" in view else ""
    extra = ", signer" if issuer else ""
    wrapper = """
fn timed_view(mut batch: pulse.Batch<Topic>, ctx: pulse_http.Context, board: Board%s) -> pulse_http.RenderTimes
    needs { std.sys.Clock } {
    let times = pulse_http.RenderTimes {}
    let start = std.sys.Clock.now()
    render_timed(mut times,mut batch,ctx,board%s)
    let end = std.sys.Clock.now()
    times.end_ns = .Some(end)
    if end >= start { times.view_ns = .Some(end-start) }
    move times
}
""" % (issuer, extra)
    Path("client/timed.blood").write_text("namespace client\n\n"+view+wrapper)


def measured_flush():
    operations = Path("client/operations.blood")
    text = operations.read_text()
    flush = text[text.index("fn flush("):text.index("fn observe(")]
    flush = replace_once(flush, "fn flush(", "fn measured_flush(")
    flush = replace_once(flush, "s.hub.frames(", "s.hub.measured_frames(")
    flush = replace_once(flush, ".version }) { b, move ctx =>", ".version },topic_label) { b, move ctx =>")
    flush = replace_once(flush, "view(mut b,ctx,", "timed_view(mut b,ctx,")
    operations.write_text(text + "\n" + flush)


def inspected_server(durable):
    """Derive both loops from the actual demos. Fail on a changed anchor."""
    server = Path("client/server.blood")
    original = server.read_text()
    if durable:
        # Blood wires the worker pool at the development entry point.
        original = replace_once(original, "std.sys.Random,std.sys.Fs }\n    fails { std.sys.IoError,std.os.Errno,std.Malformed,bsqlite.Error }",
                                "std.sys.Random,std.sys.Fs,std.tasks.Tasks }\n    fails { std.sys.IoError,std.os.Errno,std.Malformed,bsqlite.Error }")
        original = replace_once(original, "    provide { std.tasks.Tasks = std.tasks.PoolTasks } {\n", "")
        original = replace_once(original, "    }\n    let Host { jobs: sender", "    let Host { jobs: sender")
    main = original[original.index("pub fn main()"):]
    ordinary = replace_once(original, "pub fn main()", "fn ordinary()")
    main = replace_once(main, "pub fn main()", "fn inspected(channel: std.os.Fd,run: u64)")
    name = "app" if durable else "s"
    anchor = "    let raw = listener.borrow().raw_fd()"
    startup = f"""    if !{name}.hub.index.observe(run) {{ return }}
    let exporter = pulse_inspect.Exporter.new()
    {name}.hub.index.trace.begin_turn(std.sys.Clock.now())
    if !exporter.drain(channel,{name}.hub.index.trace) {{ return }}
"""
    main = replace_once(main, anchor, startup + anchor)
    if durable:
        measured_flush()
        main = replace_once(main, "let wait = host.app.reader.wait_ms(start)", """let observing = host.app.hub.index.trace.active()
                let wait = host.app.reader.wait_ms(start)
                if observing && wait > 100 { wait = 100 }""")
        main = replace_once(main, "host.app.now = now.ms", """host.app.now = now.ms
                if observing { host.app.hub.index.trace.begin_turn(std.sys.Clock.now()) }""")
        flush = "flush(mut host.app,mut r,transport,mut db)"
        main = replace_once(main, flush, f"""if observing {{ measured_{flush} }}
                else {{ {flush} }}""")
        main = replace_once(main, "observe(mut host.app,r)", """observe(mut host.app,r)
                if host.app.hub.index.trace.active() && !exporter.drain(channel,host.app.hub.index.trace) {
                    host.app.hub.stop_observing()
                }""")
        dispatch = "                if (try r.dispatch_stream_sockets(transport,mut host,now)) is .Err(_) { break }"
        owner = "host.app"
    else:
        main = replace_once(main, "if s.hub.index.busy()", """let observing = s.hub.index.trace.active()
        if s.hub.index.busy()""")
        main = replace_once(main, "else { reactor.wait(clock.now().ms)? }", """else if observing { reactor.wait_capped(clock.now().ms,100)? }
        else { reactor.wait(clock.now().ms)? }""")
        main = replace_once(main, "s.now = now.ms", """s.now = now.ms
        if observing { s.hub.index.trace.begin_turn(std.sys.Clock.now()) }""")
        start = main.index("s.hub.flush(")
        end = "\n        }"
        flush = main[start:main.index(end, start)+len(end)]
        measured = replace_once(flush, "s.hub.flush(", "s.hub.flush_measured(")
        measured = replace_once(measured, ".version }) { b, move ctx =>",
                                ".version }, topic_label, { => .Some(std.sys.Clock.now()) }) { b, move ctx =>")
        measured = replace_once(measured, "view(mut b,", "timed_view(mut b,")
        # Return to the ordinary view after a disconnected exporter.
        main = replace_once(main, flush, f"""if observing {{
        {indent(measured, '    ')}
            if !exporter.drain(channel,s.hub.index.trace) {{ s.hub.stop_observing() }}
        }} else {{
        {indent(flush, '    ')}
        }}""")
        dispatch = "        reactor.dispatch_stream_sockets(transport, mut s, now)?"
        owner = "s"
    prefix = dispatch[:len(dispatch) - len(dispatch.lstrip())]
    main = replace_once(main, dispatch, f"""{prefix}let start_dispatch = if observing {{ std.sys.Clock.now() }} else {{ 0u64 }}
{dispatch}
{prefix}if observing {{ {owner}.hub.command_turn(start_dispatch,std.sys.Clock.now()) }}""")
    entry = Path(__file__).with_name("inspect_entry.blood.example").read_text()
    if durable:
        entry = replace_once(entry, "std.Malformed }", "std.Malformed, bsqlite.Error }")
        for call in ("ordinary()?", "inspected(channel,run)?"):
            entry = replace_once(entry, call, "provide { std.tasks.Tasks = std.tasks.PoolTasks } { " + call + " }")
    server.write_text(ordinary + "\n" + main + "\n" + entry)


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("timing", "memory", "durable"):
        raise SystemExit(2)
    timed_view()
    if sys.argv[1] != "timing":
        inspected_server(sys.argv[1] == "durable")
