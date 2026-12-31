"""Operate the public inspector through accessible names in either pinned browser."""
from contextlib import contextmanager, closing
import re
import signal
import sys
import traceback
from playwright.sync_api import sync_playwright, expect
from support import ROOT, board, call, history, login, page, read, wait_until
from engine import launch, selected
from live import Stream
from privacy import Guard
from source import controlled


def button(scope, name):
    return scope.get_by_role("button", name=name, exact=True)


def view(tab, label):
    button(tab.get_by_role("navigation", name="Inspector views"), label).click()
    expect(tab.locator("#title")).to_have_text(label)
    expect(tab.locator("#title")).to_be_focused()


def focus(target):
    target.focus()
    target.press("Shift+Tab")
    target.page.keyboard.press("Tab")
    expect(target).to_be_focused()
    assert target.evaluate("el => el.matches(':focus-visible') && parseInt(getComputedStyle(el).outlineWidth) >= 2")


@contextmanager
def viewer(browser, s, code=0, clock=False):
    with browser.new_context() as context:
        errors = []
        observed = []
        guard = Guard()
        guard.private(*s.codes)
        tab = context.new_page()
        if clock:
            tab.clock.install()
        tab.on("pageerror", lambda _: errors.append("script"))
        tab.on("console", lambda msg: observed.append(msg.text))
        tab.on("request", lambda r: observed.append(r.url))
        tab.set_default_timeout(10000)
        tab.goto(s.viewer)
        access = tab.get_by_role("textbox", name="Access code")
        expect(access).to_be_visible()
        access.fill(s.codes[code])
        access.press("Enter")
        expect(tab.locator("#welcome")).to_be_hidden()
        expect(tab.locator("#sequence")).to_contain_text("Through", timeout=15000)
        expect(tab.locator("#code")).to_have_value("")
        assert not tab.evaluate("() => document.documentElement.scrollWidth > innerWidth")
        yield tab
        assert not errors, "Inspector script error"
        guard.inspect(observed)
        guard.inspect(tab.content())
        guard.inspect(context.storage_state())
        assert not context.cookies() and tab.evaluate("() => !localStorage.length && !sessionStorage.length")
        if tab.locator("#leave").is_visible():
            button(tab, "Sign out").click()
            expect(access).to_be_visible()
            expect(tab.locator("#records tr")).to_have_count(0)


def cursor(tab, n):
    expect(tab.locator("#sequence")).to_contain_text(f"Through #{n} ·", timeout=20000)


