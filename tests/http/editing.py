"""Deterministic event delivery and real two-writer integration."""
from playwright.sync_api import expect
from browser_cases import simulated
from board import board
from board_controls import live, visit, click, link, save, rows
from live import Stream
from urllib.parse import parse_qs


def mock(ctx,base):
    p = simulated(ctx,base+board+"?edit=2")
    p.evaluate("""() => {
        initialize();
        window.editor=()=>document.querySelector('#pulse-5 form');
        window.field=()=>editor().querySelector('[name=title]');
        window.frame=(id,rev,mutate)=> {
          const next=document.querySelector('#pulse-'+id).cloneNode(true);
          next.dataset.revision=String(rev);
          mutate?.(next);
          send('snapshot',{protocol:'1',build:'1',target:next.id,revision:String(rev),html:next.outerHTML});
        };
        window.change=(rev,version,title,request='')=>frame(5,rev,next=>{
          const form=next.querySelector('form');
          form.dataset.pulseCurrent=version;
          form.dataset.pulseLatest=title;
          form.dataset.pulseRequest=request;
          form.elements.namedItem('version').setAttribute('value',version);
          form.querySelector('[name=title]').setAttribute('value',title);
          next.querySelector('[data-pulse-review]')?.remove();
        });
        window.submit=()=>editor().requestSubmit();
    }""")
    return p


def signals(browser,base):
    with browser.new_context() as ctx:
        p = mock(ctx,base)
        field = p.get_by_label("Edit title")
        field.fill("Green tea")
        field.press("Enter")
        p.evaluate("submit(); ack(0); ack(0)")
        assert p.evaluate("posts.length") == 1
        expect(p.locator("#connection")).to_have_text("Saving…")
        field.fill("Green tea bags")
        p.evaluate("field().setSelectionRange(2,7,'backward');posts[0].finish()")
        p.evaluate("change(2,2,'Green tea');ack(0)")
        expect(field).to_have_value("Green tea bags")
        assert p.evaluate("[field().selectionStart,field().selectionEnd,field().selectionDirection]") == [2,7,"backward"]
        p.evaluate("submit(); posts[1].finish(409)")
        assert dict(p.evaluate("posts[1].pairs"))["version"] == "1"
        field.fill("later")
        p.evaluate("""send('ack',{protocol:'1',build:'1',request:posts[1].request,outcome:'409'});
          change(3,3,'Remote',posts[1].request)""")
        expect(field).to_have_value("later")
        expect(p.get_by_text("Feedback applies",exact=False)).to_be_visible()
        p.get_by_text("Review and resubmit").click()
        p.evaluate("submit();posts[2].finish()")
        expect(p.locator("#connection")).to_have_text("Saving…")
        p.evaluate("change(4,4,'later');ack(2);ack(2);change(5,5,'Another')")
        expect(field).to_have_value("Another")
        expect(p.locator("#pulse-5 input[name=version]")).to_have_value("5")
        field.fill("first")
        p.evaluate("submit();posts[3].finish(422)")
        field.fill("corrected")
        p.evaluate("""send('ack',{protocol:'1',build:'1',request:posts[3].request,outcome:'422'});
        change(6,5,'first',posts[3].request)""")
        expect(field).to_have_value("corrected")
        expect(p.get_by_text("Feedback applies",exact=False)).to_be_visible()
        p.evaluate("submit();posts[4].finish(400)")
        expect(p.locator("#connection")).to_have_text("Action rejected.")
        expect(field).to_have_value("corrected")
        for fault in ("no-http","no-ack","contradiction"):
            x = mock(ctx,base)
            x.clock.install()
            x.get_by_label("Edit title").fill("unsure")
            with x.expect_request("**/status?*"):
                x.evaluate("submit()")
                if fault != "no-http":
                    x.evaluate("posts[0].finish()")
                if fault == "no-http":
                    x.evaluate("ack(0)")
                if fault == "contradiction":
                    x.evaluate("send('ack',{protocol:'1',build:'1',request:posts[0].request,outcome:'409'})")
                x.clock.run_for(8500)
            expect(x.locator("#connection")).to_contain_text("Response lost")
            expect(x.locator("body")).to_have_attribute("data-stream-count","2")
            x.evaluate("initialize();ack(0);send('access-lost',{protocol:'1',build:'1'},sources[0])")
            assert x.evaluate("posts.length") == 1
            expect(x.get_by_label("Edit title")).to_have_value("unsure")
            x.close()


