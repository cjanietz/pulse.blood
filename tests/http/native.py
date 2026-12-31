"""Exercise the application through ordinary HTTP. No browser dependencies."""
import contextlib
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
import http.client
from pathlib import Path
import re
import select
import signal
import subprocess
from urllib.parse import urlsplit, urlencode


@contextlib.contextmanager
def server(binary="./server", timeout=8):
    with running_server(binary, timeout) as (base, _):
        yield base


@contextlib.contextmanager
def running_server(binary="./server", timeout=8):
    def interrupted(*_):
        raise SystemExit(1)

    old = signal.signal(signal.SIGTERM, interrupted)
    with subprocess.Popen([binary], stdout=subprocess.PIPE, text=True) as proc:
        try:
            if not select.select([proc.stdout], [], [], timeout)[0]:
                raise TimeoutError("Pulse server did not start")
            url = urlsplit(proc.stdout.readline().strip())
            assert url.hostname == "127.0.0.1" and url.port, "missing loopback URL"
            yield f"http://127.0.0.1:{url.port}", proc
        finally:
            signal.signal(signal.SIGTERM, old)
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()


def request(base, path, cookie="", data=None, headers=None, status=200):
    conn = http.client.HTTPConnection("127.0.0.1", urlsplit(base).port, timeout=5)
    try:
        extra = {"Cookie": cookie} if cookie else {}
        if data is not None:
            extra.update({"Origin": base, "Content-Type": "application/x-www-form-urlencoded"})
        extra.update(headers or {})
        conn.request("GET" if data is None else "POST", path,
                     urlencode(data) if isinstance(data, dict) else data,
                     {k: v for k, v in extra.items() if v is not None})
        reply = conn.getresponse()
        body = reply.read().decode()
        assert reply.status == status, (path, reply.status, status)
        assert "no-store" in reply.headers["Cache-Control"]
        assert "form-action 'self'" in reply.headers["Content-Security-Policy"]
        assert reply.headers["X-Content-Type-Options"] == "nosniff"
        if data is not None:
            assert not reply.headers["Set-Cookie"]
        return reply.headers, body
    finally:
        conn.close()


seat = "/seats/7"
task = "/tasks/1"


def page(base, path=seat, cookie=""):
    reply, body = request(base, path, cookie)
    if not cookie:
        assert "HttpOnly" in reply["Set-Cookie"] and "SameSite=Strict" in reply["Set-Cookie"]
        cookie = reply["Set-Cookie"].split(";")[0]
    fields = dict(re.findall('name="([^"]+)" value="([^"]*)"', body))
    return cookie, fields, body


def verify(base):
    a, first, _ = page(base)
    b, second, _ = page(base)
    assert a != b and first["csrf"] != second["csrf"]
    action = seat + "/action"
    assert request(base, action, status=405)[0]["Allow"] == "POST"
    for path in ["/missing", "/other.js", "/seats/9"]:
        request(base, path, status=404)
    for path in [seat + "?page=1&page=2", "/seats/18446744073709551616"]:
        request(base, path, status=400)
    for ext, mime in [("js", "application/javascript"), ("css", "text/css")]:
        res, content = request(base, "/pulse-v1." + ext)
        assert content == Path("pulse." + ext).read_text() and res["Content-Type"].startswith(mime)
    for live in [{}, {"Pulse-Live": "1"}]:
        for origin in [None, "null", "https://example.test"]:
            request(base, action, a, first, {**live, "Origin": origin}, 403)
        for token in ["", second["csrf"]]:
            request(base, action, a, dict(first, csrf=token), live, 403)
        conn = http.client.HTTPConnection("127.0.0.1", urlsplit(base).port, timeout=4)
        conn.putrequest("POST", action)
        data = urlencode(first).encode()
        for k, v in {**live, "Origin": base, "Cookie": a, "Content-Length": str(len(data)),
                     "Content-Type": "application/x-www-form-urlencoded"}.items():
            conn.putheader(k, v)
        conn.putheader("Origin", base)
        conn.endheaders(data)
        assert conn.getresponse().status in (400, 403)
        conn.close()
    request(base, action, "", first, status=403)
    request(base, action, b, dict(second, mount=first["mount"]), status=403)
    request(base, task + "/action", a, first, status=403)
    assert "fresh page" in request(base, action, a, dict(first, mount="expired"), status=409)[1]
    for suffix in ["&event=reserve", "&%65vent=bad", "&unknown=x", "&a=%FF", "&csrf=x"]:
        request(base, action, a, urlencode(first) + suffix, status=400)
    for changes in [dict(event="unknown"), dict(version="18446744073709551616")]:
        request(base, action, a, dict(first, **changes), status=400)
    request(base, action, a, first, {"Content-Type": "text/plain"}, 415)
    request(base, action, a, "x" * 4097, status=413)
    assert request(base, action, a, first, status=303)[0]["Location"] == seat
    for _ in range(2):
        _, release, body = page(base, seat, a)
        assert release["version"] == "1" and "Release seat" in body
    request(base, action, b, dict(second, event="release", version=1), status=403)
    assert "Someone else" in request(base, action, b, second, status=409)[1]
    request(base, action, a, release, status=303)
    assert page(base, seat, b)[1]["version"] == "2"
    _, edit, _ = page(base, task, a)
    _, other, _ = page(base, task, a)
    post = task + "/action"
    request(base, post, a, {k: v for k, v in edit.items() if k != "title"}, status=400)
    for val in ["", "<&>" * 36]:
        _, body = request(base, post, a, dict(edit, title=val), status=422)
        assert 'aria-invalid="true"' in body and 'aria-describedby=' in body
        assert 'for="pulse-2-f2-text-5-title"' in body
        if val:
            assert "&lt;&amp;" in body and "&amp;lt;" not in body
    assert "aria-invalid" not in page(base, task, a)[2]
    request(base, post, a, dict(other, title="New"), status=303)
    assert "Draft" in request(base, post, a, dict(edit, title="Draft"), status=409)[1]
    print("Native routing, policy, ownership, 303, 409 and 422 passed")


def race(base):
    racers = [page(base), page(base)]
    start = Barrier(2, timeout=5)

    def claim(client):
        cookie, fields, _ = client
        conn = http.client.HTTPConnection("127.0.0.1", urlsplit(base).port, timeout=5)
        try:
            start.wait()
            conn.request("POST", seat + "/action", urlencode(fields), {
                "Cookie": cookie, "Origin": base, "Content-Type": "application/x-www-form-urlencoded"})
            return conn.getresponse().status
        finally:
            conn.close()

    with ThreadPoolExecutor(2) as pool:
        statuses = list(pool.map(claim, racers))
    assert sorted(statuses) == [303, 409]
    for (cookie, _, _), status in zip(racers, statuses):
        _, fields, body = page(base, seat, cookie)
        assert ("Release seat" in body) == (status == 303)
        if status == 303:
            assert fields["version"] == "1"
    print("Native race passed with one 303 and one 409")


if __name__ == "__main__":
    with server() as origin:
        verify(origin)
    with server() as origin:
        race(origin)
