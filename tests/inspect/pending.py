"""Stop the real inspector at the SQLite worker's admission barrier."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
import signal
import sqlite3

from support import board, expect, login, page, request, wait_until
from native import seat


def pending():
    with board("durable", buffer=4096, poll_ms=30) as s, ThreadPoolExecutor(1) as pool:
        login(s)
        cookie = request(s.base, "/demo/11", status=303)[0]["Set-Cookie"].split(";")[0]
        _, fields, _ = page(s.base, seat, cookie)
        gate, entered = Path("pause-worker"), Path("admitted")
        gate.touch()
        try:
            write = pool.submit(request, s.base, seat+"/action", cookie, fields, status=303)
            wait_until(entered.exists, "Missing worker admission")
            s.inspector.send_signal(signal.SIGSTOP)
            # Issue requests on other sockets and fill the bounded export.
            for _ in range(8):
                page(s.base, "/boards/7", cookie)
            expect(not write.done(), "Write did not wait for barrier")
            s.inspector.kill()
            s.inspector.wait(3)
            request(s.base, "/pulse-v1.js")
        finally:
            gate.unlink(missing_ok=True)
            entered.unlink(missing_ok=True)
        write.result(5)
        expect("You have the seat" in page(s.base, seat, cookie)[2], "Authorized current read")
        with closing(sqlite3.connect("pulse.db")) as db:
            expect(db.execute("select count(*) from receipts").fetchone() == (1,), "One durable effect")
    print("Inspector stalled and disconnected during pending SQLite command with one effect")


if __name__ == "__main__":
    pending()
