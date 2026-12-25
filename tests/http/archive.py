"""Blood-only extension, from the public patch and unchanged runtime."""
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
from native import server, request, page
from board_controls import visit, save, rows
from board import board


def archive(browser, base):
    assert request(base, "/pulse-v1.js")[1].encode() == Path("pulse.js").read_bytes()
    with browser.new_context() as alice, browser.new_context() as bob, browser.new_context(java_script_enabled=False) as plain:
        a = visit(alice,base)
        b = visit(bob,base,"?edit=2")
        archived = visit(alice,base,"?archived=1")
        field = b.get_by_label("Edit title")
        field.fill("unsaved")
        field.evaluate("e=>e.setSelectionRange(2,4)")
        expect(archived.get_by_text("No matching tasks")).to_be_visible()
        cookie, data, _ = page(base,board)
        data = dict(mount=data["mount"],csrf=data["csrf"],event="archive",id=1,version=2)
        request(base,board+"/action",cookie,data,status=409)
        save(a,"Archive")
        for p in (a,b):
            rows(p,["Coffee","Milk"])
            expect(p.locator("#pulse-3")).to_contain_text("0 of 2")
        rows(archived,["Tea"])
        expect(field).to_have_value("unsaved")
        expect(field).to_be_focused()
        assert field.evaluate("e=>[e.selectionStart,e.selectionEnd]") == [2,4]
        native = visit(plain,base,enhanced=False)
        save(native,"Archive",303,n=1)
        for p in (native,a,b):
            rows(p,["Coffee"])
        rows(archived,["Tea","Milk"])
        expect(archived.locator("#pulse-3")).to_contain_text("0 of 2")
        expect(field).to_have_value("unsaved")


if __name__ == "__main__":
    with sync_playwright() as pw, pw.chromium.launch() as browser, server() as base:
        archive(browser,base)
        print("Native and live Archive extension passed")
