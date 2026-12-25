"""Interactions shared by the board and Archive browser journeys."""
from playwright.sync_api import expect
from board import board


def live(p):
    expect(p.locator("#connection")).to_have_text("Live")


def visit(ctx, base, query="", enhanced=True):
    p = ctx.new_page()
    p.set_default_timeout(5000)
    p.goto(base + board + query)
    if enhanced:
        live(p)
    return p


def click(p, name, n=0):
    p.get_by_role("button", name=name, exact=True).nth(n).click()


def link(p, name, n=0):
    p.get_by_role("link", name=name, exact=True).nth(n).click()


def save(p, name, code=204, n=0):
    with p.expect_response("**/action") as r:
        click(p, name, n)
    assert r.value.status == code, (name, r.value.status)
    if code in [204,409,422] and r.value.request.headers.get("pulse-live"):
        assert r.value.headers.get("content-length","0") == "0"
        live(p)


def rows(p, expected):
    expect(p.locator("#pulse-2 h3")).to_have_text(expected)
