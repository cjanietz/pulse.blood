"""Observe the seeded application through a foreground Chromium page."""
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time
from time import monotonic_ns as now
from concurrent.futures import ThreadPoolExecutor
from metrics import PLAN, OUT, ROOT, calibration, correlate, distribution, environment, assets
from prerequisites import profile

sys.path[:0] = [str(ROOT/"tests/http"), str(ROOT/"tests/storage")]
from journeys import provision, sync_playwright, server, request
from engine import launch
from live import Stream
from board_controls import live, visit

INIT = """
window.meter = {data:0, roots:0};
window.EventSource = class extends EventSource {
  constructor(url) {
    super(url);
    window.feed = this;
    for (const kind of ['snapshot','ready','ack','navigate','resync','access-lost'])
      this.addEventListener(kind, e => {
        meter.data += new TextEncoder().encode(e.data).length;
        if (kind === 'snapshot') meter.roots++;
      });
  }
}
"""
WRITE = """
async version => {
  const button = document.querySelector('#pulse-2 form button');
  button.form.requestSubmit(button);
  const ready = () => document.querySelector('#pulse-2 form [name=version]').value === String(version+1)
    && document.querySelector('#pulse-2 form button').innerText === (version%2 ? 'Reopen' : 'Complete')
    && document.querySelector('#connection').innerText === 'Live';
  await new Promise((resolve,reject) => {
    const observer = new MutationObserver(() => {
      if (ready()) {
        observer.disconnect();
        clearTimeout(timer);
        requestAnimationFrame(() => requestAnimationFrame(resolve));
      }
    });
    const timer = setTimeout(() => reject(Error('projection deadline')),4000);
    observer.observe(document.body,{subtree:true,childList:true,attributes:true,characterData:true});
  });
  return ready() && !document.hidden && document.querySelector('#task-1').innerText === 'Tea'
    && document.querySelector('#pulse-5 input[type=text]').value === 'draft';
}
"""


def exchange(base):
    windows = []
    Path("armed").unlink(missing_ok=True)
    Path("probe").unlink(missing_ok=True)
    Path("arm").touch()
    with ThreadPoolExecutor(1) as pool:
        wake = pool.submit(request,base,"/pulse-v1.css")
        deadline = now()+2000000000
        while not Path("armed").exists():
            assert now()<deadline
            time.sleep(.001)
        Path("arm").unlink()
        for i in range(6):
            token = secrets.token_hex(4)
            start = now()
            Path("probe").write_text(token)
            while now()-start<50000000:
                parts = Path("stamp").read_text().split() if Path("stamp").exists() else []
                if len(parts)==2 and parts[0]==token:
                    tick = int(parts[1])
                    windows.append([start-tick,now()-tick])
                    break
        Path("probe").write_text("stop")
        wake.result()
    return [max(lo for lo,_ in windows),min(hi for _,hi in windows)]


def rss():
    listing = subprocess.check_output(["ps","-o","rss=,command=","-ax","-o","ppid="],text=True)
    return next(int(line.split()[0]) for line in listing.splitlines()
                if line.split()[1] in ("./server","./control") and line.split()[-1]==str(os.getpid()))


