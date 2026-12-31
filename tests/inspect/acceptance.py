"""Check attribution against independent page, render-body and EventSource probes."""
from collections import Counter
from contextlib import ExitStack
from pathlib import Path
import signal
import sys
import traceback
from playwright.sync_api import sync_playwright
from support import board, expect, history, login, read, wait_until
from board_controls import live, save
from engine import launch, selected
from privacy import Guard
from dashboard import interrupted

METER = """
window.evidence = [];
window.EventSource = class extends EventSource {
  constructor(...args) {
    super(...args);
    for (const kind of ['snapshot','ready','ack','navigate','resync','access-lost'])
      this.addEventListener(kind, event => {
        const f = JSON.parse(event.data), bytes = text => new TextEncoder().encode(text).length;
        evidence.push([kind, Number((f.target || '').split('-')[1] || 0), f.revision || '0',
          bytes(event.data), bytes(f.html || ''), f.outcome || '']);
      });
  }
};
"""
REVISIONS = "() => Array.from({length:6}, (_, i) => document.querySelector('#pulse-'+(i+1)).dataset.revision)"
EDIT = """() => {
  const box = document.querySelector('#pulse-5 input[type=text]');
  return [box.value,box.selectionStart,box.selectionEnd,box.selectionDirection,
          box.form.elements.namedItem('version').value,document.activeElement===box];
}"""


def require(ok, label):
    if not ok:
        raise AssertionError(label)


def rows(events, kind):
    return [e for e in events if e[3] == kind]


def only(events, kind):
    items = rows(events, kind)
    require(len(items) == 1, "unique event kind " + str(kind))
    return items[0]


def verify_trace(events, audience, aliases, roots, evidence, status, mode):
    action = only(events, 7)
    sender = aliases[0] if mode == "2" else aliases[-1]
    require(action[4] == sender and action[11] == mode, "admitted page")
    require(only(events, 8)[11] == ("3" if status == 422 else "1"), "decision")
    require(only(events, 9)[11] == str(status), "observed status")
    require(all(e[8] == action[8] for e in events if e[3] in (8, 9, 10, 26, 28)), "action identity")
    private = rows(events, 26)
    publications = rows(events, 10)
    if mode == "2":
        require(only(events, 26)[4] == sender and only(events, 28)[4] == sender, "private owner")
        require([(e[4], e[8]) for e in rows(events, 17) if e[14] == "3"] == [(sender, action[8])], "ack owner")
    else:
        require(not private and not rows(events, 28), "native has no private stream")
        # A browser follows 303 with a fresh document. Its six native
        # draws have no stream and are separate from the shared refresh.
        new_page = only(events, 1)[4]
        initial = [e for e in events if e[4] == new_page]
        require(new_page not in aliases and len(rows(initial, 12)) == 6 and
                all(e[11] == "1" and e[5] == "0" for e in rows(initial, 12)), "redirect page")
        require([e[14] for e in rows(initial, 15)] == list("123456") and
                not rows(initial, 17) and not rows(initial, 5), "six native installations")
        events = [e for e in events if e[4] != new_page]
    if status == 422:
        require(not publications, "private rejection published")
    else:
        require([(p[11], p[14]) for p in publications] == [("1", "1"), ("1", "2")], "approved publishers")
        shared, task = publications
        eligible = sum(1 for keys in audience for k in keys if k in (2, 3))
        require(int(shared[12]) == eligible and task[12] == "0", "topic audience")
        require(len(rows(events, 11)) == eligible, "subscriber visits")
    expected = {(aliases[i], roots[aliases[i], key]) for i, keys in enumerate(audience) for key in keys}
    links = rows(events, 12)
    require(len(links) == len(expected) and {(e[4], e[6]) for e in links} == expected, "selected region set")
    for e in links:
        if e[6] in (roots[aliases[0], 4], roots[aliases[0], 6]):
            require(e[11] == "3" and e[8] == action[8] and e[9] == "0", "private cause")
        else:
            require(e[11] == "4" and e[7] == shared[7] and e[9] == shared[9], "board publication link")
    for kind in (13, 14, 15, 16, 17):
        actual = [e for e in rows(events, kind) if e[6] != "0"]
        require(Counter((e[4], e[6], e[10]) for e in actual) ==
                Counter((e[4], e[6], e[10]) for e in links), "attempt to handoff " + str(kind))
    for i, frames in enumerate(evidence):
        for kind, key, revision, size, html, _ in frames:
            if kind != "snapshot":
                continue
            root = roots[aliases[i], key]
            scope = [e for e in events if e[4] == aliases[i] and e[6] == root]
            installed = only(scope, 15)
            require(installed[12] == revision and int(installed[13]) == html, "checked revision and bytes")
            require(int(only(scope, 16)[12]) == size, "encoded data length")
            require(only(scope, 17)[11] in ("1", "2"), "transport result")
            require(only(scope, 14)[11] == "1", "measured live region")


