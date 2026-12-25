"""Public opt-in fixture. Provision demo accounts only in a private local database."""
import json
import os
import secrets
import sqlite3
import sys
import time
from contextlib import closing
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'http'))
from native import server, request, page, seat
from live import Stream
from board_controls import live, save, rows


def provision():
    deadline = int(time.time() * 1000) + 3600000
    with closing(sqlite3.connect("pulse.db")) as db:
        db.executemany("insert or replace into sessions values(?,?,?,?,?,?)",
                       [(u,u,t,w,deadline,deadline) for u,t,w in [(11,1,1),(21,1,1),(32,2,1),(43,1,0)]])
        db.commit()


def cookie(base, user=11):
    return request(base, f"/demo/{user}", status=303)[0]["Set-Cookie"].split(";")[0]


def check():
    os.environ["PULSE_KEY"] = secrets.token_hex(32)
    with server() as base:
        provision()
        user = cookie(base)
        _, fields, _ = page(base, seat, user)
        stream = Stream(base,user,fields)
        try:
            assert stream.post() == 204
            assert stream.read("ack")["outcome"] == "204"
            assert "Release seat" in stream.snapshot()
            stream.headers["Pulse-Request-Id"] = "cmd-2"
            assert stream.post() == 204
            assert stream.read("ack")["request"] == "cmd-2"
            request(base,seat+"/action",user,dict(fields,event="release"),status=403)
            request(base,seat+"/action",user,dict(fields,operation="bad"),status=403)
        finally:
            stream.close()
        with closing(sqlite3.connect("pulse.db")) as db:
            assert db.execute("select count(*) from receipts").fetchone()==(1,)
    print("Seat receipts and request correlation passed")
    with server() as base:
        user = cookie(base)
        _, release, html = page(base,seat,user)
        assert "You have the seat" in html and release["mount"] != fields["mount"]
        request(base,seat+"/action",user,fields,status=409)
        request(base,seat+"/action",user,release,status=303)
        with sync_playwright() as pw, pw.chromium.launch() as browser:
            a = browser.new_page()
            a.goto(base+"/demo/11")
            live(a)
            for title in ("Fourth","Fifth"):
                a.get_by_label("New task").fill(title)
                save(a,"Add")
            expect(a.locator("#pulse-3")).to_contain_text("0 of 5")
            a.goto(base+"/boards/7?edit=1")
            live(a)
            a.get_by_label("Edit title").fill("Revised")
            save(a,"Save")
            rows(a,["Revised","Coffee"])
            save(a,"Complete")
            expect(a.locator("#pulse-3")).to_contain_text("1 of 5")
            save(a,"Delete")
            rows(a,["Coffee","Milk"])
            a.goto(base+"/boards/7")
            live(a)
            broken = page(base,"/boards/7?q=Los",user)[1]
            viewer = Stream(base,user,broken,"/boards/7",regions=6)
            attempts=[]
            def lose(route):
                attempts.append(route.request.method)
                assert route.fetch(max_retries=0).status == 204
                route.abort()
            a.route("**/action",lose,times=1)
            a.get_by_label("New task").fill("Lost")
            a.get_by_role("button",name="Add").click()
            expect(a.locator("#pulse-3")).to_contain_text("0 of 5")
            assert attempts==["POST"]
            try:
                assert not viewer.response.readline(), "partial frame"
            finally:
                viewer.close()
            assert ">Lost<" in page(base,"/boards/7?q=Lost",user)[2]
            assert attempts == ["POST"]
            print("Post-commit render failure passed")
            a.get_by_label("New task").fill("private unsaved")
    with server() as base:
        user = cookie(base)
        _,_,html = page(base,"/boards/7?q=Lost",user)
        assert "0 of 5" in html and ">Lost<" in html and "private unsaved" not in html
        assert "Reserve seat" in page(base,seat,user)[2]
    print("Durable native and enhanced journeys, lost reply and restart passed")


if __name__ == "__main__":
    os.environ["PULSE_MODE"] = "demo"
    if sys.argv[1] == "serve":
        if len(os.environ.get("PULSE_KEY","")) < 32:
            raise SystemExit("Set PULSE_KEY to a persistent random secret of at least 32 bytes")
        with server(str(Path("server").resolve())) as base:
            provision()
            print(base+"/demo/11",flush=True)
            try:
                while True:
                    time.sleep(60)
            except KeyboardInterrupt:
                pass
    else:
        check()
