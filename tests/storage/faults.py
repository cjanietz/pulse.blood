"""Race independent Blood writers and reopen after process death or WAL exhaustion."""
import json
import os
import resource
import signal
import sqlite3
import subprocess
import time
from contextlib import closing
from pathlib import Path


def start(token, event="create", record=0, version=0, user=11, title="Task", route=7,
          lookup=False, limit=False):
    data = dict(token=token, event=event, record=record, version=version,
                user=user, title=title, route=route, lookup=lookup)

    def full():
        signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
        resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))

    return subprocess.Popen(["./command"], stdout=subprocess.PIPE, text=True,
                            env=dict(os.environ, PULSE_TEST=json.dumps(data)),
                            preexec_fn=full if limit else None)


def finish(p):
    with p:
        try:
            result = p.communicate(timeout=5)[0]
            assert p.returncode == 0, p.returncode
            return result
        finally:
            if p.poll() is None:
                p.kill()


def run(*args, **kwargs):
    return finish(start(*args, **kwargs))


def counts():
    with closing(sqlite3.connect("pulse.db")) as db:
        return [db.execute("select count(*) from " + table).fetchone()[0]
                for table in ("receipts", "feed")]


def wait_ready(proc, token):
    marker = Path(token + ".ready")
    end = time.monotonic() + 5
    while not marker.exists():
        assert proc.poll() is None and time.monotonic() < end, token
        time.sleep(.005)
    return marker


def kill_at(token):
    with start(token) as proc:
        try:
            wait_ready(proc, token)
        finally:
            proc.kill()


def exercise():
    run("setup", "init")
    with closing(sqlite3.connect("pulse.db")) as db:
        db.executemany("insert into sessions values(?,?,1,?,9000000000000,9000000000000)",
                       [(11,11,1),(21,21,1),(13,13,0)])
        db.commit()
    assert run("reader", "complete", 1, 1, user=13) == "denied"
    assert run("done", "complete", 1, 1) == "changed"
    assert run("stale", "complete", 1, 1) == "conflict"
    assert run("again", "complete", 1, 2) == "unchanged"
    assert counts() == [2,2]
    race = [start(str(i), "reserve", user=i, route=9) for i in (11,21)]
    assert sorted(map(finish,race)) == ["changed","conflict"]
    with closing(sqlite3.connect("pulse.db")) as db:
        data = json.loads(db.execute("select model from resources where resource='7'").fetchone()[0])
        assert data["rows"][0]["done"] and data["version"] == 1
        data["rows"] = [dict(id=i, title="Tea", done=False, version=1) for i in range(1,100)]
        data["next"] = 100
        db.execute("insert into resources values('1','8',?)", (json.dumps(data),))
        db.commit()
        race = [start("last"+str(i),user=i,route=8) for i in (11,21)]
        assert sorted(map(finish,race)) == ["changed","invalid"]
        db.execute("begin immediate")
        db.execute("update sessions set editable=0 where id='21'")
        p = start("queue", user=21)
        try:
            marker = wait_ready(p, "queue")
            db.commit()
            marker.unlink()
        except BaseException:
            p.kill()
            p.wait()
            raise
        assert finish(p) == "denied"
        assert not db.execute("select * from receipts where token='queue'").fetchall()
    assert counts() == [4,4]
    race = [start("duplicate") for _ in range(2)]
    assert sorted(map(finish,race)) == ["changed","duplicate"]
    assert run("new") == "changed"
    assert run("duplicate", lookup=True) == "duplicate"
    assert run("duplicate",title="substitution") == "denied"
    assert run("duplicate",user=21,lookup=True) == "denied"
    assert counts() == [6,6]
    kill_at("before")
    assert run("before",lookup=True) == "" and counts() == [6,6]
    print("Precommit crash passed")
    kill_at("after")
    assert run("after",lookup=True) == "duplicate" and counts() == [7,7]
    print("Postcommit crash passed")
    with closing(sqlite3.connect("pulse.db")) as anchor:
        anchor.execute("select * from bounds").fetchone()
        assert run("full",limit=True) == "error"
    assert run("full",lookup=True) == "" and counts() == [7,7]
    with closing(sqlite3.connect("pulse.db")) as db:
        assert db.execute("pragma integrity_check").fetchone() == ("ok",)
        assert json.loads(db.execute("select model from resources where resource='7'").fetchone()[0])["next"] == 7
    print("Storage races, duplicate, authorization, SIGKILL before/after and file-size exhaustion passed")


if __name__ == "__main__":
    exercise()
