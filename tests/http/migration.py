"""Rehearse the same session before and after the ownership change."""
from playwright.sync_api import sync_playwright, expect
from native import server, seat
from engine import launch

with server() as base, sync_playwright() as pw, launch(pw) as browser:
    with browser.new_context(java_script_enabled=False) as plain:
        page = plain.new_page()
        page.goto(base+seat)
        form = page.locator("form")
        form.evaluate("""f => {
            f.setAttribute('hx-post',f.action);
            f.setAttribute('hx-target','#pulse-1');
            f.setAttribute('hx-swap','outerHTML');
        }""")
        with page.expect_response("**/action") as native:
            page.get_by_text("Reserve seat").click()
        assert native.value.status==303
        expect(page.get_by_text("Release seat")).to_be_visible()
        with browser.new_context(storage_state=plain.storage_state()) as live:
            enhanced = live.new_page()
            enhanced.goto(base+seat)
            expect(enhanced.locator("#connection")).to_have_text("Live")
            assert enhanced.locator("[hx-post],[hx-target],[hx-swap]").count()==0
            assert enhanced.locator("#pulse-1").count()==1
            with enhanced.expect_response("**/action") as post:
                enhanced.get_by_text("Release seat").click()
            assert post.value.status==204 and post.value.request.headers["pulse-live"]=="1"
            expect(enhanced.get_by_text("Reserve seat")).to_be_visible()
        page.reload()
        expect(page.get_by_text("Reserve seat")).to_be_visible()
print("Migration and native fallback passed")
