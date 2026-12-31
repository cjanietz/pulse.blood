"""Exercise the actual feed, handoff barrier, worker result and drain in isolated demos."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing, contextmanager
import json
import os
from pathlib import Path
import re
import signal
import sqlite3
import sys
import tempfile
import traceback
from urllib.parse import urlsplit
from support import ROOT, board, expect, history, login, page, request, snapshot, wait_until
from live import Stream
from privacy import Guard
sys.path.insert(0, str(ROOT / "tests/storage"))
from faults import counts, run

BOARD = "/boards/7"


@contextmanager
def fresh():
    parent = Path.cwd()
    with tempfile.TemporaryDirectory(dir=parent) as tmp:
        for name in ("server", "command", "inspector", "pulse.js", "pulse.css", "model.js", "inspector.js", "inspector.css"):
            (Path(tmp) / name).symlink_to(parent / name)
        os.chdir(tmp)
        try:
            with board("durable", reporting=True, buffer=4096, poll_ms=30) as session:
                yield session
        finally:
            os.chdir(parent)


def metrics(s):
    name = Path(str(urlsplit(s.base).port) + ".metrics")
    raw = name.read_text() if name.is_file() else ""
    Guard().inspect(raw)
    return {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", raw)}


def drain(s):
    Path(str(urlsplit(s.base).port) + ".drain").touch()
    expect(s.server.wait(5) == 0, "Application drain")
    gauges = metrics(s)
    expect(all(gauges.get(k) == 0 for k in ("mounts", "watches", "streams", "pending", "queued")), "Final gauges")
    if s.inspector.poll() is None:
        expect(s.inspector.wait(5) == 0, "Run-scoped inspector exit")


def cookie(s, user):
    return request(s.base, "/demo/" + str(user), status=303)[0]["Set-Cookie"].split(";")[0]


def check_feed():
    with fresh() as s:
        token = login(s)
        key = cookie(s, 21)
        _, fields, _ = page(s.base, BOARD, key)
        with closing(Stream(s.base, key, fields, BOARD, regions=6)) as viewer:
            expect(run("external", "complete", record=1, version=1) == "changed", "Independent commit")
            viewer.snapshot()
            expect("1 of 3" in viewer.snapshot(), "Authorized external effect")

            def events():
                facts = history(s, token)
                Guard().inspect(facts)
                expect(not any(e[3] in (7, 8, 9, 26, 28) for e in facts), "Fabricated submitting action")
                return facts

            def feed():
                pubs = [e for e in events() if e[3] == 10]
                return pubs if len(pubs) >= 2 else None

            pubs = wait_until(feed)
            expect([(e[11], e[14], e[8], e[12]) for e in pubs] ==
                   [("2", "1", "0", "2"), ("2", "2", "0", "0")], "Feed attribution")
            # Pause the reader exactly across a commit and retention cut.
            s.server.send_signal(signal.SIGSTOP)
            try:
                expect(run("missed", "reopen", record=1, version=2) == "changed", "Missed publication")
                with closing(sqlite3.connect("pulse.db")) as db:
                    db.executescript("BEGIN IMMEDIATE; UPDATE bounds SET floor=high; DELETE FROM feed; COMMIT")
            finally:
                s.server.send_signal(signal.SIGCONT)
            refreshed = [viewer.snapshot() for _ in range(6)]
            expect("0 of 3" in refreshed[2], "Fresh state on gap")
            wait_until(lambda: sum(e[3] == 12 and e[11] == "6" for e in events()) == 6)
            expect(any(e[3] == 20 and e[11] == "3" and e[12] == "0" and e[13] == "1"
                       for e in events()), "Recovery progress")
            expect(len(feed()) == 2, "Gap invented a producer")
            # Stop the consumer, then revoke after materialization but
            # immediately before the application would send the snapshot.
            gate = Path("pause-handoff")
            gate.touch()
            s.inspector.send_signal(signal.SIGSTOP)
            try:
                expect(run("guard", "complete", record=1, version=3) == "changed", "Candidate commit")
                wait_until(Path("candidate").exists, "Missing handoff barrier")
                with closing(sqlite3.connect("pulse.db")) as db:
                    db.execute("delete from sessions where id='21'")
                    db.commit()
                gate.unlink()
                expect(not viewer.response.readline(), "Revoked bytes reached the peer")
                request(s.base, BOARD + "/status?mount=" + fields["mount"], key, status=403)
                request(s.base, BOARD, key, status=403)
                wait_until(lambda: metrics(s).get("streams") == 0)
            finally:
                gate.unlink(missing_ok=True)
                s.inspector.send_signal(signal.SIGCONT)
            wait_until(lambda: any(e[3] == 17 and e[11] == "6" for e in events()), "Withheld handoff")
            wait_until(lambda: all(e[3] == 20 for e in snapshot(s, token)["rows"]), "Active links after retirement")
            expect(counts()[0] == 3, "Duplicate external mutation")
        drain(s)
    print("Inspector external feed, gap recovery, stalled revocation and drain passed", flush=True)


def check_failure():
    with fresh() as s, ThreadPoolExecutor(1) as pool:
        token = login(s)
        user = cookie(s, 11)
        title = "PULSE_PRIVATE_fail"
        _, fields, _ = page(s.base, BOARD + "?q=" + title, user)
        with closing(Stream(s.base, user, fields, BOARD, regions=6)) as sender:
            guard = Guard()
            guard.private(fields["operation"], token, user)
            guard.inspect(history(s, token))
            sender.fields = {k: fields[k] for k in ("mount", "csrf", "operation")}
            sender.fields.update(event="create", title=title)
            gate = Path("pause-failure")
            gate.touch()
            try:
                result = pool.submit(sender.post)
                wait_until(Path("frame-failed").exists, "No failed refresh")
                expect(counts()[0] == 1, "Failure preceded commit")
                s.inspector.kill()
                s.inspector.wait(3)
            finally:
                gate.unlink(missing_ok=True)
            expect(result.result(5) == 204, "Lost response")
            expect(not sender.response.readline(), "Failed frame reached peer")
        wait_until(lambda: metrics(s).get("failed", 0) > 0)
        _, fresh_fields, html = page(s.base, BOARD+"?q=fail", user)
        expect(html.count(title) == 1, "Current read after failure")
        with closing(Stream(s.base, user, fresh_fields, BOARD, regions=6)) as recovered:
            expect(len(recovered.roots) == 6, "Fresh stream ready")
        with closing(sqlite3.connect("pulse.db")) as db:
            row = db.execute("select model from resources where tenant='1' and resource='7'").fetchone()
            model = json.loads(row[0])
            expect(model["version"] == 1 and len(model["rows"]) == 4 and counts()[0] == 1, "Repeated write")
        expect(metrics(s)["committed"] == 1, "Duplicate worker settlement")
        drain(s)
    print("Inspector termination at failed committed refresh, single effect and authorized recovery passed", flush=True)


if __name__ == "__main__":
    try:
        if sys.argv[1:] != ["failure"]:
            check_feed()
        if sys.argv[1:] != ["feed"]:
            check_failure()
    except Exception as error:
        lines = [str(f.lineno) for f in traceback.extract_tb(error.__traceback__) if f.filename == __file__]
        print("Inspector durable failed", type(error).__name__, *lines, file=sys.stderr)
        raise SystemExit(1) from None
