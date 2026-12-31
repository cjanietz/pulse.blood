"""Operate the public shell entry point in a private controlling terminal."""
import fcntl
import json
import os
from pathlib import Path
import pty
import re
from select import select
import signal
import socket
import subprocess
import tempfile
import termios
import time
from urllib.parse import urlsplit
from support import ROOT, call, expect, request


def session():
    # A non-interactive parent can inherit ignored Ctrl-C. The private
    # controlling terminal must deliver it to the real launcher.
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    os.setsid()
    fcntl.ioctl(0, termios.TIOCSCTTY, 0)


def exercise(variant):
    with tempfile.TemporaryDirectory() as work:
        master, slave = pty.openpty()
        env = dict(os.environ, TMPDIR=work, PULSE_MODE="demo")
        child = subprocess.Popen(["sh", "tools/inspect.sh", variant], cwd=ROOT, stdin=slave, preexec_fn=session,
                                 stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env)
        os.close(slave)
        try:
            terminal = b""
            deadline = time.monotonic() + 90
            while b"Press Ctrl+C" not in terminal:
                expect(child.poll() is None and time.monotonic() < deadline, "Launcher unavailable")
                if select([master], [], [], 1)[0]:
                    terminal += os.read(master, 2048)
            urls = re.findall(rb"http://127[.]0[.]0[.]1:[0-9]+", terminal)
            codes = re.findall(rb"[0-9a-f]{64}", terminal)
            expect(len(urls) == 2 and len(codes) == 6, "Missing private instructions")
            app, viewer = (url.decode() for url in urls)
            if variant == "durable":
                request(app, "/demo/11", status=303)
            else:
                request(app, "/boards/7")
            token = call(viewer, "/access", codes[0].decode())
            expect(json.loads(call(viewer, "/read", "open", token))["version"] == 1, "Diagnostic read")
            child.send_signal(signal.SIGINT)
            out = child.communicate(timeout=10)[0]
            expect(child.returncode == 0 and not any(code in out for code in codes + [token.encode()]),
                   "Interrupt cleanup or credential escape")
            for url in (app, viewer):
                with socket.socket() as sock:
                    expect(sock.connect_ex(("127.0.0.1", urlsplit(url).port)) != 0, "Listener survived stop")
            expect(not list(Path(work).glob("pulse-development.*")), "Development data survived stop")
        finally:
            os.close(master)
            if child.poll() is None:
                os.killpg(child.pid, signal.SIGTERM)
                child.wait(10)


if __name__ == "__main__":
    for variant in ("memory", "durable"):
        exercise(variant)
    print("Inspector terminal rehearsal and interruption cleanup passed")
