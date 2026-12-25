"""Interrupt an owned engine after it opens a real page and listener."""
import os
from pathlib import Path
import select
import signal
import socket
import subprocess
import sys
import tempfile
import time
from prerequisites import ROOT


def worker():
    from playwright.sync_api import sync_playwright
    sys.path.insert(0,str(ROOT/"tests/http"))
    from engine import launch

    def stop(*_):
        raise SystemExit(73)

    with socket.socket() as listener, sync_playwright() as pw, launch(pw) as browser:
        listener.bind(("127.0.0.1",0))
        listener.listen()
        assert browser.new_page().evaluate("1+1")==2
        signal.signal(signal.SIGTERM,stop)
        signal.signal(signal.SIGINT,stop)
        print(listener.getsockname()[1],flush=True)
        if sys.argv[1]!="pass":
            time.sleep(60)


def exercise(engine,action):
    with tempfile.TemporaryDirectory() as work:
        python = ROOT/".tools"/("browser" if engine=="chromium" else engine)/"bin/python"
        child = subprocess.Popen([python,"-B",__file__,action],start_new_session=True,
                                 env=dict(os.environ,PULSE_BROWSER=engine,TMPDIR=work),
                                 cwd=work,stdout=subprocess.PIPE)
        try:
            assert select.select([child.stdout],[],[],30)[0]
            assert child.stdout.readline().startswith(b"Browser ")
            assert select.select([child.stdout],[],[],30)[0]
            port = int(child.stdout.readline())
            if action=="timeout":
                try:
                    child.wait(.05)
                    raise AssertionError("Missing timeout")
                except subprocess.TimeoutExpired:
                    child.terminate()
            if action=="interrupt":
                child.send_signal(signal.SIGINT)
            assert child.wait(10)==(0 if action=="pass" else 73)
        finally:
            child.stdout.close()
            try:
                os.killpg(child.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            child.wait()
    assert not Path(work).exists()
    with socket.socket() as listener:
        listener.bind(("127.0.0.1",port))
    try:
        os.killpg(child.pid,0)
    except ProcessLookupError:
        return action
    raise AssertionError("Owned process group survived")


if __name__=="__main__":
    if len(sys.argv)>1:
        worker()
    else:
        results = {"firefox":exercise("firefox","pass")}
        for action in ("timeout","interrupt"):
            results["chromium"] = exercise("chromium",action)
            assert results=={"chromium":action,"firefox":"pass"}
        print("Browser interruption controls passed")
