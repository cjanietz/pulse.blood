"""Exercise the published runtime against the compiled Blood example."""
import signal
import traceback
from pathlib import Path
import sys
from playwright.sync_api import sync_playwright, expect

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "http"))
from native import server, seat, task
from browser_cases import interrupted, wire, correlation, fallback


def open_page(ctx, url, live=True):
    p = ctx.new_page()
    p.set_default_timeout(6000)
    if live:
        with p.expect_response("**/pulse-v1.js") as asset:
            p.goto(url)
        assert asset.value.body() == (HERE.parent / "assets/pulse.js").read_bytes()
        expect(p.locator("#connection")).to_have_text("Live")
    else:
        p.goto(url)
    return p


def click(page, label):
    page.get_by_role("button", name=label, exact=True).click()


def compete(browser, base):
    with browser.new_context() as a, browser.new_context() as b:
        x = open_page(a, base + seat)
        y = open_page(b, base + seat)
        nav = []
        replies = []
        for p in (x, y):
            p.on("framenavigated", lambda frame: nav.append(frame.url))
            p.on("response", lambda r: replies.append(r.status) if r.request.method == "POST" else None)
        for turn in range(2):
            held = []
            for p in (x, y):
                expect(p.locator("#connection")).to_have_text("Live")
                p.route("**/action", lambda route: held.append(route), times=1)
                with p.expect_request("**/action"):
                    click(p, "Reserve seat")
                expect(p.locator("#connection")).to_have_text("Saving…")
            assert len(held) == 2
            for route in held:
                route.continue_()
            for p in (x, y):
                expect(p.locator("#connection")).to_have_text("Live")
            assert sorted(replies[-2:]) == [204, 409]
            expect(x.get_by_text("Reserve seat")).to_have_count(0)
            owner, other = (x, y) if x.get_by_text("You have the seat.").count() else (y, x)
            expect(owner.get_by_text("You have the seat.")).to_be_visible()
            expect(other.get_by_text("Someone else has the seat.")).to_be_visible()
            expect(other.locator("form")).to_have_count(0)
            click(owner, "Release seat")
            for p in (x, y):
                expect(p.get_by_text("Reserve seat")).to_be_visible()
            click(other, "Reserve seat")
            expect(owner.get_by_text("Someone else has the seat.")).to_be_visible()
            click(other, "Release seat")
            expect(owner.get_by_text("Reserve seat")).to_be_visible()
        assert not nav
        with browser.new_context(java_script_enabled=False) as plain:
            p = open_page(plain, base + seat, False)
            with p.expect_response("**/action") as posted:
                with p.expect_request("**/action"):
                    click(p, "Reserve seat")
            assert posted.value.status == 303
            expect(x.get_by_text("Someone else has the seat.")).to_be_visible()
            click(p, "Release seat")
            expect(y.get_by_text("Reserve seat")).to_be_visible()


def tabs(browser, base):
    with browser.new_context() as ctx:
        a = open_page(ctx, base + task)
        b = open_page(ctx, base + task)
        sent = []
        a.on("request", lambda r: sent.append(r.post_data) if r.method == "POST" else None)
        field = a.get_by_label("Title")
        a.evaluate("window.list = document.querySelector('#pulse-1')")
        field.fill("")
        with a.expect_response("**/action") as invalid:
            field.press("Enter")
        assert invalid.value.status == 422
        expect(a.get_by_role("alert")).to_be_visible()
        assert a.evaluate("list === document.querySelector('#pulse-1')")
        expect(b.get_by_role("alert")).to_have_count(0)
        expect(b.get_by_label("Title")).to_have_value("Tea")
        field.fill("Coffee")
        click(a, "Rename")
        expect(b.get_by_role("heading")).to_have_text("Coffee")
        expect(a.get_by_role("alert")).to_have_count(0)
        click(a, "Complete")
        expect(b.get_by_text("Completed", exact=True)).to_be_visible()
        click(a, "Delete")
        expect(b.get_by_role("heading")).to_have_text("Deleted")
        assert len(sent) == 4 and all(body.count("event=") == 1 for body in sent)
        assert "event=complete" in sent[2] and "event=delete" in sent[3]


def lost_reply(browser, base):
    with browser.new_context() as ctx:
        p = open_page(ctx, base + seat)
        observed = []
        def drop(route):
            observed.append(route.request.method)
            assert route.fetch(max_retries=0).status == 204
            route.abort()
        p.route("**/action", drop)
        click(p, "Reserve seat")
        expect(p.locator("#connection")).to_contain_text("Response lost")
        expect(p.get_by_text("You have the seat.")).to_be_visible()
        expect(p.locator("#pulse-1")).to_have_attribute("data-revision", "4")
        assert observed == ["POST"]
        p.unroute("**/action")
        click(p, "Release seat")
        expect(p.get_by_text("Reserve seat")).to_be_visible()


def main():
    suites = [compete, tabs, interrupted, lost_reply, wire, correlation, fallback]
    if not suites:
        raise SystemExit("No browser journeys selected")
    # Raising out of Playwright's dispatcher greenlet can deadlock teardown.
    # Let the bounded current operation unwind, then close the browser normally.
    stopping = False

    def stop(*_):
        nonlocal stopping
        stopping = True

    with server() as base, sync_playwright() as pw:
        signal.signal(signal.SIGTERM, stop)
        signal.signal(signal.SIGINT, stop)
        browser = pw.chromium.launch(timeout=15000)
        try:
            assert browser.version == "145.0.7632.6"
            for suite in suites:
                if stopping:
                    raise SystemExit("Browser checks interrupted")
                print("Checking", suite.__name__, flush=True)
                try:
                    suite(browser, base)
                except Exception as error:
                    # Playwright traces may include private form fields.
                    frames = [f for f in traceback.extract_tb(error.__traceback__) if HERE in Path(f.filename).resolve().parents]
                    where = frames[-1] if frames else traceback.extract_tb(error.__traceback__)[0]
                    raise SystemExit(f"{suite.__name__} failed at {Path(where.filename).name}:{where.lineno} ({type(error).__name__})") from None
            if stopping:
                raise SystemExit("Browser checks interrupted")
            print(len(suites), "browser journeys passed")
        finally:
            browser.close()


if __name__ == "__main__":
    main()
