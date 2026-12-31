"""Foreground board updates in one driver clock with one normal dashboard reader."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import signal
import sys
import time
from time import monotonic_ns as now

from support import board
from paired import BACKENDS, OUT, PLAN, ROOT, digest
from measure import INIT, WRITE, launch, live, sync_playwright
from metrics import resident_kib

# Count only on the dashboard's own contiguous reads. No second subscription,
# credentials, source identities, event rows or request bodies in the report.
READER = """
const text = Response.prototype.text;
window.capture = {reads:0, actions:0, decisions:0, replies:0, gaps:0, caught:false};
Response.prototype.text = async function() {
  const raw = await text.call(this);
  if (new URL(this.url).pathname === '/read' && this.ok) {
    const d = JSON.parse(raw), m = capture;
    if (m.reads++ && d.boundary) m.gaps++;
    if (!d.state) {
      for (const e of d.rows) {
        if (e[3] === 7) m.actions++;
        if (e[3] === 8 && e[11] === "1") m.decisions++;
        if (e[3] === 9 && e[11] === "204") m.replies++;
      }
    }
    m.lost = Number(d.lost);
    m.omitted = Number(d.omitted);
    m.truncated = Boolean(m.truncated || d.truncated);
    m.caught = d.through === d.high && !d.stale;
    m.retained = Number(d.retained);
    m.reserved = Number(d.reserved);
  }
  return raw;
};
"""


def trial(browser, backend, mode, n):
    for suffix in ("", "-wal", "-shm", "-journal"):
        Path("pulse.db"+suffix).unlink(missing_ok=True)
    enabled = mode == "enabled"
    binary = "./control" if mode == "control" else "./server"
    with board(backend, enabled=enabled, binary=binary) as s, ExitStack() as stack:
        if enabled:
            viewer = stack.enter_context(browser.new_context())
            viewer.add_init_script(READER)
            tab = viewer.new_page()
            tab.set_default_timeout(10000)
            tab.goto(s.viewer)
            field = tab.get_by_role("textbox", name="Access code")
            field.fill(s.codes[0])
            field.press("Enter")
            tab.wait_for_selector('#source[data-live="true"]')
        app = stack.enter_context(browser.new_context())
        if backend == "durable":
            assert app.request.get(s.base+"/demo/11").ok
        app.add_init_script(INIT)
        p = app.new_page()
        p.set_default_timeout(6000)
        posts = []
        p.on("response", lambda r: posts.append(r.status) if r.request.method == "POST" else None)
        p.goto(s.base+"/boards/7?edit=2")
        p.bring_to_front()
        live(p)
        assert p.evaluate("meter.roots") == 6
        p.get_by_label("Edit title").fill("draft")
        total = PLAN["warmup"] + n
        samples = []
        for version in range(1, total+1):
            if backend == "durable":
                time.sleep(.1)
            start = now()
            assert p.evaluate(WRITE, version)
            end = now()
            if version == PLAN["warmup"]+1:
                begin = start
            if version > PLAN["warmup"]:
                samples.append(end-start)
        data = dict(mode=mode, elapsed=end-begin, samples=samples, attempts=total,
                    success=posts.count(204), responses=len(posts), snapshots=p.evaluate("meter.roots"),
                    rss=resident_kib(s.server), viewer_rss=0, capture=None)
        if enabled:
            # Missing detail is a result, never a reason to silently retry.
            captured = tab.evaluate("""async n => {
              const stop = performance.now() + 5000;
              const ready = () => capture.caught && capture.replies >= n &&
                document.querySelector('#source').dataset.live === 'true';
              while (performance.now() < stop && !ready()) {
                await new Promise(resolve => setTimeout(resolve, 50));
              }
              return {...capture, caught: ready()};
            }""", total)
            data.update(viewer_rss=resident_kib(s.inspector), capture=captured)
        return data


def main(work):
    from paired import header, order
    work = work.resolve()
    OUT.parent.mkdir(exist_ok=True, parents=True)
    source = (work/"source.txt").read_text().strip()
    report = header()
    if source != report["source"]:
        raise SystemExit("Inconclusive. Inputs changed before measurement.")
    report["trials"] = []
    with sync_playwright() as pw, launch(pw) as browser:
        for backend in BACKENDS:
            os.chdir(work/backend)
            for i, mode in order():
                print("Measuring", backend, i, mode, flush=True)
                row = trial(browser, backend, mode, PLAN[backend])
                report["trials"].append(dict(backend=backend, round=i, **row))
    if digest(ROOT, True) != source:
        raise SystemExit("Inconclusive. Inputs changed during measurement.")
    # Only the allowlisted measurements collected here reach the private report.
    temporary = OUT.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, separators=(",", ":")) + "\n")
    temporary.replace(OUT)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    from inspect_board import interrupted
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, interrupted)
    try:
        main(Path(sys.argv[1]))
    except Exception:
        raise SystemExit("Inconclusive. Inspector trial failed.") from None
