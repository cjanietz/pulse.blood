"""One loopback browser origin with deterministic routing and supervised children."""
from contextlib import contextmanager
from http.client import HTTPConnection, HTTPException
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import secrets
import select
import subprocess
import ssl
import threading
import time
from urllib.parse import urlsplit


class Relay(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def do_GET(self):
        site = self.server
        preferred = "B" if "owner=B" in self.headers.get("Cookie","") else "A"
        owner = site.force or preferred
        upstream = HTTPConnection("127.0.0.1", site.ports[owner], timeout=site.idle)
        headers = {k:v for k,v in self.headers.items()
                   if k.lower() not in ("connection","transfer-encoding","proxy-connection","forwarded","x-forwarded-host","pulse-proxy","x-forwarded-proto")}
        if site.proof:
            headers["Pulse-Proxy"] = site.proof
        body = self.rfile.read(int(headers.get("Content-Length",0)))
        self.close_connection = True
        if self.command == "POST":
            site.posts.append(owner)
        try:
            upstream.request(self.command,self.path,body or None,headers)
            reply = upstream.getresponse()
            self.send_response_only(reply.status)
            for k,v in reply.getheaders():
                if k.lower() not in ("connection","transfer-encoding","content-length"):
                    self.send_header(k,v)
            self.send_header("Connection","close")
            self.end_headers()
            if "text/event-stream" in reply.getheader("Content-Type",""):
                if site.buffer:
                    time.sleep(site.buffer)
                while line := reply.readline():
                    self.wfile.write(line)
                    self.wfile.flush()
            else:
                self.wfile.write(reply.read())
        except (HTTPException,OSError):
            pass
        finally:
            upstream.close()

    do_POST = do_GET


class Site(ThreadingHTTPServer):
    def __init__(self):
        super().__init__(("127.0.0.1",0),Relay)
        self.base = f"http://127.0.0.1:{self.server_port}"
        self.children = {}
        self.ports = {}
        self.proof = None
        self.force = None
        self.buffer = 0
        self.idle = 35
        self.posts = []
        self.env = dict(os.environ,PULSE_MODE="demo",PULSE_ORIGIN=self.base,PULSE_KEY=secrets.token_hex(32))

    def stop(self,name):
        proc = self.children.pop(name)
        with proc:
            if proc.poll() is None:
                proc.kill()
            proc.wait(timeout=4)

    def start(self,name,**extra):
        assert name not in self.children
        p = self.children[name] = subprocess.Popen(["./server"],stdout=subprocess.PIPE,
                                                   env={**self.env,**extra},text=True)
        try:
            assert select.select([p.stdout],[],[],6)[0], "startup timeout"
            url = urlsplit(p.stdout.readline().strip())
            assert url.hostname=="127.0.0.1" and url.port, "startup failure"
            self.ports[name] = url.port
        except BaseException:
            self.stop(name)
            raise
        return p.pid


@contextmanager
def hosts(tls=False,**options):
    with Site() as site:
        if tls:
            subprocess.run(["openssl","req","-x509","-newkey","rsa:2048","-nodes","-days","1",
                            "-subj","/CN=localhost","-keyout","key.pem","-out","cert.pem"],
                           check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=10)
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            context.load_cert_chain("cert.pem","key.pem")
            site.socket = context.wrap_socket(site.socket,server_side=True)
            site.base = site.base.replace("http:", "https:")
            site.proof = secrets.token_hex(32)
            site.env.update(PULSE_MODE="production",PULSE_PROXY=site.proof,PULSE_ORIGIN=site.base)
        thread = threading.Thread(target=site.serve_forever,daemon=True)
        thread.start()
        try:
            try:
                site.start("bad", PULSE_KEY="short")
            except AssertionError as error:
                assert "startup failure" in str(error) and not site.children
            else:
                raise AssertionError("invalid startup accepted")
            assert site.start("A",**options) != site.start("B",**options)
            yield site
        finally:
            for name in list(site.children):
                site.stop(name)
            site.shutdown()
            thread.join()
