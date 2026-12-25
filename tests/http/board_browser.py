"""Public journeys. Each case starts a fresh process with deterministic data."""
from engine import launch, require_journeys
import json
import time
import traceback
from pathlib import Path
from contextlib import contextmanager
from playwright.sync_api import sync_playwright, expect
from board import board
from native import server
from editing import signals, controls, conflicts, reconnect, privacy, race, limits
from board_controls import accessibility, navigation_control, live, visit, click, link, save, rows


class Meter:
    def __init__(self, p, mode):
        self.mode = mode
        self.tally = [0, 0, 0]
        self.cdp = None
        if p.context.browser.browser_type.name != "chromium":
            return
        self.cdp = p.context.new_cdp_session(p)
        self.cdp.send("Network.enable")
        self.cdp.on("Network.requestWillBeSent", self.request)
        self.cdp.on("Network.dataReceived", self.data)
        self.cdp.on("Network.eventSourceMessageReceived", self.event)
        p.on("response", self.document)

    def request(self, e):
        self.tally[0] += 1

    def data(self, e):
        self.tally[2] += e["dataLength"]

    def event(self, e):
        if e["eventName"] == "snapshot":
            self.tally[1] += 1

    def document(self, response):
        if response.status in [200,409,422] and response.headers.get("content-type","").startswith("text/html"):
            self.tally[1] += 6

    @contextmanager
    def step(self, label):
        start = time.monotonic()
        before = self.tally.copy()
        yield
        if self.cdp is None:
            return
        diff = [a-b for a,b in zip(self.tally,before)]
        print(json.dumps(dict(mode=self.mode, step=label, samples=1, requests=diff[0],
                              roots=diff[1], bytes=diff[2], ms=round((time.monotonic()-start)*1000))))


def journey(browser, base, enhanced):
    with browser.new_context(java_script_enabled=enhanced) as ctx:
        p = visit(ctx, base, enhanced=enhanced)
        meter = Meter(p, "live" if enhanced else "native")
        code = 204 if enhanced else 303
        with meter.step("invalid"):
            save(p,"Add",422)
            expect(p.get_by_label("New task")).to_have_attribute("aria-invalid","true")
        with meter.step("create"):
            p.get_by_label("New task").fill("private-sentinel")
            save(p,"Add",code)
            expect(p.locator("#pulse-3")).to_contain_text("0 of 4")
        with meter.step("page"):
            link(p,"Next")
            rows(p,["Milk","private-sentinel"])
            if enhanced:
                live(p)
        with meter.step("edit"):
            link(p,"Edit",1)
            expect(p.get_by_label("Edit title")).to_have_value("private-sentinel")
            if enhanced:
                live(p)
        with meter.step("rename"):
            p.get_by_label("Edit title").fill("Hot & cold")
            save(p,"Save",code)
            rows(p,["Milk","Hot & cold"])
        with meter.step("search"):
            p.get_by_label("Search tasks").fill("Hot & cold")
            if not enhanced:
                p.get_by_label("Search tasks").press("Enter")
            rows(p,["Hot & cold"])
            if enhanced:
                live(p)
        for label, count in [("Complete",1),("Reopen",0)]:
            with meter.step(label.lower()):
                save(p,label,code)
                expect(p.locator("#pulse-3")).to_contain_text(f"{count} of 4")
        with meter.step("delete"):
            save(p,"Delete",code)
            expect(p.get_by_text("No matching tasks")).to_be_visible()
        with meter.step("enter"):
            search = p.get_by_label("Search tasks")
            search.fill("")
            with p.expect_navigation():
                search.press("Enter")
            rows(p,["Tea","Coffee"])
            if enhanced:
                live(p)
        link(p,"Next")
        rows(p,["Milk"])
        if enhanced:
            live(p)
        with meter.step("clamp"):
            save(p,"Delete",code)
            rows(p,["Tea","Coffee"])
            expect(p).to_have_url(base+board+"?edit=4")
            if enhanced:
                live(p)
        p.reload()
        expect(p.locator("#pulse-3")).to_contain_text("0 of 2")


