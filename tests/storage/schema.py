"""Use an independent SQLite connection to observe migrations and rollback."""
import sqlite3
import subprocess
from contextlib import closing


def migrate(ok=True):
    run = subprocess.run(["./open"], capture_output=True, timeout=5)
    assert (run.returncode == 0) == ok, run.stderr


def snapshot(db):
    return [db.execute("select * from " + name).fetchall()
            for name in ("pulse_schema", "bounds", "resources", "receipts", "feed")]


migrate()
with closing(sqlite3.connect("fixture.db")) as db, closing(sqlite3.connect("backup.db")) as copy:
    db.executescript("""
        insert into resources values('1','7','[]');
        insert into receipts values('op','1','digest',500,'1','2',1);
        insert into feed values(1,'1','7','2');
        update bounds set high=1;
        drop index pulse_expiry;
        drop table sessions;
        update pulse_schema set version=1;
    """)
    saved = snapshot(db)
    db.backup(copy)
    db.execute("create table sessions(block_upgrade int)")
    migrate(False)
    assert snapshot(db) == saved
    assert not db.execute("select name from sqlite_schema where name='pulse_expiry'").fetchall()
    copy.backup(db)
    assert snapshot(db) == saved
    migrate()
    assert snapshot(db) == [[(2,)]] + saved[1:]
    db.execute("update pulse_schema set version=3")
    db.commit()
    newer = snapshot(db)
    migrate(False)
    assert snapshot(db) == newer
print("Migration interruption, backup restore, retention and future version refusal passed")
