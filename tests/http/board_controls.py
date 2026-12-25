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


def accessible_editor(p):
    field = p.get_by_role("textbox",name="Edit title",exact=True)
    if field.count() != 1:
        raise AssertionError("editor has no unique accessible name")
    return field


def accessibility(browser, base):
    with browser.new_context() as ctx:
        p = visit(ctx,base,"?edit=2")
        field = accessible_editor(p)
        for _ in range(24):
            p.keyboard.press("Tab")
            if field.evaluate("e=>e===document.activeElement"):
                break
        expect(field).to_be_focused()
        field.fill("")
        with p.expect_response("**/action") as result:
            p.keyboard.press("Enter")
        assert result.value.status == 422 and result.value.request.headers.get("pulse-live") == "1"
        live(p)
        expect(field).to_have_attribute("aria-invalid","true")
        expect(field).to_be_focused()
        expect(field).to_have_accessible_description("Use 1 to 100 bytes.")
        expect(p.locator("#pulse-5 [role=alert]")).to_have_text("Use 1 to 100 bytes.")
        expect(p.locator("#connection")).to_have_attribute("role","status")
        p.keyboard.press("Tab")
        expect(p.get_by_role("button",name="Save",exact=True)).to_be_focused()
        p.locator("#pulse-5 label").evaluate("label=>label.remove()")
        try:
            accessible_editor(p)
        except AssertionError as error:
            assert "accessible name" in str(error)
        else:
            raise AssertionError("missing label passed")


def same_document(p, identity):
    if p.evaluate("window.documentIdentity") != identity:
        raise AssertionError("unexpected full navigation")


def navigation_control(browser, base):
    with browser.new_context() as ctx:
        p = visit(ctx,base)
        identity = p.evaluate("window.documentIdentity=crypto.randomUUID()")
        save(p,"Complete")
        expect(p.locator("#pulse-3")).to_contain_text("1 of 3")
        same_document(p,identity)
        p.reload()
        live(p)
        try:
            same_document(p,identity)
        except AssertionError as error:
            assert "unexpected full navigation" in str(error)
        else:
            raise AssertionError("undetected reload")
