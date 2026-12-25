"""Reproducible editor schedules. Diagnostics contain operations, never field values."""
from engine import launch
from dataclasses import dataclass
import random

from editing import mock


def schedule(seed):
    events = ["ack", "reply", "duplicate", "reattach", "frame:2", "frame:5", "frame:3", "frame:5"]
    random.Random(seed).shuffle(events)
    return ["edit", *events, "obsolete", "frame:4"]


@dataclass
class Model:
    revision: int = 1
    generation: int = 1
    pending: bool = True
    ack: bool = False
    reply: bool = False
    edited: bool = False

    def advance(self, event):
        if event.startswith("frame:"):
            self.revision = max(self.revision, int(event.split(":")[1]))
        elif event == "edit":
            self.edited = True
        elif event == "reattach":
            self.generation += 1
            self.pending = False
        elif event in ("ack", "duplicate"):
            self.ack = True
        elif event == "reply":
            self.reply = True
        if self.ack and self.reply:
            self.pending = False
        return [self.revision, self.generation, self.pending, self.edited, 1]


def replay(ctx, base, seed, inject=False):
    p = mock(ctx, base)
    try:
        model = Model()
        field = p.get_by_label("Edit title")
        field.fill("submitted")
        p.evaluate("submit()")
        for step, event in enumerate(schedule(seed)):
            if event == "edit":
                field.fill("ahead")
            elif event == "reattach":
                p.evaluate("sources[0].onerror()")
                p.locator('body[data-stream-count="2"]').wait_for(state="attached")
                p.evaluate("initialize()")
            elif event == "obsolete":
                p.evaluate("send('access-lost',{protocol:'1',build:'1'},sources[0])")
            elif event in ("ack", "duplicate"):
                p.evaluate("ack(0)")
            elif event == "reply":
                p.evaluate("posts[0].finish()")
            else:
                rev = int(event.split(":")[1])
                p.evaluate("r=>change(r,r,'other')", rev)
                if inject and rev == 5:
                    p.evaluate("document.getElementById('pulse-5').dataset.revision='4'")
            seen = p.evaluate("""() => [
              Number(document.getElementById('pulse-5')?.dataset.revision),
              sources.length, document.querySelector("#connection").textContent==="Saving…",
              document.querySelector('#pulse-5 [name=title]')?.value==='ahead', posts.length]""")
            if model.advance(event) != seen:
                return f"trace-v1 seed={seed} step={step} event={event}"
    finally:
        p.close()


def traces(browser, base):
    with browser.new_context() as ctx:
        import json
        from pathlib import Path
        seeds = json.loads((Path(__file__).parents[1]/"suites.json").read_text())["seeds"]
        assert seeds and len(set(seeds)) == len(seeds)
        for seed in seeds:
            error = replay(ctx, base, seed)
            if error:
                raise AssertionError(error)
        first = replay(ctx, base, 9, True)
        if not first or first != replay(ctx, base, 9, True):
            raise AssertionError("divergence control failed")
        print("Repeated injected divergence", first, flush=True)


if __name__ == "__main__":
    from native import server
    from playwright.sync_api import sync_playwright
    with server() as base, sync_playwright() as pw, launch(pw) as browser:
        traces(browser,base)
