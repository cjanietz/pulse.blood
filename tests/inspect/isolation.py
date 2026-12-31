"""Check authentication, finite independent cursors and read-only application behavior."""
from contextlib import closing, ExitStack
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
import re
import socket
import sqlite3
import sys
from urllib.parse import urlsplit

from support import board, call, expect, login, page, read, request, snapshot, wait_until


def boundaries():
    with board("memory") as s:
        cookie, fields, _ = page(s.base, "/boards/7")
        call(s.viewer, "/read", "open", status=401)
        call(s.viewer, "/read", "open", status=401, Cookie=cookie)
        call(s.viewer, "/read", "open", fields["mount"], 401, Cookie=cookie)
        call(s.viewer, "/access", s.codes[0], status=403, Origin=None)
        call(s.viewer, "/access", s.codes[0], status=403, Origin="null")
        call(s.viewer, "/access", s.codes[0], status=403, Origin=s.base)
        call(s.viewer, "/access", s.codes[0], status=403, Host="localhost")
        call(s.viewer, "/", status=403, Host="foreign.example")
        call(s.viewer, "/", status=403, Origin=s.base)
        call(s.viewer, "/?credential=redacted", status=400)
        token = login(s)
        call(s.viewer, "/access", s.codes[0], status=401)
        call(s.viewer, "/read", "open", token, 403, Origin=s.base)
        call(s.viewer, "/read", "open", token, 403, Origin=None)
        call(s.viewer, "/read", "open", token, 403, Host=urlsplit(s.base).netloc)
        call(s.viewer, "/read", "open", token, 415, **{"Content-Type": "application/json"})
        call(s.viewer, "/read", "after 18446744073709551616 0 0", token, 400)
        call(s.viewer, "/read", "after 01 0 0", token, 400)
        call(s.viewer, "/read", "after 0 +1 0", token, 400)
        first = read(s, token)
        expect(read(s, token, "after 0 0 0")["boundary"] == "restart", "Old run must reset")
        for _ in range(6):
            call(s.viewer, "/access", "no", status=401)
        call(s.viewer, "/access", s.codes[1], status=429)
        expect(read(s, token)["run"] == first["run"], "Existing session survives auth throttle")
        old_code = s.codes[1]
    with board("memory") as s:
        call(s.viewer, "/read", "open", token, 401)
        call(s.viewer, "/access", old_code, status=401)
        expect(read(s, login(s))["run"] != first["run"], "New run required")
    print("Inspector origin, application cookies, reuse, prior runs, rate and no-store passed")


def readers():
    with board("memory") as s, ExitStack() as stack:
        tokens = [login(s, i) for i in range(4)]
        call(s.viewer, "/access", s.codes[4], status=429)
        for _ in range(10):
            page(s.base, "/boards/7")
        wait_until(lambda: int(read(s, tokens[0])["high"]) >= 250)
        first = read(s, tokens[0])
        expect(first["next"] == "64", "First state page")
        for i in range(3):
            sock = stack.enter_context(socket.create_connection(("127.0.0.1", urlsplit(s.viewer).port), timeout=3))
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 128)
            sock.sendall((f'POST /read HTTP/1.1\r\nHost: {urlsplit(s.viewer).netloc}\r\n'
                          f'Origin: {s.viewer}\r\nAuthorization: Bearer {tokens[i]}\r\n'
                          'Content-Type: text/plain\r\nContent-Length: 4\r\n\r\n' + ("op" if i else "open")).encode())
        page(s.base, "/boards/7")
        with ThreadPoolExecutor(3) as pool:
            settled = list(pool.map(lambda token: snapshot(s, token), tokens[1:]))
        expect(all(x["through"] == first["through"] for x in settled), "Shared immutable cut")
        following = read(s, tokens[0], "more {run} {through} {next}".format(**first))
        expect(not following["boundary"] and following["through"] == first["through"], "Reader retained cut")
        tail = wait_until(lambda: read(s, tokens[3], "after {run} {through} {lost}".format(**first))["rows"])
        expect(tail[0][1] == str(1 + int(first["through"])) and tail[0][3] == 1, "Independent live reader")
        for token in tokens:
            expect(read(s, token)["run"] == first["run"], "Viewer displaced")
        call(s.viewer, "/leave", "", tokens[0], 204)
        call(s.viewer, "/read", "open", tokens[0], 401)
        fifth = login(s, 4)
        expect(read(s, fifth)["run"] == first["run"], "Refusal must not consume invitation")
        call(s.viewer, "/access", s.codes[5], status=429)
    print("Inspector four readers, fifth refusal, readmission, paginated cut and stalled readers passed")


def readonly():
    with board("durable", reporting=True, poll_ms=30) as s, closing(sqlite3.connect("pulse.db")) as db:
        cookie = request(s.base, "/demo/11", status=303)[0]["Set-Cookie"].split(";")[0]
        page(s.base, "/boards/7", cookie)
        metrics = Path(str(urlsplit(s.base).port) + ".metrics")

        def gauges():
            return dict(re.findall(r"(mounts|watches|streams|pending|queued)=(\d+)", metrics.read_text()))

        def data():
            return sha256("\n".join(db.iterdump()).encode()).digest()

        wait_until(lambda: gauges().get("mounts") == "1")
        before = gauges(), data()
        tokens = [login(s, i) for i in range(4)]
        for token in tokens:
            for _ in range(5):
                read(s, token)
            for path in ("/boards/7/action", "/drain", "/events", "/replay"):
                call(s.viewer, path, "open", token, 404, Cookie=cookie)
        expect(before == (gauges(), data()) and before[0]["streams"] == "0",
               "Inspection changed session expiry, data or admission gauges")
    print("Inspector reads left SQLite sessions, resources and admission gauges unchanged")


if __name__ == "__main__":
    if sys.argv[1] == "memory":
        boundaries()
        readers()
    else:
        readonly()
