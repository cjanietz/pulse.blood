"""Run a prepared macOS verification command with only loopback traffic."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
import secrets
from select import select
import subprocess
import sys
import threading

ROOT = Path(__file__).resolve().parents[1]
FIREFOX = ROOT / ".tools/firefox/bin/python"
POLICY = """(version 1)
(allow default)
(deny network-outbound (remote ip "*:*"))
(allow network-outbound (remote ip "localhost:*"))"""
PROBE = "http://pulse-offline.invalid/check"
refused = threading.Event()


class RejectRemote(BaseHTTPRequestHandler):
    """No upstream sockets. Count only the deliberate control, never log URLs."""
    def do_GET(self):
        local = self.path == "/local"
        if self.path == PROBE:
            refused.set()
        self.send_response(200 if local else 403)
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_CONNECT = do_POST = do_GET

    def log_message(self, *_):
        pass


def probe():
    from playwright.sync_api import sync_playwright
    sys.path.insert(0, str(ROOT / "tests/http"))
    from engine import launch
    with sync_playwright() as pw, launch(pw) as browser:
        page = browser.new_page()
        local = page.goto(os.environ["PULSE_FIREFOX_PROXY"] + "/local")
        other = page.goto(PROBE)
        if local.status != 200 or other.status != 403:
            raise SystemExit("Firefox network control failed")


def run(argv):
    from runtime import verify_runtime
    verify_runtime()
    env = dict(os.environ, PULSE_OFFLINE="1", BLOOD_OFFLINE="1", BLOOD_GIT="/usr/bin/false",
               GIT_ALLOW_PROTOCOL="file", PULSE_BROWSER="firefox")
    prefix = ["sandbox-exec", "-p", POLICY]
    subprocess.run([*prefix, FIREFOX, "-B", "tests/browser_inputs.py", "test"], env=env, check=True)
    route = "/" + secrets.token_hex(24)
    args = [FIREFOX, "-m", "playwright", "run-server", "--host", "127.0.0.1", "--port", "0", "--path", route]
    with ThreadingHTTPServer(("127.0.0.1", 0), RejectRemote) as proxy:
        worker = threading.Thread(target=proxy.serve_forever, daemon=True)
        worker.start()
        env["PULSE_FIREFOX_PROXY"] = f"http://127.0.0.1:{proxy.server_port}"
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, text=True, env=env) as server:
            try:
                if not select([server.stdout], [], [], 20)[0]:
                    raise SystemExit("No local Firefox driver")
                endpoint = server.stdout.readline().strip().removeprefix("Listening on ")
                if not endpoint.endswith(route):
                    raise SystemExit("Unexpected Firefox driver")
                env["PULSE_FIREFOX_WS"] = endpoint
                subprocess.run([*prefix, FIREFOX, "-B", __file__, "--probe"], env=env, check=True)
                if not refused.is_set():
                    raise SystemExit("Missing Firefox proxy refusal")
                print("Firefox loopback accepted and reserved non-loopback request refused", flush=True)
                env["PULSE_BROWSER"] = os.environ.get("PULSE_BROWSER", "chromium")
                return subprocess.call([*prefix, *argv], env=env)
            finally:
                server.stdin.close()
                proxy.shutdown()
                worker.join()
                try:
                    server.wait(10)
                except subprocess.TimeoutExpired:
                    server.kill()


if __name__ == "__main__":
    if sys.argv[1:] == ["--probe"]:
        probe()
    elif sys.argv[1:] and Path.cwd() == ROOT:
        raise SystemExit(run(sys.argv[1:]))
    else:
        raise SystemExit("Run python3 -B tests/offline.py COMMAND ... from the prepared root")
