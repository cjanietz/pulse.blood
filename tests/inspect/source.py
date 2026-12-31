"""Deterministic source clock and packet writer. Runs against the real viewer."""
from contextlib import contextmanager
import socket
import struct
from types import SimpleNamespace
from support import origin, process, startup_line


class Source:
    def __init__(self, fd):
        self.fd = fd
        self.seq = 0
        self.rows = []
        self.ns = 0

    def record(self, kind, page=0, connection=0, root=0, topic=0, action=0,
               publication=0, refresh=0, code=0, value=0, limit=0, detail=0):
        self.seq += 1
        self.ns += 1000
        self.rows.append(struct.pack("<16Q", 1, 7, self.seq, self.ns, kind, page, connection, root, topic,
                                     action, publication, refresh, code, value, limit, detail))

    def flush(self):
        self.fd.sendall(b"".join(self.rows))
        self.rows.clear()

    def seed(self):
        self.record(1, 1)
        self.record(2, 1, 2)
        self.record(5, 1, 2, 3, 5, code=1)
        self.record(14, 1, 2, 3, refresh=10, code=1, value=17000000, detail=2)
        self.record(15, 1, 2, 3, refresh=10, code=1, value=8, limit=80, detail=2)
        self.record(10, topic=5, publication=11, code=2, value=1, detail=1)
        self.record(10, topic=5, publication=12, code=3, value=1, detail=1)
        for pub in (11, 12):
            self.record(12, 1, 2, 3, 5, publication=pub, refresh=14, code=4, value=2, limit=1)
        self.record(13, 1, 2, 3, refresh=14, detail=2)
        self.record(14, 1, 2, 3, refresh=14, code=1, value=0, detail=2)
        self.record(23, 1, 2, 3, refresh=14, code=5, detail=2)
        self.record(18, 1, 2, value=0, limit=65536)
        self.record(20, code=2, value=23, limit=1)
        self.flush()


@contextmanager
def controlled():
    source, peer = socket.socketpair()
    with source, peer:
        peer.shutdown(socket.SHUT_WR)
        env = {"PULSE_INSPECT": "development", "PULSE_MODE": "demo", "PULSE_INSPECT_RUN": "7"}
        source.sendall(struct.pack("<QQ", 1, 7) + b"".join(
            struct.pack("<16Q", 1, 7, 0, 0, envelope * 256 + 25, *([0]*11)) for envelope in (1, 3)))
        with process("./inspector", peer, env) as child:
            peer.close()
            s = SimpleNamespace(viewer=origin(child), codes=startup_line(child).split(), inspector=child)
            yield s, Source(source)
