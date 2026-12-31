"""Exercise the actual board after a short write, backpressure and EPIPE."""
from http.client import HTTPConnection
from select import select
from socket import socketpair, SOL_SOCKET, SO_SNDBUF, SHUT_WR
import subprocess
from urllib.parse import urlsplit


def line(process):
    assert select([process.stdout], [], [], 5)[0], "Host blocked on capture"
    return process.stdout.readline().strip()


source, peer = socketpair()
with source, peer:
    source.setsockopt(SOL_SOCKET, SO_SNDBUF, 4096)
    peer.shutdown(SHUT_WR)
    with subprocess.Popen(["./server"], stdin=source, stdout=subprocess.PIPE, text=True) as host:
        source.close()
        try:
            assert line(host) == "blocked"
            peer.close()
            url = urlsplit(line(host))
            assert url.hostname == "127.0.0.1" and url.port
            conn = HTTPConnection(url.hostname, url.port, timeout=3)
            try:
                conn.request("GET", url.path)
                response = conn.getresponse()
                assert response.status == 200 and b"Task board" in response.read()
            finally:
                conn.close()
            assert host.poll() is None
        finally:
            host.terminate()
            host.wait(5)
print("Inspector partial write, blocked peer, disconnect and board continuity passed")