def deterministic(browser):
    with controlled() as (s, source):
        source.seed()
        with viewer(browser, s, clock=True) as a, viewer(browser, s, 1) as b:
            assert a.evaluate((ROOT / "tests/inspect/clock.js").read_text())
            cursor(a, source.seq)
            expect(a.locator("#summary")).to_contain_text("0 B unsent")
            expect(a.locator("#summary")).to_contain_text("Stale · last known positions")
            expect(a.locator("#source")).to_contain_text("Stale")
            view(a, "Regions")
            button(a, "List R3").click()
            detail = a.locator("#detail")
            for text in ("Revision 8", "Latest attempt failed", "HTML error", "0 ms", "Incomplete",
                         "2 known causes merged", "Durable feed", "External producer"):
                expect(detail).to_contain_text(text)
            view(a, "Performance")
            row = a.locator("#records tr").filter(has_text="Region render")
            assert row.locator("td").all_inner_texts()[1:] == ["2", "0 ms", "17 ms", "17 ms", "17 ms"]
            view(a, "Diagnostics")
            button(a, "PULSE-D001 · Region time").click()
            expect(detail).to_contain_text("17000000")
            button(detail, "Event 4").click()
            expect(detail).to_contain_text("Rendered #4")
            button(a, "Pause").click()
            source.record(3, 1, 2, code=1)
            source.flush()
            cursor(b, source.seq)
            view(b, "Topics")
            expect(b.locator("#records tr")).to_have_count(0)
            view(b, "Pages")
            expect(b.locator("#records")).to_contain_text("Retained")
            source.record(4, 1, code=1)
            source.flush()
            cursor(b, source.seq)
            expect(b.locator("#records tr")).to_have_count(0)
            view(b, "Timeline")
            b.get_by_label("Event kind").select_option("Rendered")
            expect(b.locator("#records tr")).to_have_count(2)
            button(b, "Reset filters").click()
            # Keep one reader current while the other is stopped across rollover.
            for _ in range(8):
                for i in range(520):
                    source.record(21, code=2, value=i)
                source.flush()
                cursor(b, source.seq)
                expect(b.locator("#records tr")).to_have_count(20)
            cursor(a, 14)
            expect(detail).to_contain_text("Rendered #4")
            button(a, "Resume").click()
            cursor(a, source.seq)
            expect(a.locator("#boundary")).to_contain_text("History gap")
            expect(detail).to_contain_text("Selection expired")
            assert "History gap" not in b.locator("#boundary").inner_text()
            view(a, "Diagnostics")
            button(a, "PULSE-D001 · Region time").click()
            expect(detail).to_contain_text("Evidence expired")
            assert not detail.locator("button[data-go]").count()
            source.record(1, page=777)
            source.flush()
            cursor(b, source.seq)
            button(b, "Clear history").click()
            expect(b.locator("#records tr")).to_have_count(0)
            view(b, "Pages")
            expect(b.locator("#records")).to_contain_text("Page P777")
            view(a, "Timeline")
            cursor(a, source.seq)
            expect(a.locator("#records tr")).to_have_count(20)
            independent = login(s, 2)
            status = read(s, independent)
            assert int(status["high"]) - int(status["floor"]) + 1 == 4096 and status["lost"] == "0"
            source.record(1, page=778)
            source.flush()
            cursor(b, source.seq)
            view(b, "Timeline")
            expect(b.locator("#records tr")).to_have_count(1)
            expect(b.locator("#records")).to_contain_text("Page P778")
            a.set_viewport_size({"width": 390, "height": 780})
            assert not a.evaluate("() => document.documentElement.scrollWidth > innerWidth")
            button(a, "Pause").click()
            a.clock.fast_forward(61000)
            expect(a.locator("#access-status")).to_contain_text("Session expired")
            expect(a.locator("#records tr")).to_have_count(0)
            expect(a.locator("#run")).to_be_empty()
            cursor(b, source.seq)
    print(selected(), "inspector clock gaps merged failures retention isolation and distributions passed", flush=True)


