"""Protocol tests with real clients and separate POST connections."""
import json
from concurrent.futures import ThreadPoolExecutor
from http.client import HTTPConnection
from urllib.parse import urlsplit, urlencode
from native import server, request, page, seat, task


class Stream:
    def __init__(self, base, cookie, fields, path=seat, cursor="", regions=None):
        self.base, self.cookie, self.path = base, cookie, path
        self.fields = fields
        self.conn = HTTPConnection("127.0.0.1", urlsplit(base).port, timeout=6)
        self.conn.request("GET", path + "/events?mount=" + fields["mount"],
                          headers={"Cookie": cookie, "Last-Event-ID": cursor})
        self.response = self.conn.getresponse()
        assert self.response.status == 200
        self.roots = {}
        for _ in range(regions or (2 if path == task else 1)):
            self.snapshot()
        ready = self.read("ready")
        assert set(ready["regions"]) == set(self.roots)
        self.headers = {"Pulse-Live": "1", "Pulse-Request-Id": "cmd-1",
                        "Pulse-Attachment": ready["attachment"]}

    def read(self, expected, allow_refresh=False):
        event = {}
        while True:
            line = self.response.readline()
            assert line, "stream ended before " + expected
            if line == b"\n":
                if event:
                    break
            elif not line.startswith(b":"):
                k, v = line.decode().rstrip().split(": ", 1)
                event[k] = v
        if allow_refresh and event["event"] == "snapshot":
            assert json.loads(event["data"])["mount"] == self.fields["mount"]
            return self.read(expected)
        assert event["event"] == expected, event["event"]
        frame = json.loads(event["data"])
        assert frame["mount"] == self.fields["mount"] and frame["protocol"] == "1"
        return frame

    def snapshot(self):
        frame = self.read("snapshot")
        key = frame["target"]
        assert int(frame["revision"]) > self.roots.get(key, 0)
        self.roots[key] = int(frame["revision"])
        assert f'id="{key}" data-revision="{frame["revision"]}"' in frame["html"]
        return frame["html"]

    def post(self):
        conn = HTTPConnection("127.0.0.1", urlsplit(self.base).port, timeout=5)
        try:
            conn.request("POST", self.path + "/action", urlencode(self.fields), {
                "Origin": self.base, "Cookie": self.cookie, **self.headers,
                "Content-Type": "application/x-www-form-urlencoded"})
            response = conn.getresponse()
            assert response.headers["Pulse-Request-Id"] == self.headers["Pulse-Request-Id"]
            assert not response.read()
            return response.status
        finally:
            conn.close()

    def close(self):
        self.response.close()
        self.conn.close()


def verify(base):
    a, left, _ = page(base)
    b, right, _ = page(base)
    x = Stream(base, a, left)
    y = Stream(base, b, right)
    request(base, seat + "/events?mount=" + left["mount"], b, status=403)
    request(base, seat + "/status?mount=" + left["mount"], a)
    request(base, seat + "/status?mount=old", a, status=409)
    request(base, seat + "/status?mount=old", "", status=403)
    for name in ["Pulse-Request-Id", "Pulse-Attachment"]:
        request(base, seat + "/action", a, left, {**x.headers, name: ""}, 400 if name.endswith("Id") else 409)
    with ThreadPoolExecutor(2) as pool:
        results = list(pool.map(lambda stream: stream.post(), (x, y)))
    assert sorted(results) == [204, 409]
    for peer, code in zip([x, y], results):
        ack = peer.read("ack", allow_refresh=code == 409)
        assert ack["outcome"] == str(code) and ack["request"] == "cmd-1"
        html = peer.snapshot()
        assert ("Release seat" in html) == (code == 204)
        assert (right if peer is x else left)["csrf"] not in html
    winner = [a, b][results.index(204)]
    _, release, _ = page(base, seat, winner)
    assert release["version"] == "1"
    x.close()
    request(base, seat + "/action", winner, release, status=303)
    assert "Reserve seat" in y.snapshot()
    request(base, seat + "/action", a, page(base, seat, a)[1], status=303)
    assert "Someone else" in y.snapshot()
    resumed = Stream(base, a, left, cursor="9999999")
    request(base, seat + "/action", a, left, x.headers, 409)
    z = Stream(base, a, page(base, task, a)[1], task)
    z2 = Stream(base, a, page(base, task, a)[1], task)
    z.fields["title"] = ""
    assert z.post() == 422
    assert z.read("ack")["outcome"] == "422"
    assert "aria-invalid" in z.snapshot()
    assert z.roots == {"pulse-1": 2, "pulse-2": 3}
    z2.fields["title"] = "Valid"
    assert z2.post() == 204
    assert z2.read("ack")["outcome"] == "204"
    assert "Valid" in z.snapshot()
    assert "Valid" in z2.snapshot()
    assert "aria-invalid" not in z2.snapshot()
    for peer in [y, resumed, z, z2]:
        peer.close()
    print("SSE race, private outcomes, replacement and recovery passed")


if __name__ == "__main__":
    with server() as base:
        verify(base)
