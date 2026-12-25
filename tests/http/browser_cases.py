"""Browser-only fault injection. The shipped runtime has no test controls."""
from fixtures import load
from urllib.parse import parse_qsl
from playwright.sync_api import expect
from live import Stream
from native import seat, task


def interrupted(browser, base):
    with browser.new_context() as a, browser.new_context() as b:
        x = a.new_page()
        x.set_default_timeout(5000)
        x.goto(base + seat)
        expect(x.locator("#connection")).to_have_text("Live")
        nav, blocked = [], []
        x.on("framenavigated", lambda f: nav.append(f.url))
        x.route("**/status?*", lambda r: blocked.append(r), times=1)
        # Replacing the attachment forces the reactor to close the original TCP stream.
        cookie = "pulse=" + a.cookies()[0]["value"]
        mount = x.locator("body").get_attribute("data-mount")
        replacement = Stream(base, cookie, {"mount": mount})
        with x.expect_request("**/status?*"):
            expect(x.locator("#connection")).to_have_text("Reconnecting…")
        y = b.new_page()
        y.goto(base + seat)
        expect(y.locator("#connection")).to_have_text("Live")
        y.get_by_text("Reserve seat").click()
        expect(y.get_by_text("You have the seat.")).to_be_visible()
        expect(x.get_by_text("Reserve seat")).to_be_visible()
        replacement.close()
        blocked[0].continue_()
        expect(x.locator("#connection")).to_have_text("Live")
        expect(x.get_by_text("Someone else has the seat.")).to_be_visible()
        assert not nav
        y.get_by_text("Release seat").click()
        expect(x.get_by_text("Reserve seat")).to_be_visible()


# Deliver wire cases through the real runtime's EventSource listeners.
MOCK = """
window.sources = [];
window.EventSource = class extends EventTarget {
  constructor(url) { super(); sources.push(this); document.body.dataset.streamCount = String(sources.length); }
  close() { this.closed = true; }
};
window.send = (kind, fields, source = sources.at(-1)) => {
  const data = {...fields, mount:document.body.dataset.mount};
  source.dispatchEvent(new MessageEvent(kind, {data: JSON.stringify(data)}));
};
window.initialize = () => {
  const regions = [...document.querySelector('#pulse').children];
  for (const r of regions) {
    send('snapshot', {protocol:'1',build:'1',target:r.id,revision:r.dataset.revision,html:r.outerHTML});
  }
  send('ready', {protocol:'1',build:'1',attachment:'123',regions:regions.map(r=>r.id)});
};
window.posts = [];
const original = fetch;
window.fetch = (url, opts) => {
  if (opts.method !== 'POST') return original(url, opts);
  return new Promise(resolve => {
    const request = opts.headers['Pulse-Request-Id'];
    posts.push({request, pairs: [...opts.body], finish: (status=204) =>
      resolve(new Response(status===204?null:'NOT A SNAPSHOT',
        {status, headers:{'Pulse-Request-Id':request}}))});
  });
};
window.ack = n => send('ack',{protocol:'1',build:'1',request:posts[n].request,outcome:'204'});
window.submit = () => document.querySelector('form').requestSubmit();
"""


def simulated(ctx, url):
    p = ctx.new_page()
    p.set_default_timeout(4000)
    p.add_init_script(MOCK)
    p.goto(url)
    expect(p.locator("#connection")).to_have_text("Connecting…")
    return p