def controls(browser,base):
    with browser.new_context() as ctx:
        p = mock(ctx,base)
        p.evaluate("""editor().insertAdjacentHTML('beforeend',
          '<textarea id="notes" rows="2"></textarea><input type="checkbox" id="flag"><input type="file" id="upload">')""")
        p.get_by_label("Edit title").fill("local")
        p.locator("#flag").check()
        notes = p.locator("#notes")
        notes.fill("first\nsecond\nthird\nfourth")
        # Keep the active end in view. Firefox scrolls an offscreen caret
        # on the following paint, including when there was no replacement.
        p.evaluate("notes.setSelectionRange(9,15,'backward');notes.scrollTop=14")
        paint = "()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve(true))))"
        state = "[notes.selectionStart,notes.selectionEnd,notes.selectionDirection,notes.scrollTop]"
        p.evaluate(paint)
        assert p.evaluate(state) == [9,15,"backward",14]
        p.evaluate("""frame(5,2,n=>{n.querySelector('#notes').textContent='remote';n.querySelector('#flag').removeAttribute('checked')})""")
        expect(notes).to_be_focused()
        expect(notes).to_have_value("first\nsecond\nthird\nfourth")
        expect(p.locator("#flag")).to_be_checked()
        p.evaluate(paint)
        assert p.evaluate(state) == [9,15,"backward",14]
        p.evaluate("""window.original=notes;notes.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
          frame(5,3);frame(5,5);frame(5,4);frame(3,2,n=>n.textContent='neighbor')""")
        assert p.evaluate("notes===original")
        expect(p.locator("#pulse-3")).to_have_text("neighbor")
        p.evaluate("notes.dispatchEvent(new CompositionEvent('compositionend',{bubbles:true}))")
        expect(p.locator("#pulse-5")).to_have_attribute("data-revision","5")
        upload = p.locator("#upload")
        upload.set_input_files(dict(name="local.txt",mimeType="text/plain",buffer=b"secret"))
        assert p.evaluate("""() => {
          const original=upload;
          frame(5,6);
          let native=false;
          document.addEventListener('submit',e=>{native=!e.defaultPrevented;e.preventDefault()},{once:true});
          submit();
          return original===upload && upload.files.length===1 && native && !posts.length
        }""")
        upload.set_input_files([])
        expect(p.locator("#pulse-5")).to_have_attribute("data-revision","6")
        p.evaluate("""frame(5,7,n=>{n.querySelector('#notes').outerHTML='<input type=text id=notes value=remote>'})""")
        expect(notes).to_have_value("remote")
        p.evaluate("""frame(5,8,n=>{
          const f=n.querySelector('form'); f.dataset.pulseEditor='9';
          f.elements.namedItem('id').setAttribute('value','9');
          f.querySelector('[name=title]').setAttribute('value','other');
        })""")
        expect(p.get_by_label("Edit title")).to_have_value("other")
        x = mock(ctx,base)
        assert x.evaluate("""() => {
          const e=field();
          const type=(el,v)=>{el.value=v;el.dispatchEvent(new Event('input',{bubbles:true}))};
          const overhead=JSON.stringify([{id:e.id,type:e.type,value:''}]).length;
          type(e,'a'.repeat(4096-overhead));
          type(e,'b'.repeat(4097-overhead));
          if(e.value!=='a'.repeat(4096-overhead))return false;
          for(let i=3;i<=18;i++){
            const f=editor().cloneNode(true);
            f.id='pulse-5-f'+i;
            f.dataset.pulseEditor=String(i);
            f.elements.namedItem('id').value=i;
            editor().after(f);
            const el=f.querySelector('[name=title]');
            el.id='field'+i;
            type(el,'draft'+i);
            if((el.value==='draft'+i)!==(i<18))return false;
          }
          return e.value.startsWith('aa');
        }""")
        expect(x.locator("#connection")).to_contain_text("Draft limit")


