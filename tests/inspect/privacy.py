"""Check the first capture channel, browser surfaces, errors and retained output in memory."""
from io import StringIO
import json
import secrets
from select import select
import socket
import struct
import sys
import time
import traceback

from support import board, call, expect, history, login, origin, page, process, request, wait_until


class Contaminated(Exception):
    pass


class Guard:
    def __init__(self):
        self.prefix = "PULSE_PRIVATE_"
        self.forbidden = [self.prefix.encode()]

    def private(self, *values):
        self.forbidden.extend(str(value).encode() for value in values)

    def marker(self):
        token = self.prefix + secrets.token_hex(12)
        self.private(token)
        return token

    def inspect(self, data):
        if not isinstance(data, bytes):
            data = str(data).encode()
        if any(value in data for value in self.forbidden):
            raise Contaminated("Private data in inspector check")


def hostile(base, guard):
    path = "/boards/7"
    cookie, fields, _ = page(base, path + "?q=" + guard.marker())
    guard.private(cookie.split("=", 1)[1], fields["csrf"], fields["mount"])
    auth = {k: fields[k] for k in ("mount", "csrf")}
    request(base, "/" + guard.marker(), status=404)
    request(base, path, headers={"X-Forwarded-For": guard.marker(), "Cookie": "pulse=" + guard.marker()})
    request(base, path+"/action", cookie, {**auth, "event": "create", "title": "<" + guard.marker() + ">"}, status=303)
    request(base, path+"/action", cookie, {**auth, "event": "create", "title": guard.marker()*3}, status=422)
    request(base, path+"/action", cookie, {**auth, "event": guard.marker()}, status=400)
    request(base, path+"/action", cookie, {**auth, "id": guard.marker(), "event": "complete"}, status=400)
    request(base, path+"/action", cookie, {**auth, "csrf": guard.marker()}, status=403)
    request(base, path+"/action", cookie, {**auth, "event": "create", "title": guard.marker()},
            headers={"Origin": "https://" + guard.marker() + ".invalid"}, status=403)


def wire(guard):
    source, peer = socket.socketpair()
    with source, peer:
        peer.shutdown(socket.SHUT_WR)
        env = {"PULSE_INSPECT": "development", "PULSE_INSPECT_RUN": "7", "PULSE_MODE": "demo"}
        with process("./server", source, env) as host:
            source.close()
            hostile(origin(host), guard)
            data = bytearray()
            deadline = time.monotonic() + 4
            while time.monotonic() < deadline and select([peer], [], [], 1)[0]:
                buf = peer.recv(8192)
                if not buf:
                    break
                data.extend(buf)
                if len(data) >= 144 and (len(data)-16) % 128 == 0:
                    packets = list(struct.iter_unpack("<16Q", data[16:]))
                    if sum(x[4] == 9 for x in packets) >= 6:
                        break
            guard.inspect(bytes(data))
            expect(struct.unpack("<QQ", data[:16]) == (1, 7), "Channel format")
            expect({x[12] for x in packets if x[4] == 9} >= {303, 400, 403, 422}, "Success and failure responses")
            expect(not select([host.stdout], [], [], 0)[0], "Host logged during capture")


def responses(guard):
    with board("memory") as s:
        token = login(s)
        guard.private(token, *s.codes)
        hostile(s.base, guard)
        for _ in range(3):
            guard.inspect(call(s.viewer, "/read", guard.marker(), token, 400))
        guard.inspect(call(s.viewer, "/read", "open", guard.marker(), 401))
        guard.inspect(call(s.viewer, "/access", guard.marker(), status=401))
        guard.inspect(call(s.viewer, "/"+guard.marker(), "", token, 404))
        def all_replies():
            rows = history(s, token)
            return rows if sum(x[3] == 9 for x in rows) >= 6 else None
        rows = wait_until(all_replies)
        guard.inspect(json.dumps(rows))
        guard.inspect(call(s.viewer, "/read", "open", token))
        expect(not select([s.server.stdout, s.inspector.stdout], [], [], 0)[0], "Unexpected diagnostic log")


def browser(guard):
    from playwright.sync_api import sync_playwright
    from engine import launch
    with board("memory") as s, sync_playwright() as pw, launch(pw) as app:
        hostile(s.base, guard)
        ctx = app.new_context()
        tab = ctx.new_page()
        observed = []
        tab.on("console", lambda msg: observed.append(msg.text))
        tab.on("pageerror", lambda exc: observed.append(str(exc)))
        tab.on("request", lambda r: observed.append(r.url))
        tab.goto(s.viewer + "/")
        # Browser control for the wire contract, independent of dashboard JavaScript.
        guard.private(*s.codes)
        token, data = tab.evaluate("""async code => {
            const post = (url, body, auth={}) => fetch(url, {method:'POST', credentials:'omit',
                headers:{'Content-Type':'text/plain', ...auth}, body}).then(r=>r.text());
            const token = await post('/access', code);
            return [token, await post('/read', 'open', {Authorization:'Bearer '+token})];
        }""", s.codes[0])
        expect(len(token) == 64 and json.loads(data)["rows"], "Live browser authentication")
        guard.private(token)
        guard.inspect(data)
        guard.inspect(observed)
        guard.inspect(tab.content())
        guard.inspect(tab.evaluate("""async () => [location.href, history.state, document.referrer, window.name,
            {...localStorage}, {...sessionStorage}, await caches.keys(), performance.getEntriesByType('resource').map(e=>e.name),
            indexedDB.databases ? await indexedDB.databases() : []]"""))
        guard.inspect(ctx.storage_state())
        expect(not ctx.cookies(), "Inspector set a cookie")
        ctx.close()


def reject_leaks(guard):
    for surface in ("record", "failure", "report"):
        secret = guard.marker()
        value = {"record": json.dumps({"detail": secret}), "failure": repr(RuntimeError(secret)),
                 "report": ("result " + secret).encode()}[surface]
        output = StringIO()
        try:
            guard.inspect(value)
        except Contaminated as exc:
            print(str(exc), file=output)
        else:
            raise AssertionError("Private value accepted")
        guard.inspect(output.getvalue())


def main():
    guard = Guard()
    if sys.argv[1:] == ["browser"]:
        browser(guard)
        print("Inspector browser credential and storage privacy passed")
    else:
        wire(guard)
        responses(guard)
        reject_leaks(guard)
        print("Inspector wire, hostile inputs, errors and deliberate leak rejection passed")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        # Never pass a browser traceback, process output or local value to CI.
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        print("Inspector privacy check failed", type(exc).__name__, "line", frame.lineno, file=sys.stderr)
        raise SystemExit(1) from None
