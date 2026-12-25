"""Operational checks. Never print HTTP bodies, request values or child output."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection, HTTPSConnection
import os
from pathlib import Path
import re
import secrets
import ssl
import subprocess
import time
from urllib.parse import urlencode

from cluster import (BOARD, db, hosts, cookie, request, page, seat, Stream, provision, run,
                     sync_playwright, profile, visit, expect, timely, wait_for, counts, state)



def gauges(site,owner):
    f = Path(f"{site.ports[owner]}.metrics")
    if not f.exists():
        return {}
    text = f.read_text()
    assert "PULSE_PRIVATE_" not in text
    return {k:int(v) for k,v in re.findall(r"(\w+)=(\d+)",text)}


def checkpoint(site,phase):
    total = [0]*5
    for name in ("A","B"):
        values = gauges(site,name)
        for i,(key,cap) in enumerate(zip(("mounts","streams","watches","queued","pending"),
                                         (128,128,256,64*65536,16))):
            assert 0 <= values[key] <= cap
            total[i] += values[key]
    print("Gauges",phase,*total,flush=True)


def drain(site,name):
    start = time.monotonic()
    Path(f"{site.ports[name]}.drain").touch()
    assert site.children[name].wait(timeout=4)==0
    values = gauges(site,name)
    assert all(values[key]==0 for key in ("mounts","watches","streams","queued","pending"))
    timely(start,"Drain "+name)
    site.stop(name)
    Path(f"{site.ports[name]}.drain").unlink(missing_ok=True)


def bad_settings():
    env = dict(os.environ,PULSE_MODE="production",PULSE_KEY=secrets.token_hex(32),
               PULSE_PROXY=secrets.token_hex(32),PULSE_ORIGIN="https://app.test")
    def refused(expected,**kw):
        result = subprocess.run(["./server"],env={**env,**kw},capture_output=True,timeout=3)
        assert result.stdout.strip()==expected.encode()
    for patch in [dict(PULSE_MODE="guest"),dict(PULSE_KEY=""),dict(PULSE_PROXY=""),
                  dict(PULSE_ORIGIN="http://example.test"),dict(PULSE_ORIGIN="https://app.test/"),
                  dict(PULSE_MODE="demo"),dict(PULSE_PROXY=env["PULSE_KEY"])]:
        refused("Invalid Pulse configuration",**patch)
    for name in ("pulse.css","pulse.js"):
        p=Path(name)
        original=p.read_bytes()
        try:
            p.write_bytes(original+b" ")
            refused("Asset mismatch "+name)
        finally:
            p.write_bytes(original)
    print("Prebind refusals passed",flush=True)


def secure():
    with hosts(tls=True,PULSE_REPORT="1") as site:
        provision()
        os.environ["PULSE_KEY"]=site.env["PULSE_KEY"]
        value = run("unused","login")
        assert all(term in value for term in ["Secure","HttpOnly","SameSite=Strict","Path=/"])
        credential = value.split(";")[0]
        direct = "http://127.0.0.1:"+str(site.ports["A"])
        request(direct,seat,credential,headers={"X-Forwarded-Proto":"https","Pulse-Proxy":"forged"},status=403)
        def tls(path,status,data=None,origin=None,user=None):
            conn = HTTPSConnection("127.0.0.1",site.server_port,timeout=5,
                                   context=ssl._create_unverified_context())
            headers = {"Cookie":user or credential, "X-Forwarded-Host":"invalid.test",
                       "Forwarded":"proto=http", "Pulse-Proxy":"forged"}
            if data:
                headers.update({"Origin":origin or site.base,"Content-Type":"application/x-www-form-urlencoded"})
            try:
                conn.request("POST" if data else "GET",path,urlencode(data) if data else None,headers)
                reply=conn.getresponse()
                body=reply.read().decode()
                assert reply.status==status,(reply.status,status)
                assert "private, no-store" in reply.headers["Cache-Control"]
                assert "frame-ancestors 'none'" in reply.headers["Content-Security-Policy"]
                if status==303:
                    assert reply.headers["Location"]==seat
                return dict(re.findall('name="([^"]+)" value="([^"]*)"',body))
            finally:
                conn.close()
        tls("/demo/11",403)
        tls(seat,403,user="pulse=PULSE_PRIVATE_credential")
        old=tls(seat,200)
        tls(seat+"/action",403,old,origin="https://invalid.test")
        tls(seat+"/action",403,dict(old,csrf="PULSE_PRIVATE_proof"))
        tls(seat+"/action",303,old)
        swapped = run("unused","rotate",record=111).split(";")[0]
        assert swapped and swapped != credential
        for owner in ("A","B"):
            site.force=owner
            tls(seat,403)
            tls(seat+"/action",403,old,user=swapped)
            tls(seat,200,user=swapped)
        assert run("unused","logout",record=111)=="logged out"
        for owner in ("A","B"):
            site.force=owner
            tls(seat,403,user=swapped)
            drain(site,owner)
        print("TLS boundary, rotation and logout passed",flush=True)


def heartbeat(site):
    direct = "http://127.0.0.1:"+str(site.ports["A"])
    key = cookie(site.base,11)
    def watch(base):
        fields=page(base,seat,key)[1]
        start=time.monotonic()
        client=Stream(base,key,fields)
        assert "no-store" in client.response.headers["Cache-Control"]
        return client,time.monotonic()-start
    site.buffer=.6
    delayed,duration=watch(site.base)
    delayed.close()
    assert duration>.5
    site.buffer=0
    site.idle=.4
    early,_=watch(site.base)
    try:
        assert not early.response.readline()
    finally:
        early.close()
        site.idle=35
    a,one=watch(direct)
    b,two=watch(site.base)
    try:
        assert max(one,two)<.5
        for link in (a,b):
            link.response.fp.raw._sock.settimeout(19)
        start=time.monotonic()
        for link in (a,b):
            assert link.response.readline().startswith(b":")
        elapsed=time.monotonic()-start
        assert 12<=elapsed<=18
        print("Heartbeat direct and proxy",round(elapsed*1000),"ms",flush=True)
    finally:
        a.close()
        b.close()


def revoke(site,browser):
    a=profile(browser,site,11,"A")
    b=profile(browser,site,11,"B")
    profiles=[visit(ctx,site.base,"?edit=1") for ctx in (a,b)]
    for p in profiles:
        p.get_by_label("Edit title").fill("PULSE_PRIVATE_draft")
    key=cookie(site.base)
    with closing(db()) as con:
        start=time.monotonic()
        con.execute("update sessions set editable=0 where id='11'")
        for p in profiles:
            expect(p.locator("#pulse")).to_be_empty()
            assert "PULSE_PRIVATE_" not in p.content()
        timely(start,"Idle revocation")
        for owner in ("A","B"):
            wait_for(lambda: gauges(site,owner).get("watches")==0)
        checkpoint(site,"revoked")
        for suffix in ("","; owner=B"):
            html=page(site.base,BOARD,key+suffix)[2]
            assert "Delete" not in html and "New task" not in html
        con.execute("update sessions set editable=1 where id='11'")
        idle = int(time.time()*1000)+1000
        con.execute("update sessions set idle=? where id='11'",(idle,))
        f=page(site.base,seat,key)[1]
        url=seat+"/status?mount="+f["mount"]
        for _ in range(3):
            request(site.base,url,key)
            time.sleep(.15)
        assert con.execute("select idle from sessions where id='11'").fetchone()==(idle,)
        time.sleep(.65)
        request(site.base,url,key,status=403)
    a.close()
    b.close()
    provision()
    print("Reader downgrade and idle expiry passed",flush=True)


def handoff(site):
    key=cookie(site.base,21)
    viewer=Stream(site.base,key,page(site.base,BOARD,key)[1],BOARD,regions=6)
    failing=page(site.base,BOARD+"?q=PULSE_PRIVATE_fail",key)[1]
    broken=Stream(site.base,key,failing,BOARD,regions=6)
    assert run("failure","create",title="PULSE_PRIVATE_fail")=="changed"
    assert not broken.response.readline()
    broken.close()
    wait_for(lambda: gauges(site,"A").get("failed",0)>0)
    viewer.snapshot()
    viewer.snapshot()
    Path("pause-handoff").touch()
    try:
        assert run("guard","create",title="PULSE_PRIVATE_row")=="changed"
        wait_for(Path("candidate").exists)
        with closing(db()) as con:
            con.execute("delete from sessions where id='21'")
        Path("pause-handoff").unlink()
        assert not viewer.response.readline()
    finally:
        Path("pause-handoff").unlink(missing_ok=True)
        viewer.close()
    provision()
    print("Revocation at handoff passed",flush=True)


def pressure(site,browser):
    ctx = profile(browser,site,11,"A")
    editor = visit(ctx,site.base)
    fields=dict(editor.locator("#pulse-4 form").evaluate("f=>Array.from(new FormData(f))"))
    fields.update(event="create", title="<script>"*13+"PULSE_PRIVATE_input")
    key=cookie(site.base)
    action=BOARD+"/action"
    _,body = request(site.base,action,key,fields,status=422)
    assert "&lt;script&gt;" in body and "<script><script>" not in body
    before=counts()
    # Coarse one-second rate windows. A 25-request burst spanning at most two
    # windows must contain at least one refusal.
    def burst(_):
        conn=HTTPConnection("127.0.0.1",site.server_port,timeout=4)
        try:
            conn.request("POST",action,urlencode(fields),{"Origin":site.base,"Cookie":key,
                         "Content-Type":"application/x-www-form-urlencoded"})
            response=conn.getresponse()
            assert response.status in (422,429)
            assert "no-store" in response.headers["Cache-Control"]
            response.read()
            return response.status
        finally:
            conn.close()
    with ThreadPoolExecutor(5) as pool:
        assert 429 in list(pool.map(burst,range(25)))
    assert counts()==before
    time.sleep(1.05)
    with closing(db()) as con:
        con.execute("begin immediate")
        request(site.base,action,key,dict(fields,title="locked"),status=500)
        con.rollback()
    assert counts()==before
    wait_for(lambda: gauges(site,"A").get("busy",0)>0)
    ctx.close()
    slow=cookie(site.base,21)
    f=page(site.base,BOARD,slow)[1]
    direct=HTTPConnection("127.0.0.1",site.ports["A"],timeout=4)
    direct.connect()
    import socket
    direct.sock.setsockopt(socket.SOL_SOCKET,socket.SO_RCVBUF,1024)
    direct.request("GET",BOARD+"/events?mount="+f["mount"],headers={"Cookie":slow})
    held=direct.getresponse()
    assert held.status==200
    # Hold a full set of connections, refuse only the excess attachment.
    streams=[]
    try:
        for i in range(7):
            another=page(site.base,BOARD,slow)[1]
            streams.append(Stream(site.base,slow,another,BOARD,regions=6))
        extra=page(site.base,BOARD,slow)[1]
        request(site.base,BOARD+"/events?mount="+extra["mount"],slow,status=429)
        quiet=profile(browser,site,32,"B")
        idle=visit(quiet,site.base)
        watch=profile(browser,site,11,"A")
        board8=watch.new_page()
        board8.goto(site.base+"/boards/8")
        expect(board8.locator("#connection")).to_have_text("Live")
        with closing(db()) as con:
            start=time.monotonic()
            con.execute("delete from sessions where id='32'")
            assert run("quiet",title="watch",route=8)=="changed"
            for n in range(8):
                assert run("load"+str(n),title="Busy")=="changed"
            expect(board8.locator("#pulse-3")).to_contain_text("0 of 4")
            expect(idle.locator("#pulse")).to_be_empty()
            timely(start,"Overload convergence and revocation")
        values=gauges(site,"A")
        assert values["peak"]<=64*65536 and values["throttled"]>0 and values["coalesced"]>0
        assert values["watches"]<=256 and values["retry"]>=8
        print("Pressure, bounded gauges and private corrections passed",flush=True)
        quiet.close()
        watch.close()
    finally:
        held.close()
        direct.close()
        for link in streams:
            link.close()


def rolling(site):
    key=cookie(site.base)
    fields=page(site.base,seat,key)[1]
    old=seat+"/status?mount="+fields["mount"]
    prior=counts()[0]
    Path("pause-worker").touch()
    try:
        with ThreadPoolExecutor(1) as pool:
            result=pool.submit(request,site.base,seat+"/action",key,fields,status=303)
            try:
                wait_for(Path("admitted").exists)
                Path(f"{site.ports['A']}.drain").touch()
                request(site.base,"/ready",status=503)
                request(site.base,seat+"/action",key,fields,status=503)
            finally:
                Path("pause-worker").unlink()
            result.result()
    finally:
        Path("pause-worker").unlink(missing_ok=True)
    drain(site,"A")
    site.force="B"
    request(site.base,old,key,status=409)
    assert "Reserve seat" in page(site.base,seat,key)[2]
    assert counts()[0]==prior+1
    assert gauges(site,"A")["committed"] == 1
    print("Readiness, admission and rolling replacement passed",flush=True)
    drain(site,"B")
    print("Final gauges zero",flush=True)


def incompatible(site):
    site.force="A"
    site.start("A",PULSE_REPORT="1")
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        editor=visit(profile(browser,site,11,"A"),site.base)
        editor.get_by_label("New task").fill("PULSE_PRIVATE_unsaved")
        site.posts.clear()
        Path("next-build").touch()
        try:
            site.start("B",PULSE_REPORT="1")
            site.force="B"
            drain(site,"A")
            editor.get_by_text("Open a fresh page").click()
            editor.on("dialog",lambda d:d.accept())
            editor.get_by_text("Open requested page").click()
            expect(editor.locator("body")).to_have_attribute("data-build","2")
            expect(editor.locator("#connection")).to_have_text("Live")
            expect(editor.get_by_label("New task")).to_have_value("")
            assert not site.posts
        finally:
            Path("next-build").unlink()
    drain(site,"B")
    print("Incompatible replacement passed",flush=True)


def audit():
    for path in Path(".").glob("*.metrics"):
        text=path.read_text()
        assert "PULSE_PRIVATE_" not in text
        for pair in text.split():
            assert re.fullmatch(r"[a-z]+=(true|false|[0-9]+)",pair)
    assert not list(Path(".").glob("*.zip"))
    print("Diagnostic privacy passed",flush=True)


def forced(site):
    # The fixture pauses the worker after a successful write, before it wakes
    # the reactor. The supervisor must bound a noncooperative worker too.
    site.force="A"
    site.start("A",PULSE_REPORT="1")
    key=cookie(site.base)
    with sync_playwright() as pw, pw.chromium.launch() as browser:
        editor=visit(profile(browser,site,11,"A"),site.base)
        fields=dict(editor.locator("#pulse-4 form").evaluate("f=>Array.from(new FormData(f))"))
    prior=counts()[0]
    with ThreadPoolExecutor(1) as pool:
        outcome=pool.submit(request,site.base,BOARD+"/action",key,dict(fields,event="create",title="Cut"),status=303)
        wait_for(Path("committed").exists)
        Path(f"{site.ports['A']}.drain").touch()
        request(site.base,"/ready",status=503)
        try:
            site.children["A"].wait(timeout=.5)
        except subprocess.TimeoutExpired:
            site.stop("A")
            Path(f"{site.ports['A']}.drain").unlink(missing_ok=True)
        else:
            raise AssertionError("worker barrier was bypassed")
        from http.client import HTTPException
        try:
            outcome.result(timeout=3)
        except (HTTPException,OSError):
            pass
        else:
            raise AssertionError("uncertain response accepted")
    site.start("A",PULSE_REPORT="1")
    assert ">Cut<" in page(site.base,BOARD+"?q=Cut",key)[2]
    assert counts()[0]==prior+1
    assert [r["title"] for r in state()["rows"]].count("Cut")==1
    drain(site,"A")
    print("Supervisor cutoff and authorized read passed",flush=True)


if __name__=="__main__":
    bad_settings()
    secure()
    with hosts(PULSE_REPORT="1") as site:
        provision()
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            revoke(site,browser)
        handoff(site)
        checkpoint(site,"handoff")
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            pressure(site,browser)
        checkpoint(site,"pressure")
        heartbeat(site)
        checkpoint(site,"heartbeat")
        rolling(site)
        checkpoint(site,"drained")
        incompatible(site)
        forced(site)
        audit()