def wire(browser, base):
    sample = load()["snapshot-valid"]
    with browser.new_context() as ctx:
        p = simulated(ctx, base + task)
        p.add_script_tag(url=base + "/pulse-v1.js")
        p.evaluate("window.before = document.querySelector('#pulse-1'); initialize()")
        assert p.evaluate("sources.length === 1 && before === document.querySelector('#pulse-1')")
        expect(p.locator("#connection")).to_have_text("Live")
        p.get_by_label("Title").focus()
        p.evaluate("""cases => {
          const snap = cases[0].data;
          const root = document.querySelector('#pulse-1');
          sources[0].dispatchEvent(new MessageEvent('snapshot',
            {data: JSON.stringify({...snap,mount:'foreign'})}));
          if (root !== document.querySelector('#pulse-1')) throw Error('foreign frame');
          root.dataset.revision = '9007199254740992';
          send('snapshot',snap);
          const changed = document.querySelector('#pulse-1');
          if (root===changed || !changed.textContent.includes('forged')) throw Error('precision');
          send('snapshot',snap);
          send('snapshot',{...snap,revision:'4'});
          if (document.querySelector('#pulse-1')!==changed) throw Error('stale replacement');
          send('snapshot',{...snap,revision:'9007199254740994',
            html:'<div id="pulse-1" data-revision="9007199254740994"></div>'});
        }""", [sample])
        expect(p.locator("#pulse-1")).to_be_empty()
        expect(p.get_by_label("Title")).to_be_focused()
        # A malformed current frame starts a fresh read. Use a fresh page per case.
        for patch in [
            {"target": "pulse-3"}, {"revision": "-1"}, {"revision": "1.5"},
            {"revision": "18446744073709551616"}, {"revision": "02"},
            {"html": '<div id="pulse-1" data-revision="3"></div>'},
            {"html": sample["data"]["html"] + "<div></div>"},
            {"html": sample["data"]["html"].replace("Ä", "<script>bad()</script>")},
            {"html": sample["data"]["html"].replace("Ä", '<div data-revision="3"></div>')},
        ]:
            p.reload()
            assert p.evaluate("""f => {
                initialize();
                const original = document.querySelector('#pulse').innerHTML;
                send('snapshot', f);
                return document.querySelector('#pulse').innerHTML === original;
            }""", {**sample["data"], **patch})
        p.reload()
        p.evaluate("initialize(); dispatchEvent(new PageTransitionEvent('pagehide')); dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
        expect(p.locator("#pulse")).to_have_attribute("inert", "")
        expect(p.locator("body")).to_have_attribute("data-stream-count", "2")
        assert p.evaluate("sources.length===2 && sources[0].closed")
        p.evaluate("initialize(); send('access-lost',{protocol:'1',build:'1'},sources[0])")
        expect(p.locator("#connection")).to_have_text("Live")
        p.evaluate("send('access-lost',{protocol:'1',build:'1'})")
        expect(p.locator("#pulse")).to_be_empty()
        for patch in [{"build":"2"}, {"protocol":"2"}, {"mode":"fresh"}]:
            p.reload()
            p.evaluate("x => { initialize(); send('resync',x) }", {"protocol":"1","build":"1",**patch})
            expect(p.get_by_text("Open a fresh page")).to_be_visible()
            assert p.evaluate("sources[0].closed && document.querySelector('#pulse').inert")


def correlation(browser, base):
    with browser.new_context() as ctx:
        p = simulated(ctx, base + seat)
        p.evaluate("initialize(); submit(); submit()")
        assert p.evaluate("posts.length") == 1
        p.evaluate("ack(0)")
        expect(p.locator("#connection")).to_have_text("Saving…")
        p.evaluate("posts[0].finish()")
        expect(p.locator("#connection")).to_have_text("Live")
        p.evaluate("submit(); posts[1].finish(); ack(0)")
        expect(p.locator("#connection")).to_have_text("Saving…")
        p.evaluate("ack(1)")
        expect(p.locator("#connection")).to_have_text("Live")
        p.evaluate("submit(); posts[2].finish(403)")
        expect(p.locator("#connection")).to_have_text("Action rejected.")
        expect(p.get_by_text("Reserve seat")).to_be_visible()
        p.evaluate("submit(); posts[3].finish()")
        expect(p.locator("#connection")).to_contain_text("Response lost", timeout=10000)
        assert p.evaluate("posts.length") == 4
        p.reload()
        p.evaluate("""() => {
            initialize(); submit();
            window.nav = destination => send('navigate', {protocol:'1',build:'1',request:posts[0].request,destination});
            nav('//evil.test');
        }""")
        assert p.url == base + seat
        p.evaluate("nav('/tasks/1')")
        p.wait_for_url(base + task)


def compare_pairs(ctx, url, label):
    p = simulated(ctx, url)
    p.route("**/action", lambda route: route.fulfill(status=204))
    def submit():
        if label == "Enter":
            field = p.get_by_label("Title")
            field.fill("A+B & café")
            field.press("Enter")
        else:
            p.get_by_role("button", name=label, exact=True).click()

    # Firefox exposes the native request but no response for an intercepted
    # 204 navigation. The submitted fields are on the outgoing request.
    with p.expect_request("**/action") as native:
        submit()
    assert native.value.is_navigation_request()
    pairs = parse_qsl(native.value.post_data, keep_blank_values=True)
    p.evaluate("initialize()")
    submit()
    assert [tuple(pair) for pair in p.evaluate("posts[0].pairs")] == pairs
    p.close()


def fallback(browser, base):
    with browser.new_context() as ctx:
        p = simulated(ctx, base + seat)
        for label in ["Enter", "Complete", "Delete", "Reserve seat"]:
            compare_pairs(ctx, base + (seat if label == "Reserve seat" else task), label)
        for modification in ["", "f.method='get'", "f.enctype='multipart/form-data'",
                             "b.setAttribute('formaction','/other')"]:
            if modification:
                p.reload()
                p.evaluate("initialize()")
            assert p.evaluate("""() => {
                const f=document.querySelector('form'), b=f.querySelector('button');
                """ + modification + """;
                let native=false;
                document.addEventListener('submit',e=>{native=!e.defaultPrevented;e.preventDefault()},{once:true});
                f.requestSubmit(b);
                return native && !posts.length;
            }""")
        p = ctx.new_page()
        p.route("**/*.css", lambda r: r.abort())
        p.add_init_script("window.EventSource=undefined")
        p.goto(base + seat)
        with p.expect_response("**/action") as post:
            p.get_by_text("Reserve seat").click()
        assert post.value.status == 303
        p.get_by_text("Release seat").click()