def conflicts(browser,base):
    with browser.new_context() as alice, browser.new_context() as bob:
        a = visit(alice,base,"?edit=2")
        b = visit(bob,base,"?q=Coffee&edit=2")
        sibling = visit(bob,base,"?edit=2")
        mine = b.get_by_label("Edit title")
        mine.fill("Bob draft")
        b.get_by_label("New task").fill("Unsaved create")
        for version in [2,3]:
            a.get_by_label("Edit title").fill(f"Alice {version}")
            save(a,"Save")
            expect(b.locator("#pulse-5")).to_contain_text(f"Latest value: Alice {version}")
            expect(b.get_by_text("No matching tasks")).to_be_visible()
            expect(mine).to_have_value("Bob draft")
            b.get_by_text("Keep editing").click()
            expect(b.locator("#pulse-5 input[name=version]")).to_have_value(str(version-1))
            save(b,"Save",409)
            expect(b.locator("#pulse-5 [role=alert]")).to_have_text("Conflict")
            expect(sibling.locator("[role=alert]")).to_have_count(0)
            assert "Bob draft" not in sibling.content()
            b.get_by_text("Review and resubmit").click()
            expect(b.locator("#pulse-5 input[name=version]")).to_have_value(str(version))
        save(b,"Save")
        expect(a.get_by_label("Edit title")).to_have_value("Bob draft")
        expect(b.get_by_label("New task")).to_have_value("Unsaved create")
        expect(b.locator("#pulse-5 input[name=version]")).to_have_value("4")
        mine.fill("Discard")
        save(a,"Complete",n=1)
        b.get_by_text("Reload latest").click()
        expect(mine).to_have_value("Bob draft")
        expect(b.locator("#pulse-5 input[name=version]")).to_have_value("5")
        mine.fill("copy-deleted")
        with a.expect_request("**/action") as action:
            save(a,"Delete",n=1)
        assert parse_qs(action.value.post_data)["event"] == ["delete"]
        expect(a.locator("#results")).to_be_focused()
        expect(a.locator("#pulse-2 [role=status]")).to_contain_text("List updated")
        expect(b.get_by_label("Copy deleted draft")).to_have_value("copy-deleted")
        expect(b.get_by_text("Save",exact=True)).to_have_count(0)
        b.get_by_text("Discard draft").click()
        expect(b.get_by_label("Copy deleted draft")).to_have_count(0)
        rows(a,["Tea","Milk"])


def reconnect(browser,base):
    with browser.new_context() as a, browser.new_context() as b:
        x = visit(a,base,"?edit=2")
        y = visit(b,base,"?edit=2")
        field = x.get_by_label("Edit title")
        field.fill("during-disconnect")
        held = []
        x.route("**/status?*",lambda r:held.append(r),times=1)
        old = x.locator("body").get_attribute("data-mount")
        cookie = "pulse="+a.cookies()[0]["value"]
        with x.expect_request("**/status?*"):
            replacement = Stream(base,cookie,{"mount":old},path=board,regions=6)
        y.get_by_label("Edit title").fill("Peer")
        save(y,"Save")
        replacement.close()
        held.pop().continue_()
        live(x)
        rows(x,["Tea","Peer"])
        expect(field).to_have_value("during-disconnect")
        expect(x.locator("#pulse-5 input[name=version]")).to_have_value("1")
        expect(x.get_by_text("Keep editing")).to_be_visible()
        assert old == x.locator("body").get_attribute("data-mount")
        # Keep probes offline across the real 30-second grace window.
        def offline(route):
            route.abort()
        x.route("**/status?*",offline)
        with x.expect_request("**/status?*"):
            replacement = Stream(base,cookie,{"mount":old},path=board,regions=6)
        replacement.close()
        x.wait_for_timeout(31500)
        with x.expect_response("**/status?*",timeout=12000) as probe:
            x.unroute("**/status?*",offline)
        assert probe.value.status == 409, probe.value.status
        x.get_by_text("Open a fresh page").click()
        live(x)
        assert old != x.locator("body").get_attribute("data-mount")
        expect(field).to_have_value("Peer")
        x.get_by_text("Restore draft").click()
        expect(field).to_have_value("during-disconnect")
        expect(x.locator("#pulse-5 input[name=version]")).to_have_value("1")
        expect(y.get_by_label("Edit title")).to_have_value("Peer")


