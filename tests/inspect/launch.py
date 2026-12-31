"""Activation, application isolation and independent teardown."""
from pathlib import Path
import socket
import subprocess
import sys
from urllib.parse import urlsplit
from support import board, call, expect, login, origin, process, read, request, wait_until

variant = sys.argv[1]
env = {"PULSE_INSPECT": "development", "PULSE_MODE": "demo", "PULSE_INSPECT_RUN": "7",
       "PULSE_KEY": "k"*32, "PULSE_REPORT": "1"}
for program in ("./server", "./inspector"):
    for values in (env, {**env, "PULSE_INSPECT_RUN": "0"}, {**env, "PULSE_INSPECT": "1"}):
        p = subprocess.run([program], env=values, stdin=subprocess.DEVNULL,
                           capture_output=True, timeout=5)
        expect(p.returncode == 2 and not p.stderr and p.stdout ==
               (b"Invalid Pulse inspection configuration\n" if program == "./server" else b""), "Bad activation")
    # A fully provisioned production proxy still cannot opt in on loopback.
    source, peer = socket.socketpair()
    with source, peer:
        prod = {**env, "PULSE_MODE": "production", "PULSE_PROXY": "p"*32, "PULSE_ORIGIN": "https://app.example"}
        for invalid in (prod, {**env, "PULSE_PROXY": "p"*32}, {**env, "PULSE_ORIGIN": "https://app.example"}):
            p = subprocess.run([program], env=invalid, stdin=source, capture_output=True, timeout=5)
            expect(p.returncode == 2 and b"http://" not in p.stdout, "Production refusal")
        source.close()
        expect(not peer.recv(1), "Premature diagnostic handshake")
expect(not Path("pulse.db").exists(), "Activation must precede application initialization")
for flag in ("0", "1"):
    source, peer = socket.socketpair()
    with source, peer, process("./server", source, {**env, "PULSE_INSPECT": "", "PULSE_REPORT": flag}) as host:
        source.close()
        base = origin(host)
        request(base, "/pulse-v1.js", headers={"Pulse-Inspect": "1", "Cookie": "inspect=1"})
        request(base, "/inspect", status=404)
        request(base, "/read", status=404)
        peer.settimeout(.18)
        try:
            peer.recv(1)
        except TimeoutError:
            pass
        else:
            raise AssertionError("Inspection unexpectedly opened")
        if variant == "durable":
            report = Path(str(urlsplit(base).port) + ".metrics")
            if flag == "1":
                wait_until(report.is_file)
            else:
                expect(not report.exists(), "Aggregate flag must remain independent")
with board(variant) as s:
    expect(s.base != s.viewer and s.server.pid != s.inspector.pid, "Separate loopback viewer")
    token = login(s)
    state = read(s, token)
    request(s.base, "/pulse-v1.css")
    s.inspector.kill()
    s.inspector.wait(3)
    request(s.base, "/pulse-v1.js")
    expect(s.server.poll() is None, "Host failed after diagnostic shutdown")
with board(variant) as s:
    token = login(s)
    s.server.terminate()
    s.server.wait(3)
    expect(s.inspector.wait(3) == 0, "Expired source must close inspector")
with board(variant, enabled=False) as s:
    for ext in ("css", "js"):
        expect(request(s.base, "/pulse-v1." + ext)[1] == Path("pulse." + ext).read_text(), "Asset changed")
    for route in ("/inspect", "/access", "/read", "/inspector.js", "/inspector.css"):
        request(s.base, route, status=404)
    expect(s.inspector is None, "Rollback left a viewer process")
print(f"Inspector {variant} activation, ordinary reporting, production refusal and independent shutdown passed")
