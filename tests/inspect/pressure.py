"""A short socket write must survive a full queue, resume and idle loss."""
from contextlib import ExitStack
from types import SimpleNamespace
import socket
from support import expect, login, origin, process, snapshot, startup_line, wait_until

with ExitStack() as stack:
    source, peer = socket.socketpair()
    stack.enter_context(source)
    stack.enter_context(peer)
    source.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 4096)
    peer.shutdown(socket.SHUT_WR)
    env = {"PULSE_INSPECT": "development", "PULSE_MODE": "demo", "PULSE_INSPECT_RUN": "7"}
    host = stack.enter_context(process("./pressure", source, env))
    source.close()
    expect(startup_line(host) == "stalled", "Bounded sender progress")
    inspector = stack.enter_context(process("./inspector", peer, env))
    peer.close()
    s = SimpleNamespace(viewer=origin(inspector), codes=startup_line(inspector).split())
    token = login(s)

    def complete():
        cut = snapshot(s, token)
        return cut if cut["high"] == "4097" else None

    cut = wait_until(complete)
    expect(0 < int(cut["lost"]) <= 4097 and cut["omitted"] == "2", "Independent idle loss counters")
    expect({int(row[4]) for row in cut["rows"]} == set(range(2, 65)), "Recovered checkpoint")
    inspector.terminate()
    inspector.wait(3)
    expect(host.wait(3) == 0, "Closed peer")
print("Inspector bounded drain, partial write recovery, final loss and live state passed")
