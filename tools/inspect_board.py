"""Run one private development pair. Neither child inherits the other's secrets."""
from contextlib import closing, contextmanager, ExitStack
from dataclasses import dataclass, field
import os
from pathlib import Path
import re
import secrets
from select import select
import signal
import socket
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlsplit


def provision():
    deadline = int(time.time() * 1000) + 3600000
    with closing(sqlite3.connect("pulse.db")) as db:
        db.executemany("insert or replace into sessions values(?,?,?,?,?,?)",
                       [(u, u, t, w, deadline, deadline)
                        for u, t, w in [(11, 1, 1), (21, 1, 1), (32, 2, 1), (43, 1, 0)]])
        db.commit()


def startup_line(child):
    if not select([child.stdout], [], [], 10)[0]:
        raise RuntimeError("Pulse development startup timed out")
    raw = child.stdout.readline(1024)
    if not raw.endswith(b"\n") or not raw.isascii():
        raise RuntimeError("Pulse development startup refused")
    return raw.decode("ascii").strip()


def origin(child):
    address = urlsplit(startup_line(child))
    if address.scheme != "http" or address.hostname != "127.0.0.1" or not address.port:
        raise RuntimeError("Pulse development listener unavailable")
    return f"http://127.0.0.1:{address.port}"


@contextmanager
def process(binary, stdin, env):
    # Unbuffered so waiting for a second line cannot overlook prefetched bytes.
    with subprocess.Popen([binary], stdin=stdin, env=env, stdout=subprocess.PIPE,
                          close_fds=True, bufsize=0) as child:
        try:
            yield child
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(3)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(3)


@dataclass
class Session:
    server: subprocess.Popen
    base: str
    inspector: subprocess.Popen = None
    viewer: str = ""
    codes: tuple = field(default=(), repr=False)


@contextmanager
def board(variant, *, enabled=True, reporting=False, binary="./server", service="./inspector",
          buffer=None, poll_ms=1000, key=None):
    if variant not in ("memory", "durable") or os.getenv("PULSE_MODE", "demo") != "demo":
        raise RuntimeError("Invalid Pulse inspection configuration")
    env = {"PULSE_MODE": "demo", "PULSE_REPORT": "1" if reporting else "0"}
    if variant == "durable":
        env.update(PULSE_KEY=key or secrets.token_hex(32), PULSE_POLL_MS=str(poll_ms))
    with ExitStack() as stack:
        source = subprocess.DEVNULL
        if enabled:
            run = str(secrets.randbelow(2**64 - 1) + 1)
            activation = {"PULSE_MODE": "demo", "PULSE_INSPECT": "development", "PULSE_INSPECT_RUN": run}
            source, peer = socket.socketpair()
            stack.enter_context(source)
            stack.enter_context(peer)
            peer.shutdown(socket.SHUT_WR)
            if buffer:
                source.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, buffer)
            env.update(activation)
        host = stack.enter_context(process(binary, source, env))
        if enabled:
            source.close()
        session = Session(host, origin(host))
        if enabled:
            viewer = stack.enter_context(process(service, peer, activation))
            peer.close()
            session.inspector = viewer
            session.viewer = origin(viewer)
            codes = startup_line(viewer).split()
            if session.viewer == session.base or len(codes) != 6 or len(set(codes)) != 6 or not all(
                    re.fullmatch("[0-9a-f]{64}", code) for code in codes):
                raise RuntimeError("Invalid Pulse inspector startup")
            session.codes = tuple(codes)
        if variant == "durable":
            provision()
        yield session


def interrupted(*_):
    raise SystemExit(1)


def main(variant):
    for sig in (signal.SIGHUP, signal.SIGTERM, signal.SIGINT):
        signal.signal(sig, interrupted)
    # The shell makes the private workspace. Never initialize a caller's database.
    if not Path(".pulse-development").is_file() or Path("pulse.db").exists():
        raise SystemExit("A fresh development workspace is required")
    with open("/dev/tty", "w", encoding="utf-8") as terminal, board(variant) as session:
        path = "/demo/11" if variant == "durable" else "/boards/7"
        print(f"Board    {session.base}{path}\nInspector    {session.viewer}/", file=terminal)
        print("One-time codes expire in 2 minutes. Use one per viewer.", file=terminal)
        print(*session.codes, sep="\n", file=terminal)
        print("Press Ctrl+C to stop the board and inspector.", file=terminal, flush=True)
        session.server.wait()


if __name__ == "__main__":
    try:
        main(sys.argv[1])
    except (OSError, RuntimeError, sqlite3.Error):
        raise SystemExit("Unable to start private development pair. Use a controlling terminal and demo mode.") from None
