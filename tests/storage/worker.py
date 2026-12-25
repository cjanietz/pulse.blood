"""Hold a write lock in a different process while the Blood reactor serves GET."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from http.client import HTTPConnection
from pathlib import Path
import sqlite3
import sys
import time
from urllib.parse import urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "http"))
from native import server


def call(port, method):
    with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as c:
        c.request(method, "/", body=b"")
        return c.getresponse().status


with server() as base, closing(sqlite3.connect("fixture.db")) as db, ThreadPoolExecutor(1) as pool:
    port = urlsplit(base).port
    db.execute("begin immediate")
    with closing(HTTPConnection("127.0.0.1", port, timeout=3)) as c:
        start = time.monotonic()
        c.request("POST", "/", body=b"")
        # A partial response head proves admission before the competing requests.
        import socket
        assert c.sock.recv(9, socket.MSG_PEEK | socket.MSG_WAITALL) == b"HTTP/1.1 "
        wait = pool.submit(c.getresponse)
        assert call(port, "GET") == 200 and not wait.done()
        assert call(port, "POST") == 503
        assert wait.result().status == 503
        assert 0.035 <= time.monotonic() - start < 1
    db.rollback()
    assert not db.execute("select * from resources").fetchall()
    assert call(port, "POST") == 204
    assert db.execute("select model from resources").fetchall() == [("accepted",)]
print("WAL contention, bounded admission, independent GET and wakeup passed")