def trial(browser, mode, probe, result):
    for path in Path().glob("pulse.db*"):
        path.unlink()
    durable = mode=="durable"
    start = now()
    with server("./server" if probe else "./control") as base, browser.new_context() as ctx:
        result["startup"] = now()-start
        idle = rss()
        Path("late").unlink(missing_ok=True)
        if durable:
            provision()
            ctx.request.get(base+"/demo/11")
        if probe:
            before = exchange(base)
        ctx.add_init_script(INIT)
        start = now()
        p = ctx.new_page()
        p.set_default_timeout(6000)
        posts = []
        p.on("response", lambda r: posts.append([r.status,len(r.request.post_data_buffer)])
             if r.request.method=="POST" else None)
        response = p.goto(base+"/boards/7?edit=2")
        live(p)
        result["initial"] = now()-start
        raw = response.body()
        result["html"] = len(raw)
        assert len(raw) == int(response.headers["content-length"])
        roots = len(re.findall(rb'id="pulse-[0-9]+" data-revision=',raw))
        assert roots > 0 and roots == p.locator('[data-revision]').count() == p.evaluate("meter.roots")
        result["roots"] = roots
        result["tab_heap"] = p.evaluate("performance.memory.usedJSHeapSize")
        result["idle_rss_delta"] = rss()-idle
        traffic = p.evaluate("meter.data")
        p.wait_for_timeout(PLAN["idle_ms"])
        result["idle_data"] = p.evaluate("meter.data")-traffic
        p.get_by_label("Edit title").fill("draft")
        if probe:
            peer = visit(ctx,base)
            p.bring_to_front()
        total = PLAN["warmup"] + (PLAN[mode] if probe else PLAN["control"])
        for version in range(1,total+1):
            if durable:
                time.sleep(.1)
            if version == PLAN["warmup"]+1:
                begin = now()
                traffic = p.evaluate("meter.data")
            start = now()
            result["attempts"] += 1
            assert p.evaluate(WRITE,version)
            end = now()
            if probe:
                actual,commit = map(int,Path("commit").read_text().split())
                latency = correlate(version,actual,commit,end)
                if version == 1:
                    time.sleep(PLAN["delay_ms"]/1000)
                    assert peer.locator("#pulse-2 form button").first.inner_text()=="Reopen"
                    peer.close()
                    result["delayed"] = now()-commit
                    assert result["delayed"]-latency >= PLAN["delay_ms"]*1000000
                if version > PLAN["warmup"]:
                    result["visible"].append(latency)
                    if durable:
                        result["render"].append(int(Path("render").read_text()))
            if version > PLAN["warmup"]:
                result["roundtrip"].append(end-start)
        result["elapsed"] = end-begin
        assert len(posts)==total and all(status==204 for status,_ in posts)
        result["request"] = sum(size for _,size in posts[PLAN["warmup"]:])
        result["events"] = p.evaluate("meter.data")-traffic
        result["snapshots"] = p.evaluate("meter.roots")
        result["rss_delta"] = rss()-idle
        start = now()
        with p.expect_request("**/status?*"):
            stream = Stream(base,"pulse="+ctx.cookies()[0]["value"],
                            {"mount":p.locator("body").get_attribute("data-mount")},"/boards/7",regions=roots)
        stream.close()
        live(p)
        assert p.get_by_label("Edit title").input_value()=="draft"
        result["reconnect"] = now()-start
        if probe:
            after = exchange(base)
            calibration(before,after)
            result["clock"] = [before,after]
            result["summary"] = distribution(result["visible"],PLAN[mode])
        if durable:
            result["wake_late_ms"] = int(Path("late").read_text()) if Path("late").exists() else 0
            metrics = Path(base.rsplit(":",1)[1]+".metrics")
            values = dict(re.findall(r"(\w+)=(\d+)",metrics.read_text()))
            result["counters"] = {k:int(values[k]) for k in ("renders","lag","peak","committed")}
            assert result["counters"]["committed"] == total


def main(mode):
    os.environ.update(PULSE_KEY=secrets.token_hex(32),PULSE_MODE="demo",PULSE_REPORT="1")
    OUT.mkdir(parents=True,exist_ok=True)
    dest = OUT/(mode+".json")
    report = dict(source=profile()["source"],environment=environment(),assets=assets(),runs=[])
    with sync_playwright() as pw, launch(pw) as browser:
        for i in range(PLAN["runs"]):
            for probe in (False,True):
                row = dict(probe=probe,attempts=0,timeouts=0,visible=[],roundtrip=[],render=[])
                report["runs"].append(row)
                try:
                    trial(browser,mode,probe,row)
                except Exception as error:
                    row["timeouts"] = int("timeout" in str(error).lower() or "deadline" in str(error))
                    raise
                finally:
                    dest.write_text(json.dumps(report,indent=2)+"\n")
                print(mode,i,probe,row.get("summary"),flush=True)


if __name__=="__main__":
    main(sys.argv[1])