def navigation(browser, base):
    with browser.new_context() as ctx:
        p = ctx.new_page()
        p.set_default_timeout(5000)
        p.add_init_script("""window.streams=[]; window.EventSource=class extends EventSource {
          constructor(...args){super(...args);streams.push(this)}
        };""")
        p.goto(base+board)
        live(p)
        length = p.evaluate("history.length")
        link(p,"Next")
        rows(p,["Milk"])
        live(p)
        assert p.evaluate("history.length") == length + 1
        for action, expected in [(p.go_back,["Tea","Coffee"]), (p.go_forward,["Milk"])]:
            action()
            rows(p,expected)
            live(p)
            assert p.evaluate("streams.filter(s=>s.readyState!==2).length") == 1
        p.reload()
        live(p)
        rows(p,["Milk"])
        search = p.locator("#search")
        p.clock.install()
        p.clock.pause_at(p.evaluate("Date.now()+1000"))
        search.dispatch_event("compositionstart")
        search.evaluate("e=>e.value='Tea'")
        p.clock.fast_forward(500)
        rows(p,["Milk"])
        search.dispatch_event("compositionend")
        p.clock.fast_forward(299)
        rows(p,["Milk"])
        with p.expect_request("**/7?q=Tea"):
            p.clock.fast_forward(1)
        rows(p,["Tea"])
        live(p)
        expect(p).to_have_url(base+board+"?q=Tea")
        assert p.evaluate("history.length") == length + 1
        p.clock.resume()
        # Ignore abort to prove the generation check on its own.
        p.evaluate("""() => {const old=fetch; window.fetch=(url,opts)=>old(url,{...opts,signal:undefined})}""")
        held = []
        p.route("**/7?q=Milk", lambda r: held.append(r))
        with p.expect_request("**/7?q=Milk"):
            search.fill("Milk")
        search.fill("Coffee")
        rows(p,["Coffee"])
        live(p)
        mounted = p.locator("body").get_attribute("data-mount")
        with p.expect_response("**/7?q=Milk"):
            held[0].continue_()
        p.wait_for_load_state()
        rows(p,["Coffee"])
        assert p.locator("body").get_attribute("data-mount") == mounted
        expect(p).to_have_url(base+board+"?q=Coffee")
        def bad(r):
            res = r.fetch()
            r.fulfill(response=res, body=res.text().replace('data-build="1"','data-build="9"'))
        p.route("**/7?q=Tea",bad,times=1)
        search.fill("Tea")
        expect(p.get_by_text("Open requested page")).to_be_visible()
        assert p.locator("body").get_attribute("data-mount") == mounted
        rows(p,["Coffee"])
        p.route("**/7?q=fail",lambda r:r.abort())
        with p.expect_event("requestfailed"):
            search.fill("fail")
        rows(p,["Coffee"])
        search.fill("")
        with p.expect_navigation():
            search.press("Enter")
        live(p)
        assert p.evaluate("""() => {
          const a=document.querySelector('[data-pulse-nav]');
          let intercepted;
          document.addEventListener('click', e=>{intercepted=e.defaultPrevented;e.preventDefault()},{once:true});
          a.dispatchEvent(new MouseEvent('click',{bubbles:true,cancelable:true,ctrlKey:true}));
          return !intercepted;
        }""")
        search.evaluate("e=>e.form.removeAttribute('data-pulse-search')")
        search.fill("Milk")
        p.wait_for_timeout(400)
        rows(p,["Tea","Coffee"])
        search.evaluate("e=>e.form.dataset.pulseSearch='1'")
        p.route("**/7?q=deny",lambda r:r.fulfill(status=403))
        search.fill("deny")
        expect(p.locator("#pulse")).to_be_empty()


def collaboration(browser, base):
    with browser.new_context() as alice, browser.new_context() as bob, browser.new_context(java_script_enabled=False) as plain:
        a = visit(alice,base,"?edit=2")
        b = visit(bob,base,"?q=tea")
        sibling = visit(alice,base,"?edit=2")
        other = bob.new_page()
        other.goto(base+"/boards/8")
        live(other)
        untouched = other.locator("#pulse").inner_html()
        nav = []
        b.on("framenavigated",lambda f:nav.append(True))
        for title in ["tea one","tea two"]:
            a.get_by_label("New task").fill(title)
            save(a,"Add")
            expect(a.get_by_label("New task")).to_have_value("")
        rows(b,["tea one","tea two"])
        for title, expected in [("Green tea",["Green tea","tea one"]),("Coffee",["tea one","tea two"])]:
            a.get_by_label("Edit title").fill(title)
            save(a,"Save")
            rows(b,expected)
            expect(a.get_by_label("Edit title")).to_have_value(title)
            expect(a.locator("#pulse-5 input[name=version]")).to_have_value("2" if title=="Green tea" else "3")
        before = a.locator("#pulse-5").inner_html()
        native = visit(plain,base,enhanced=False)
        save(native,"Complete",303)
        expect(b.locator("#pulse-3")).to_contain_text("1 of 5")
        assert a.locator("#pulse-5").inner_html() == before
        untouched_list = a.locator("#pulse-2").inner_html()
        a.get_by_label("Edit title").fill("")
        save(a,"Save",422)
        expect(a.get_by_label("Edit title")).to_have_attribute("aria-invalid","true")
        assert untouched_list == a.locator("#pulse-2").inner_html()
        expect(sibling.locator("[role=alert]")).to_have_count(0)
        save(sibling,"Complete")
        expect(a.locator("#pulse-5")).to_contain_text("Record changed")
        a.get_by_label("Edit title").fill("secret")
        save(a,"Save",409)
        expect(a.locator("#pulse-5")).to_contain_text("Conflict")
        assert "secret" not in sibling.content()
        save(sibling,"Delete")
        native.reload()
        rows(native,["Coffee","Milk"])
        expect(b.locator("#pulse-3")).to_contain_text("1 of 4")
        assert not nav and untouched == other.locator("#pulse").inner_html()


def run():
    with sync_playwright() as pw, launch(pw) as browser:
        passed = []
        for mode in ("native", "live"):
            print("Journey", mode, flush=True)
            with server() as base:
                journey(browser, base, mode == "live")
            passed.append(mode)
        for case in (navigation_control, accessibility, navigation, collaboration, signals, controls, limits, conflicts, privacy, race, reconnect):
            print("Journey", case.__name__, flush=True)
            with server() as base:
                case(browser, base)
            passed.append(case.__name__)
        require_journeys("board", passed)


if __name__ == "__main__":
    try:
        run()
    except Exception as error:
        # Keep browser traces, query contents and protected field values out of CI.
        here = Path(__file__).resolve().parent
        frames = [f for f in traceback.extract_tb(error.__traceback__) if Path(f.filename).resolve().parent == here]
        last = frames[-1] if frames else traceback.extract_tb(error.__traceback__)[0]
        raise SystemExit(f"{last.name} failed at {Path(last.filename).name}:{last.lineno} ({type(error).__name__})") from None
