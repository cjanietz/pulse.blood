"""One-second poll plus a two-second refresh allowance, measured on the driver."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import json
import os
from pathlib import Path
import signal
import sqlite3
import time

from journeys import provision, cookie, sync_playwright, expect, request, page, seat, Stream, live, save, rows
from origin import hosts
from faults import counts, run
from board_controls import visit

BOARD = "/boards/7"
BOUND = 3


def db():
    return sqlite3.connect("pulse.db",isolation_level=None)


def state():
    with closing(db()) as con:
        return json.loads(con.execute("select model from resources where tenant='1' and resource='7'").fetchone()[0])


def wait_for(predicate,timeout=BOUND):
    start = time.monotonic()
    while not predicate():
        assert time.monotonic()-start < timeout, "deadline exceeded"
        time.sleep(.01)


def timely(start,case):
    elapsed = time.monotonic()-start
    print(case, round(elapsed*1000),"ms",flush=True)
    assert elapsed <= BOUND


def profile(browser,site,user,owner):
    ctx = browser.new_context()
    ctx.set_default_timeout(5000)
    ctx.add_cookies([dict(name=k,value=v,url=site.base) for k,v in
                     [("owner",owner),("pulse",cookie(site.base,user).split("=",1)[1])]])
    return ctx


def ownership(site):
    base = site.base
    a = cookie(base)
    b = a+"; owner=B"
    _,left,_ = page(base,seat,a)
    _,right,_ = page(base,seat,b)
    assert left["mount"].split("-")[1:] == right["mount"].split("-")[1:]
    assert left["mount"] != right["mount"]
    status = seat+"/status?mount="+left["mount"]
    request(base,status,a)
    request(base,status,b,status=409)
    request(base,status,status=403)
    request(base,seat+"/events?mount="+left["mount"],b,status=409)
    request(base,seat+"/action",b,left,status=409)
    assert counts()==[0,0]
    with closing(db()) as con:
        con.execute("alter table sessions rename to offline")
        request(base,seat,a,status=503)
        request(base,seat+"/action",b,right,status=503)
        con.execute("alter table offline rename to sessions")
    time.sleep(.35)
    assert counts()==[0,0]
    def race(pair):
        user,owner = pair
        c = cookie(base,user)+"; owner="+owner
        fields = page(base,seat,c)[1]
        return c,fields
    racers = list(map(race,[(11,"A"),(21,"B")]))
    def submit(arg):
        c,fields = arg
        from http.client import HTTPConnection
        from urllib.parse import urlencode
        conn = HTTPConnection("127.0.0.1",site.server_port,timeout=4)
        try:
            conn.request("POST",seat+"/action",urlencode(fields),{"Cookie":c,"Origin":base,
                         "Content-Type":"application/x-www-form-urlencoded"})
            return conn.getresponse().status
        finally:
            conn.close()
    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(submit,racers)) == [303,409]
    assert counts()==[1,1]
    assert request(base,"/pulse-v1.js")[1] == Path("pulse.js").read_text()
    print("Owner fences, denial and seat race passed",flush=True)


def catchup(site,browser):
    base = site.base
    alice = profile(browser,site,11,"A")
    bob = profile(browser,site,21,"B")
    other = profile(browser,site,32,"B")
    a = visit(alice,base,"?edit=2")
    b = visit(bob,base,"?q=tea")
    sibling = visit(bob,base,"?edit=2")
    isolated = visit(other,base)
    old = isolated.locator("#pulse-2").get_attribute("data-revision")
    sibling.get_by_label("Edit title").fill("Private")
    a.get_by_label("Edit title").fill("Green tea")
    start = time.monotonic()
    save(a,"Save")
    rows(b,["Green tea"])
    timely(start,"Filtered convergence")
    rows(isolated,["Tea","Coffee"])
    assert old == isolated.locator("#pulse-2").get_attribute("data-revision")
    expect(sibling.get_by_label("Edit title")).to_have_value("Private")
    save(sibling,"Save",409)
    expect(sibling.locator("#pulse-5")).to_contain_text("Conflict")
    assert "Private" not in b.content() and "Conflict" not in a.content()
    token = cookie(base,21)+"; owner=B"
    f = page(base,BOARD,token)[1]
    viewer = Stream(base,token,f,BOARD,regions=6)
    try:
        start = time.monotonic()
        assert run("worker","complete",1,1)=="changed"
        for p in (a,b):
            expect(p.locator("#pulse-3")).to_contain_text("1 of 3")
        timely(start,"Idle worker convergence")
        assert "Green tea" in viewer.snapshot()
        assert "1 of 3" in viewer.snapshot()
    finally:
        viewer.close()
    with closing(db()) as con:
        assert [r[1] for r in con.execute("pragma table_info(feed)")] == ["pos","tenant","topic","version"]
        assert con.execute("select distinct tenant from feed").fetchall()==[("1",)]
    p = visit(bob,base,"?edit=1")
    fields = dict(p.locator('#pulse-2 form').first.evaluate("f=>Array.from(new FormData(f))"))
    request(base,BOARD+"/action",token,dict(fields,event="reopen"),status=303)
    expect(a.locator("#pulse-3")).to_contain_text("0 of 3")
    expect(b.locator("#pulse-3")).to_contain_text("0 of 3")
    print("Worker, native and private feedback passed",flush=True)
    os.kill(site.children["B"].pid,signal.SIGSTOP)
    try:
        assert run("missed",title="Missed")=="changed"
        expect(a.locator("#pulse-3")).to_contain_text("0 of 4")
        with closing(db()) as con:
            con.executescript("BEGIN IMMEDIATE; UPDATE bounds SET floor=high; DELETE FROM feed; COMMIT")
        Path("pause-gap").touch()
    finally:
        os.kill(site.children["B"].pid,signal.SIGCONT)
    try:
        wait_for(Path("reading").exists)
        assert run("during",title="During")=="changed"
    finally:
        Path("pause-gap").unlink()
    expect(b.locator("#pulse-3")).to_contain_text("0 of 5")
    assert len(state()["rows"])==5
    with closing(db()) as con:
        con.executescript("BEGIN IMMEDIATE; UPDATE bounds SET high=high+1; INSERT INTO feed SELECT high,'1','9990','1' FROM bounds; COMMIT")
    expect(b.locator('#pulse-2')).not_to_have_attribute("data-revision",b.locator('#pulse-2').get_attribute("data-revision"))
    print("Gap, concurrent commit and unknown topic passed",flush=True)
    def hot():
        for i in range(10):
            assert run("hot"+str(i),route=8)=="changed"
            time.sleep(.15)
    with ThreadPoolExecutor(1) as pool:
        work = pool.submit(hot)
        start = time.monotonic()
        assert run("quiet",title="Quiet")=="changed"
        expect(b.locator("#pulse-3")).to_contain_text("0 of 6")
        timely(start,"Mixed-board convergence")
        work.result()
    with closing(db()) as con:
        con.execute("alter table feed rename to hidden")
        time.sleep(2.2)
        con.execute("alter table hidden rename to feed")
    assert run("recovered", "complete",2,2) == "changed"
    expect(b.locator("#pulse-3")).to_contain_text("1 of 6")
    assert state()["rows"][1]["done"]
    print("Feed outage and resumed position passed",flush=True)
    alice.close()
    bob.close()
    other.close()


def failover(site,browser):
    base = site.base
    a = profile(browser,site,11,"A")
    b = profile(browser,site,21,"B")
    draft = visit(a,base,"?edit=1")
    writer = visit(a,base)
    peer = visit(b,base,"?q=Cut")
    draft.get_by_label("Edit title").fill("Recover me")
    assert run("rename","rename",1,3,title="Remote")=="changed"
    expect(draft.locator("#pulse-5")).to_contain_text("Remote")
    prior = counts()[0]
    site.posts.clear()
    writer.get_by_label("New task").fill("Cut")
    writer.get_by_role("button",name="Add").click()
    wait_for(Path("committed").exists)
    start = time.monotonic()
    site.force = "B"
    site.stop("A")
    rows(peer,["Cut"])
    timely(start,"Killed writer convergence")
    for p in (draft,writer):
        p.get_by_text("Open a fresh page").click()
        if p == writer:
            expect(p.locator("#connection")).to_contain_text("Response lost")
        else:
            live(p)
        expect(p.locator("#pulse-3")).to_contain_text("1 of 7")
    draft.get_by_text("Restore draft").click()
    expect(draft.get_by_label("Edit title")).to_have_value("Recover me")
    expect(draft.locator("#pulse-5 input[name=version]")).to_have_value("3")
    assert site.posts==["A"] and counts()[0]==prior+1
    assert [r["title"] for r in state()["rows"]].count("Cut")==1
    with closing(db()) as con:
        token = con.execute("select token from receipts order by rowid desc limit 1").fetchone()[0]
        assert run(token,title="Cut",lookup=True)=="duplicate"
        con.execute("delete from sessions where id='11'")
    expect(draft.locator("#pulse")).to_be_empty()
    assert "Recover me" not in draft.content()
    site.start("A")
    site.force = None
    request(base,BOARD,"pulse="+next(c["value"] for c in a.cookies() if c["name"]=="pulse"),status=403)
    assert site.posts==["A"]
    print("Crash recovery, retained guard and revocation passed",flush=True)


if __name__=="__main__":
    with hosts() as site:
        provision()
        ownership(site)
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            catchup(site,browser)
            failover(site,browser)
