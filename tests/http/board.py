"""Loopback board checks shared by the independent HTTP and browser jobs."""
from native import server, request, page
from pathlib import Path
from http.client import HTTPConnection
from urllib.parse import urlsplit
import re

board = "/boards/7"


def check(base):
    a, seed, html = page(base, board)
    assert request(base, "/pulse-v1.js")[1] == Path("pulse.js").read_text()
    ids = re.findall(' id="([^"]+)"', html)
    assert len(set(ids)) == len(ids)
    assert "0 of 3 complete" in html and ">Tea<" in html and ">Coffee<" in html
    assert ">Milk<" not in html and "Next" in html
    auth = {k: seed[k] for k in ("mount", "csrf")}

    def post(event, status=303, creds=auth, **kw):
        return request(base, board + "/action", a, dict(creds, event=event, **kw), status=status)

    def read(q=""):
        return request(base, board + q, a)[1]

    conn = HTTPConnection("127.0.0.1",urlsplit(base).port,timeout=3)
    try:
        conn.request("GET",board+"?q=%zz")
        assert conn.getresponse().status == 400
    finally:
        conn.close()
    for query in ["page=0", "page=18446744073709551616", "page=2&page=1", "q=b&q=a",
                  "q=%ff", "q=" + "a"*101, "edit=0", "alien=0"]:
        request(base, board + "?" + query, a, status=400)
    for query in ["?page=1", "?q=", "?q=&page=1", "?page=100"]:
        dest = request(base, board + query, a, status=303)[0]["Location"]
        assert dest == board + ("?page=2" if query == "?page=100" else "")
    assert "No matching tasks" in read("?q=none")
    other = request(base, "/demo/2", status=303)[0]["Set-Cookie"].split(";")[0]
    reader = request(base, "/demo/3", status=303)[0]["Set-Cookie"].split(";")[0]
    request(base, "/boards/8", reader, status=403)
    assert "Delete" not in page(base, board, reader)[2]
    for who, path in [(reader, board), (other, board), (a, "/boards/8")]:
        request(base, path + "/action", who, dict(auth, event="create", title="bad"), status=403)
    for bad in ["", "é"*50+"!", "<script>"*13]:
        error = post("create", 422, title=bad)[1]
        assert "aria-describedby" in error and "Use 1 to 100 bytes." in error
        if "<" in bad:
            assert "&lt;script&gt;" in error and "<script>" not in error
    assert "0 of 3 complete" in read() and "aria-invalid" not in read()
    for title in ["a", "é"*50, "tea & café", "tea & café 2", "tea & café 3"]:
        assert post("create", title=title)[0]["Location"] == board
    assert "0 of 3 complete" in request(base, board, other)[1]
    matches = "?q=tea%20%26%20caf%C3%A9"
    for current, visible in [(matches, ["6","7"]), (matches+"&page=2", ["8"])]:
        body = read(current)
        assert re.findall('id="task-(\\d+)"', body) == visible
        assert 'value="tea &amp; café"' in body
    post("complete", id=1, version=1)
    post("complete", id=1, version=2)
    assert "1 of 8 complete" in read(matches)
    post("reopen", id=1, version=2)
    _, fields, _ = page(base, board+"?edit=1", a)
    editor = {k: fields[k] for k in auth}
    post("rename", 403, editor, id=2, version=1, title="wrong")
    post("rename", 422, editor, id=1, version=3, title="")
    # A successful action in another region must leave the rejected edit intact.
    post("complete", 303, editor, id=2, version=1)
    both = post("create", 422, editor, title="x"*101)[1]
    assert both.count("aria-invalid") == 2 and both.count("x"*101) == 1, "unrelated commit erased rename feedback"
    post("reopen",303,editor,id=2,version=2)
    post("rename", 303, editor, id=1, version=3, title="Changed")
    for event, kw in [("rename", {"title":"stale"}), ("delete", {})]:
        conflict = post(event, 409, editor, id=1, version=3, **kw)[1]
        assert "Conflict" in conflict and "Changed" in conflict
    post("delete", id=1, version=4)
    assert "0 of 7 complete" in read() and "Changed" not in read()
    for i in range(93):
        post("create", title=str(i))
    assert "Board is full" in post("create", 422, title="over")[1]
    assert "0 of 100 complete" in read() and "Board is full" not in read()


if __name__ == "__main__":
    with server() as base:
        check(base)
    with server() as base:
        assert "0 of 3 complete" in page(base, board)[2]
    print("Board permissions, native operations, query, capacity and restart passed")
