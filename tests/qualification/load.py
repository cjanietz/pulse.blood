"""One loopback origin, two release processes, a shared database and two tenants."""
from contextlib import closing, ExitStack
import json
import subprocess
import sys
import time
from metrics import ROOT, OUT
from prerequisites import profile as identity
sys.path[:0] = [str(ROOT/"tests/storage"),str(ROOT/"tests/http")]
from production import gauges, drain
from cluster import (BOARD, hosts, cookie, request, page, Stream, provision, db,
                     sync_playwright, profile, visit, expect, wait_for, state, save)

RESOURCES = ("mounts","watches","streams","queued","pending")


def empty(values):
    if any(values[key]!=0 for key in RESOURCES):
        raise ValueError("Retained registration")


def memory(site):
    return sum(int(subprocess.check_output(["ps","-o","rss=","-p",str(p.pid)]))
               for p in site.children.values())


def count(site,n):
    return all(gauges(site,k).get("streams")==1+(n+(k=="A"))//2 for k in "AB")


def exercise(site,browser):
    provision()
    deadline = int(time.time()*1000)+3600000
    with closing(db()) as con:
        con.executemany("insert into sessions values(?,?,?,?,?,?)",
                        [(i,i,1+i%2,1,deadline,deadline) for i in range(100,118)])
    result = dict(source=identity()["source"],tabs=2,phases=[],refused=0)
    idle = memory(site)
    with ExitStack() as stack:
        writer = visit(stack.enter_context(profile(browser,site,11,"A")),site.base)
        quiet = visit(stack.enter_context(profile(browser,site,32,"B")),site.base)
        original = quiet.locator("#pulse-2").inner_html()
        streams = []
        def attach(base,key,fields):
            return stack.enter_context(closing(Stream(base,key,fields,BOARD,regions=6)))

        for n in (1,10,100,126):
            for i in range(len(streams),n):
                owner = "AB"[i%2]
                base = "http://127.0.0.1:"+str(site.ports[owner])
                actor = 100+(i//2)%16
                key = cookie(base,actor)
                streams.append(attach(base,key,page(base,BOARD,key)[1]))
            wait_for(lambda:count(site,n))
            if n==126:
                key = cookie(base,117)
                extra = page(base,BOARD,key)[1]
                request(base,BOARD+"/events?mount="+extra["mount"],key,status=503)
                result["refused"] = 503
                assert count(site,n)
            start = time.monotonic_ns()
            action = "Reopen" if len(result["phases"])%2 else "Complete"
            save(writer,action)
            expected = "0 of 3" if action=="Reopen" else "1 of 3"
            expect(writer.locator("#pulse-3")).to_contain_text(expected)
            # Ignore all quiet clients and withhold reads until the write completes.
            recipients = [s for i,s in enumerate(streams) if (i//2)%2==0]
            for stream in recipients:
                for _ in range(8):
                    if expected in stream.snapshot():
                        break
                else:
                    raise AssertionError("Missing authorized total")
            elapsed = time.monotonic_ns()-start
            assert elapsed<3000000000 and quiet.locator("#pulse-2").inner_html()==original
            assert state()["version"]==len(result["phases"])+1
            delta = memory(site)-idle
            assert delta < 256*1024
            result["phases"].append(dict(clients=n,delivered=len(recipients),ns=elapsed,rss_delta_kib=delta))
            print("Watchers",n,"plus two tabs",flush=True)
        for i in range(5):
            old = streams[0]
            streams[0] = attach(old.base,old.cookie,old.fields)
            old.close()
        for action in ("Complete","Reopen","Complete"):
            save(writer,action)
        expect(writer.locator("#pulse-3")).to_contain_text("1 of 3")
        assert state()["version"]==7 and quiet.locator("#pulse-2").inner_html()==original
        start = time.monotonic_ns()
        with closing(db()) as con:
            con.execute("delete from sessions where id=32")
        expect(quiet.locator("#pulse")).to_be_empty(timeout=3000)
        result["revoked_ns"] = time.monotonic_ns()-start
        assert result["revoked_ns"]<3000000000
        result["peaks"] = [gauges(site,k)["peak"] for k in "AB"]
        result["coalesced"] = sum(gauges(site,k)["coalesced"] for k in "AB")
        assert max(result["peaks"])<=64*65536 and result["coalesced"]>0
    for name in "AB":
        drain(site,name)
        empty(gauges(site,name))
    assert not site.children
    result["final"] = {k:sum(gauges(site,n)[k] for n in "AB") for k in RESOURCES}
    return result


if __name__=="__main__":
    try:
        empty(dict(dict.fromkeys(RESOURCES,0),watches=1))
    except ValueError:
        pass
    else:
        raise AssertionError("Leaked watch accepted")
    with hosts(PULSE_REPORT="1") as site, sync_playwright() as pw, pw.chromium.launch() as browser:
        result = exercise(site,browser)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"load.json").write_text(json.dumps(result,indent=2)+"\n")
    print("Load and drain passed")