def navigate(browser):
    with board("memory") as s:
        user, first, _ = page(s.base, "/boards/7")
        peer, second, _ = page(s.base, "/boards/7?edit=2")
        with closing(Stream(s.base, user, first, "/boards/7", regions=6)) as a, \
             closing(Stream(s.base, peer, second, "/boards/7", regions=6)) as b, viewer(browser, s) as tab:
            expect(tab.locator("#summary")).to_contain_text("Unavailable")
            nav = tab.get_by_role("navigation", name="Inspector views")
            focus(button(nav, "Pages"))
            tab.keyboard.press("Enter")
            expect(tab.locator("#records tr")).to_have_count(2)
            links = tab.locator("#records button[data-go^='page:']")
            labels = links.all_inner_texts()
            assert len(set(labels)) == 2
            links.first.click()
            detail = tab.locator("#detail")
            expect(tab.locator("#subject")).to_be_focused()
            list_link = detail.get_by_role("button", name=re.compile("^List R"))
            own_list = list_link.inner_text()
            list_link.click()
            detail.get_by_role("button", name=re.compile("^Board T")).first.click()
            expect(detail).to_contain_text("4 active watches")
            lists = detail.get_by_role("button", name=re.compile("^List R"))
            sibling = next(name for name in lists.all_inner_texts() if name != own_list)
            button(detail, sibling).click()
            expect(detail).to_contain_text(labels[1])
            board_link = detail.get_by_role("button", name=re.compile("^Board T")).first
            focus(board_link)
            auth = {key: first[key] for key in ("mount", "csrf")}
            a.fields = dict(auth, event="complete", id=1, version=1)
            assert a.post() == 204 and a.read("ack")["outcome"] == "204"
            expect(detail).to_contain_text("Also refreshed")
            expect(board_link).to_be_focused()
            expect(detail).to_contain_text(own_list)
            decision = detail.get_by_role("button", name=re.compile("^Complete A")).first
            decision.click()
            expect(detail).to_contain_text("Committed")
            expect(detail).to_contain_text("HTTP 204")
            expect(detail).to_contain_text("4 eligible")
            expect(detail).to_contain_text("0 eligible")
            expect(detail).to_contain_text("Sender only")
            button(detail, sibling).click()
            expect(detail).to_contain_text("Snapshot ·")
            expect(detail).to_contain_text("Complete A")
            a.fields = dict(auth, event="create", title="")
            a.headers["Pulse-Request-Id"] = "case-two"
            assert a.post() == 422
            view(tab, "Actions")
            tab.get_by_label("Outcome").select_option(label="Validation")
            expect(tab.locator("#records tr")).to_have_count(1)
            tab.locator("#records button[data-go^='action:']").click()
            expect(detail).to_contain_text("Validation")
            expect(detail).to_contain_text("No linked publication")
            expect(detail).to_contain_text("Sender only")
            expect(detail).to_contain_text(labels[0])
            assert labels[1] not in detail.inner_text()
            view(tab, "Timeline")
            tab.get_by_label("Event kind").select_option("Watch")
            topics = tab.get_by_role("combobox", name="Topic", exact=True)
            topics.select_option(label=next(v for v in topics.locator("option").all_inner_texts() if v.startswith("Board T")))
            tab.get_by_role("combobox", name="Page", exact=True).select_option(label=labels[0].split()[-1])
            # The two original watches and their two successful replacements.
            expect(tab.locator("#records tr")).to_have_count(4)
            run = tab.locator("#run").inner_text().split()[-1]
            assert tab.locator("#records tr").evaluate_all("(rows,run) => rows.every(e=>e.dataset.run===run)", run)
            view(tab, "Diagnostics")
            tab.get_by_role("combobox", name="Rule", exact=True).select_option("2")
            tab.get_by_label("Threshold (bytes)").fill("1")
            button(tab, "Apply rule").click()
            expect(tab.locator("#records")).to_contain_text("PULSE-D002")
            tab.locator("#records button").first.click()
            expect(detail).to_contain_text("threshold 1 bytes")
            tab.locator("#detail button[data-go^='event:']").click()
            expect(detail).to_contain_text("Encoded #")
            b.close()
            view(tab, "Topics")
            expect(tab.locator("#records tr")).to_have_count(1)
            tab.locator("#records button").first.click()
            expect(detail).to_contain_text("2 active watches")
            assert sibling not in detail.inner_text()
    print(selected(), "inspector keyboard live graph private actions and evidence passed", flush=True)


def interrupted(*_):
    raise SystemExit(73)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, interrupted)
    signal.signal(signal.SIGINT, interrupted)
    try:
        with sync_playwright() as pw, launch(pw) as browser:
            if sys.argv[1:] != ["controlled"]:
                navigate(browser)
            if sys.argv[1:] != ["live"]:
                deterministic(browser)
    except Exception as error:
        # Keep HTML, locator text and command diagnostics out of retained output.
        lines = [str(f.lineno) for f in traceback.extract_tb(error.__traceback__) if f.filename == __file__]
        print(selected(), "inspector dashboard failed", type(error).__name__, *lines, file=sys.stderr)
        raise SystemExit(1) from None
