"""Feed the same frames to a real EventSource, including incomplete network writes."""
from engine import launch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading

from playwright.sync_api import sync_playwright, expect
from fixtures import load

ASSET = (Path(__file__).resolve().parents[2] / "assets/pulse.js").read_bytes()
FORM = '<form id="pulse-1-f1" method="post" action="/test/action"><input name="mount" value="1-1"><input name="event" value="save"></form>'
INITIAL = f'<div id="pulse-1" data-revision="1">{FORM}</div>'
PAGE = f"""<!doctype html><meta charset=utf-8><body data-page="/test" data-build="1"
 data-protocol="1" data-mount="1-1"><main id="pulse">{INITIAL}</main><p id="connection"></p>
<script>
window.received=[];
window.EventSource=class extends EventSource {{
  constructor(url) {{
    super(url);
    for(const k of ['snapshot','ready','ack','navigate','resync','access-lost'])
      this.addEventListener(k,e=>received.push([k,e.data]));
  }}
}};
crypto.randomUUID=()=>'1';
</script><script src="/runtime"></script>""".encode()


def event(kind, data):
    raw = data if isinstance(data, bytes) else json.dumps(data, ensure_ascii=False).encode()
    return b"event: " + kind.encode() + b"\ndata: " + raw + b"\n\n"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length']))
        self.server.posts.append(self.headers.get('Pulse-Request-Id'))
        self.send_response(204)
        self.send_header('Pulse-Request-Id', '1')
        self.end_headers()

    def do_GET(self):
        if self.path.startswith('/test/events?'):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.end_headers()
            if self.server.truncated:
                self.server.truncated = False
                self.wfile.write(self.server.initial + self.server.payload[:-1])
                return
            self.wfile.write(self.server.initial)
            if self.server.release.wait(6):
                self.wfile.write(self.server.payload)
                self.server.stop.wait(6)
            return
        mime, body = {'/runtime': ('application/javascript', ASSET),
                      '/': ('text/html', PAGE)}.get(self.path, ('text/plain', b'ok'))
        self.send_response(200)
        self.send_header('Content-Type', mime)
        self.end_headers()
        self.wfile.write(body)


def run_case(browser, case, ready):
    kind, outcome = case["kind"], case["browser"]
    snapshot = dict(protocol="1", build="1", mount="1-1", target="pulse-1", revision="1", html=INITIAL)
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as site, browser.new_context() as ctx:
        base = f"http://127.0.0.1:{site.server_port}"
        site.posts = []
        site.truncated = outcome == 'resume'
        site.release, site.stop = threading.Event(), threading.Event()
        site.initial = event('snapshot', snapshot)
        if kind != 'ready':
            site.initial += event('ready',ready)
        data = case.get("data", bytes.fromhex(case.get("hex", "")))
        site.payload = event(kind,data)
        if site.truncated:
            site.payload = event('snapshot',dict(snapshot,revision="2",
                html='<div id="pulse-1" data-revision="2">partial</div>'))
        worker = threading.Thread(target=site.serve_forever,args=(.02,))
        worker.start()
        try:
            p = ctx.new_page()
            p.set_default_timeout(4000)
            if outcome == "resume":
                p.add_init_script("""window.partial=false;
                    new MutationObserver(records=>{
                      for(const r of records)for(const n of r.addedNodes)
                        if(n.dataset?.revision==='2')partial=true
                    }).observe(document,{subtree:true,childList:true})""")
                p.route("**/status?*",lambda r:r.fulfill(status=200,body="resume"))
                p.goto(base)
                p.wait_for_function("received.length===4")
                assert not p.evaluate("partial")
                site.payload = event('snapshot',data)
                site.release.set()
                expect(p.locator('#pulse-1')).to_have_attribute('data-revision',data['revision'])
                assert not p.evaluate("partial") and not site.posts
                return
            p.goto(base)
            status = p.locator('#connection')
            root = p.locator('#pulse-1')
            if kind != 'ready':
                expect(status).to_have_text("Live")
            if kind in ('ack','navigate'):
                with p.expect_response('**/action'):
                    p.evaluate("document.forms[0].requestSubmit()")
                expect(status).to_have_text("Saving…")
            site.release.set()
            if outcome == "navigate":
                p.wait_for_url(base + "/seats/7")
            else:
                p.wait_for_function("n=>received.length===n",arg=2 if kind=='ready' else 3)
                actual_kind, raw = p.evaluate("received.at(-1)")
                assert actual_kind == kind
                if case['transport'] == 'json':
                    assert json.loads(raw) == data
                else:
                    assert raw == '\ufffd'
                if outcome == 'apply':
                    expect(root).to_have_attribute("data-revision", data["revision"])
                    assert root.text_content() == "Ä\nevent: forged"
                elif outcome == 'clear':
                    expect(p.locator('#pulse')).to_be_empty()
                else:
                    expect(root).to_have_attribute("data-revision","1")
                    if outcome == 'retire':
                        expect(status).to_contain_text("Open a fresh page")
                    elif outcome == 'recover':
                        expect(status).to_have_text("Reconnecting…")
                    elif outcome == 'ignore' and kind in ('ack','navigate'):
                        expect(status).to_have_text("Saving…")
                        assert p.url == base + "/"
                    else:
                        expect(status).to_have_text("Live")
            assert site.posts == (['1'] if kind in ('ack','navigate') else [])
        finally:
            site.stop.set()
            site.release.set()
            site.shutdown()
            worker.join()


def check(browser):
    cases = load()
    run_case(browser,dict(cases["snapshot-valid"],browser="resume"),cases["ready-valid"]["data"])
    print("Interrupted stream resumed without partial DOM")
    for key, case in cases.items():
        print('Wire',key,flush=True)
        run_case(browser,case,cases['ready-valid']['data'])


if __name__ == '__main__':
    with sync_playwright() as pw, launch(pw) as browser:
        check(browser)