def reject_wrong_link(events, *args):
    for kind, field, wrong, required in ((26, 4, args[1][1], "private owner"),
                                          (12, 9, "0", "board publication link")):
        bad = [row.copy() for row in events]
        next(e for e in bad if e[3] == kind and (kind != 12 or e[11] == "4"))[field] = wrong
        try:
            verify_trace(bad, *args)
        except AssertionError as error:
            require(str(error) == required, "incorrect rejection reason")
        else:
            raise AssertionError("incorrect link was accepted")


def counts():
    return Path("counts").read_text() if Path("counts").exists() else ""


def exercise(browser, state):
    Path("counts").unlink(missing_ok=True)
    guard = Guard()
    with board("memory", enabled=state != "off", buffer=4096 if state == "stalled" else None) as s, ExitStack() as stack:
        token = login(s) if s.inspector else None
        guard.private(*s.codes)
        if token:
            guard.private(token)
        tabs = []

        def start(path, ctx=None):
            if ctx is None:
                ctx = stack.enter_context(browser.new_context())
                ctx.add_init_script(METER)
            p = ctx.new_page()
            p.set_default_timeout(6000)
            p.goto(s.base + path)
            live(p)
            frames = p.evaluate("evidence")
            require([e[1] for e in frames if e[0] == "snapshot"] == [1,2,3,4,5,6], "initial bodies")
            tabs.append(p)
            return p

        alice = start("/boards/7")
        bob = start("/boards/7?edit=2")
        start("/boards/8")
        start("/demo/2")
        draft = guard.marker()
        editor = bob.get_by_label("Edit title")
        editor.fill(draft)
        editor.evaluate("box => box.setSelectionRange(2,7,'backward')")
        before = bob.evaluate(EDIT)
        require(before[:4] == [draft,2,7,"backward"] and before[-1], "editor initial selection")
        if state == "stalled":
            s.inspector.send_signal(signal.SIGSTOP)
        if state == "disconnected":
            s.inspector.kill()
            s.inspector.wait(3)
        trace = state == "enabled"

        def run(audience, status, submit, mode="2"):
            if trace:
                # The inspector is asynchronous. Wait for actual ready handoffs
                # before setting the comparison boundary, never for a guessed time.
                def ready():
                    events = history(s, token)
                    pages = rows(events, 1)
                    installed = {(e[4], e[14]) for e in rows(events, 15)}
                    if len(rows(events, 19)) == len(tabs) and len(pages) == len(tabs)+(mode=="1") and len(installed) == 6*len(pages):
                        return events
                baseline = wait_until(ready, "page lifetimes")
                aliases = [e[4] for e in rows(baseline, 1)]
                roots = {(e[4], int(e[14])): e[6] for e in rows(baseline, 15)}
                require(len(set(aliases)) == len(aliases) and len(roots) == len(aliases)*6, "lifetime inventory")
            previous = [p.evaluate(REVISIONS) for p in tabs]
            for p in tabs:
                p.evaluate("evidence.length=0")
            prior = len(counts())
            submit()
            for p, keys in zip(tabs, audience):
                if keys:
                    p.wait_for_function("n => evidence.filter(e=>e[0]==='snapshot').length >= n", arg=len(keys))
            if trace:
                def finished():
                    events = history(s, token)[len(baseline):]
                    need = sum(map(len, audience)) + (mode == "2")
                    if mode == "1" and len(rows(events, 15)) < need+6:
                        return None
                    return events if len(rows(events, 17)) >= need and rows(events, 9) else None
                facts = wait_until(finished, "application handoffs")
                guard.inspect(facts)
                require(read(s, token)["lost"] == "0", "normal capture loss")
            evidence = [p.evaluate("evidence") for p in tabs]
            for i, (p, frames, keys) in enumerate(zip(tabs, evidence, audience)):
                snapshots = [e[1] for e in frames if e[0] == "snapshot"]
                require(snapshots == keys, "observed SSE targets")
                ack = [e[5] for e in frames if e[0] == "ack"]
                require(ack == ([str(status)] if i == 0 and mode == "2" else []), "sender-only acknowledgement")
                actual = p.evaluate(REVISIONS)
                require([j+1 for j in range(6) if previous[i][j] != actual[j]] == keys, "installed DOM")
            require(bob.evaluate(EDIT) == before, "draft selection focus and write guard")
            require(Counter(counts()[prior:]) == Counter(str(k) for keys in audience for k in keys), "body entries")
            if trace:
                args = (audience, aliases, roots, evidence, status, mode)
                verify_trace(facts, *args)
                if status == 204:
                    reject_wrong_link(facts, *args)

        try:
            run([[2,3,6],[2,3],[],[]], 204, lambda: save(alice,"Complete"))
            require("1 of 3" in bob.locator("#pulse-3").inner_text(), "peer effect")
            for p in tabs[2:]:
                require("0 of 3" in p.locator("#pulse-3").inner_text(), "unrelated board")
            twin = start("/boards/7", alice.context)
            run([[4],[],[],[],[]], 422, lambda: save(alice,"Add",422))
            require(alice.get_by_label("New task").get_attribute("aria-invalid") == "true", "local feedback")
            require(twin.get_by_label("New task").get_attribute("aria-invalid") is None, "same session feedback")
            native = stack.enter_context(browser.new_context(java_script_enabled=False)).new_page()
            native.goto(s.base+"/boards/7")

            def native_write():
                with native.expect_response("**/action") as reply:
                    native.get_by_role("button", name="Reopen").click()
                require(reply.value.status == 303, "native redirect")
                native.wait_for_load_state()
                require("Inspector" not in native.content(), "application shell isolation")

            run([[2,3],[2,3],[],[],[2,3]], 303, native_write, "1")
            require("0 of 3" in bob.locator("#pulse-3").inner_text(), "native peer effect")
            if state == "stalled":
                s.inspector.send_signal(signal.SIGCONT)
                wait_until(lambda: len(rows(history(s, token), 9)) == 3, "stalled inspector recovery")
            require(s.server.poll() is None, "host progress")
        finally:
            if state == "stalled" and s.inspector.poll() is None:
                s.inspector.send_signal(signal.SIGCONT)
    print(selected(), "inspector", state, "concurrent board native live same-session and draft passed", flush=True)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    try:
        with sync_playwright() as pw, launch(pw) as browser:
            for mode in sys.argv[1:] or ("enabled", "off", "stalled", "disconnected"):
                exercise(browser, mode)
    except Exception as error:
        lines = [str(f.lineno) for f in traceback.extract_tb(error.__traceback__) if f.filename == __file__]
        print(selected(), "inspector acceptance failed", type(error).__name__, *lines, file=sys.stderr)
        raise SystemExit(1) from None