def privacy(browser,base):
    with browser.new_context() as a:
        x = visit(a,base,"?edit=2")
        messages = []
        x.on("console",lambda msg:messages.append(msg.text))
        secret = "sentinel-draft-739"
        x.get_by_label("Edit title").fill(secret)
        link(x,"Next")
        x.get_by_text("Restore draft").click()
        live(x)
        expect(x.get_by_label("Edit title")).to_have_value(secret)
        x.locator("#search").fill("Milk")
        expect(x.get_by_text("Restore draft")).to_be_visible()
        rows(x,["Milk"])
        x.get_by_text("Restore draft").click()
        expect(x.get_by_label("Edit title")).to_have_value(secret)
        assert secret not in x.evaluate("JSON.stringify([localStorage,sessionStorage,history.state,location.href,document.cookie])")
        assert secret not in str(messages)
        dialogs = []
        def accept(dialog):
            dialogs.append(dialog.type)
            dialog.accept()
        x.on("dialog",accept)
        x.reload()
        live(x)
        assert "beforeunload" in dialogs
        expect(x.get_by_label("Edit title")).to_have_value("Coffee")
        expect(x.get_by_text("Restore draft")).to_have_count(0)
        x.get_by_label("Edit title").fill(secret)
        x.evaluate("window.dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
        expect(x.locator("#pulse")).to_be_hidden()
        a.clear_cookies()
        visit(a,base)
        x.evaluate("window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
        expect(x.locator("#connection")).to_contain_text("Access lost")
        expect(x.locator("#pulse")).to_be_empty()
        m = mock(a,base)
        m.get_by_label("Edit title").fill(secret)
        m.evaluate("""submit(); field().dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
            change(2,2,'hidden');send('access-lost',{protocol:'1',build:'1'});
            posts[0].finish();ack(0);send('snapshot',{protocol:'1',build:'1',target:'pulse-5',revision:'3',html:'late'})""")
        expect(m.locator("#pulse")).to_be_empty()
        assert secret not in m.content()


def race(browser,base):
    with browser.new_context() as a, browser.new_context() as b:
        pages = [visit(ctx,base,"?edit=2") for ctx in (a,b)]
        sibling = visit(b,base,"?edit=2")
        held, codes = [], []
        for i,p in enumerate(pages):
            p.route("**/action",lambda r:held.append(r),times=1)
            p.on("response",lambda r:codes.append(r.status) if r.request.method=="POST" else None)
            p.get_by_label("Edit title").fill(f"winner {i}")
            with p.expect_request("**/action"):
                click(p,"Save")
        for r in held:
            r.continue_()
        for p in pages:
            live(p)
        assert sorted(codes)==[204,409]
        loser = next(p for p in pages if p.locator("#pulse-5 [role=alert]").count())
        winner = 1-pages.index(loser)
        for p in pages+[sibling]:
            rows(p,["Tea",f"winner {winner}"])
        expect(loser.get_by_label("Edit title")).to_have_value(f"winner {1-winner}")
        expect(sibling.locator("[role=alert]")).to_have_count(0)
        bob = pages[1]
        if loser == bob:
            bob.get_by_text("Reload latest").click()
        field = bob.get_by_label("Edit title")
        field.fill("Lost reply")
        lost, attempts = [], []
        bob.on("request", lambda r: attempts.append(True) if r.method == "POST" else None)
        bob.route("**/action",lambda r:lost.append(r),times=1)
        with bob.expect_request("**/action"):
            click(bob,"Save")
        field.fill("private newer text")
        field.evaluate("e=>e.setSelectionRange(3,5)")
        assert lost[0].fetch().status == 204
        lost[0].abort()
        expect(bob.locator("#connection")).to_contain_text("Response lost")
        for p in pages+[sibling]:
            rows(p,["Tea","Lost reply"])
        expect(bob.get_by_text("Keep editing")).to_be_visible()
        expect(field).to_have_value("private newer text")
        state = field.evaluate("e=>[e.selectionStart,e.selectionEnd,e===document.activeElement]")
        assert state == [3,5,True], state
        assert "private newer text" not in sibling.content() and len(attempts)==1


def limits(browser,base):
    with browser.new_context() as ctx:
        x=mock(ctx,base)
        x.get_by_label("Edit title").fill("accepted")
        x.evaluate("""() => {
            field().dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
            frame(5,2,n=>n.append('é'.repeat(32768)));
        }""")
        expect(x.get_by_text("Open a fresh page")).to_be_visible()
        expect(x.get_by_label("Edit title")).to_have_value("accepted")

        def extra(route):
            response=route.fetch()
            added=''.join(f'<div id="pulse-{i}" data-revision="1"></div>' for i in range(7,10))
            route.fulfill(response=response,body=response.text().replace("</main>",added+"</main>"))
        ctx.route("**/boards/7?edit=2",extra)
        y=mock(ctx,base)
        y.get_by_label("Edit title").fill("still here")
        y.evaluate("""() => {
            for(let i=1;i<=9;i++){
                const node=document.getElementById('pulse-'+i);
                node.dispatchEvent(new CompositionEvent('compositionstart',{bubbles:true}));
                frame(i,2);
                if (i<9 && sources[0].closed) throw Error("early cutoff");
            }
        }""")
        expect(y.get_by_text("Open a fresh page")).to_be_visible()
        expect(y.get_by_label("Edit title")).to_have_value("still here")

        z=mock(ctx,base)
        assert z.evaluate("""() => {
            const delays=[];
            window.setTimeout=(_,ms)=>delays.push(ms);
            sources[0].onerror();
            sources[0].onerror();
            return delays.length===1 && delays[0]>=188 && delays[0]<=250 && !posts.length;
        }""")
