// The only mutable data here belongs to one tab. Credentials stay in the
// controller closure. Observation identifiers never pass through Number.
globalThis.PulseInspection = (() => {
  "use strict";
  const kinds = ["","Page","Attached","Detached","Retired","Watch","Unwatch","Action","Decision","Response","Publication","Visit","Selected","Attempt","Rendered","Installed","Encoded","Push","Queue","Sync","Feed","Batch","Overflow","Failed","Loss","Health","Private","Invalidated","Ack","Discarded"];
  const fields = "run seq ns kind page connection root topic action publication refresh code value limit detail".split(" ");
  const unsigned = value => typeof value === "string" && /^(0|[1-9][0-9]{0,19})$/.test(value) && BigInt(value) <= 18446744073709551615n;
  const assert = ok => { if (!ok) throw new Error("Incompatible inspection data"); };
  const max = (a, b) => a > b ? a : b;
  const min = (a, b) => a < b ? a : b;
  const same = (e, f) => e.run === f.run && e.page === f.page && e.root === f.root && e.kind === f.kind &&
    (e.kind !== "Watch" || (e.topic === f.topic && e.connection === f.connection));
  const live = new Set(["Page", "Attached", "Watch", "Installed", "Rendered", "Failed", "Queue", "Feed", "Encoded", "Push"]);

  function decode(data) {
    assert(data.version === 1 && Array.isArray(data.rows) && data.rows.length <= 64 &&
      ["run", "floor", "high", "ns", "lost", "omitted", "through", "next", "retained", "reserved"].every(k => unsigned(data[k])) &&
      BigInt(data.retained) <= BigInt(data.reserved) && BigInt(data.reserved) <= 4194304n &&
      data.run !== "0" && BigInt(data.through) <= BigInt(data.high) && BigInt(data.floor) <= BigInt(data.high) + 1n &&
      ["", "initial", "loss", "evicted", "restart"].includes(data.boundary) &&
      ["stale", "state", "truncated"].every(k => typeof data[k] === "boolean"));
    const rows = data.rows.map(row => {
      assert(Array.isArray(row) && row.length === fields.length && row[0] === data.run && row[1] !== "0" &&
        Number.isInteger(row[3]) && kinds[row[3]] && row[3] !== 25 &&
        row.every((x, i) => i === 3 || unsigned(x)) && BigInt(row[1]) <= BigInt(data.through) && BigInt(row[2]) <= BigInt(data.ns));
      const event = Object.fromEntries(fields.map((key, i) => [key, i === 3 ? kinds[row[i]] : row[i]]));
      if (data.state) assert(live.has(event.kind));
      return event;
    });
    return { ...data, rows };
  }

  function project(rows, e) {
    if (["Retired", "Detached", "Unwatch", "Installed"].includes(e.kind)) {
      rows = rows.filter(r => {
        if (r.page !== e.page) return true;
        if (e.kind === "Retired") return false;
        if (e.kind === "Detached") return r.connection !== e.connection || !["Attached", "Watch", "Queue"].includes(r.kind);
        if (e.kind === "Unwatch") return r.kind !== "Watch" || r.root !== e.root || r.topic !== e.topic || r.connection !== e.connection;
        return r.kind !== "Failed" || r.root !== e.root;
      });
    }
    if (!live.has(e.kind) || (e.kind === "Push" && e.root === "0")) return rows;
    const i = rows.findIndex(old => same(old, e));
    if (i === -1) rows.push(e);
    else rows[i] = e;
    assert(rows.length <= 4096);
    return rows;
  }

  function ordered(rows, after, through) {
    let n = BigInt(after), ns = 0n;
    for (const e of rows) {
      assert(BigInt(e.seq) === ++n && BigInt(e.ns) >= ns);
      ns = BigInt(e.ns);
    }
    assert(n === BigInt(through));
  }

  class Mirror {
    constructor() {
      this.data = null;
      this.rows = [];
      this.events = [];
      this.start = 0n;
      this.boundary = "";
    }

    clear() {
      this.start = BigInt(this.data?.through ?? 0);
      this.events = [];
      this.boundary = "Cleared in this viewer";
    }

    // Only expose a fully checked cut. If its suffix disappears while
    // paging, abandon the draft and use the newer boundary on the next read.
    async update(read) {
      const current = this.data;
      const request = body => read(body).then(decode);
      let head = await request(current ? ["after", current.run, current.through, current.lost].join(" ") : "open");
      const target = BigInt(head.high);
      let rows = this.rows.slice(), events = this.events.slice(), start = this.start;
      let boundary = this.boundary;
      if (head.state) {
        const restart = current && head.run !== current.run;
        if (restart) start = 0n;
        if (current) boundary = restart || head.boundary === "restart" ? "New run · previous links expired" :
          head.boundary === "loss" ? "Capture loss · state restored" : "History gap · state restored";
        let part = head;
        rows = part.rows.slice();
        while (part.next !== "0") {
          assert(BigInt(part.next) === BigInt(rows.length) && rows.length < 4096 && part.rows.length === 64);
          part = await request(["more", head.run, head.through, part.next].join(" "));
          if (part.boundary) throw new Error("State changed during transfer");
          assert(part.state && part.through === head.through && part.run === head.run && part.lost === head.lost);
          rows.push(...part.rows);
        }
        assert(rows.length <= 4096 && new Set(rows.map(e => e.seq)).size === rows.length);
        events = [];
        let before = BigInt(head.through);
        const first = max(BigInt(head.floor), start + 1n);
        while (before >= first && events.length < 4096) {
          const page = await request(["before", head.run, before, head.lost].join(" "));
          if (page.state || page.boundary) throw new Error("History changed during transfer");
          assert(page.run === head.run && page.lost === head.lost && BigInt(page.through) === before && page.rows.length);
          ordered(page.rows, before - BigInt(page.rows.length), before);
          events.unshift(...page.rows);
          before -= BigInt(page.rows.length);
        }
        events = events.filter(e => BigInt(e.seq) >= first).slice(-4096);
        if (BigInt(head.through) >= first) ordered(events, first - 1n, head.through);
      } else {
        assert(current && head.run === current.run && head.lost === current.lost && !head.boundary);
        let after = current.through;
        let ns = BigInt(current.ns);
        // Freeze the catch-up goal. A busy producer cannot keep this poll
        // open indefinitely, even if it writes faster than the browser.
        for (let page = 0; page < 64; page++) {
          assert(!head.state && head.run === current.run && head.lost === current.lost);
          ordered(head.rows, after, head.through);
          for (const e of head.rows) {
            assert(BigInt(e.ns) >= ns);
            ns = BigInt(e.ns);
            rows = project(rows, e);
          }
          events.push(...head.rows);
          after = head.through;
          if (BigInt(after) >= target || page === 63) break;
          assert(head.rows.length);
          head = await request(["after", head.run, after, head.lost].join(" "));
          if (head.state) throw new Error("History changed during transfer");
        }
        events = events.filter(e => BigInt(e.seq) >= BigInt(head.floor) && BigInt(e.seq) > start).slice(-4096);
      }
      // A response may describe a higher watermark than the last row in
      // this page. Its clock cannot be applied to the unconsumed suffix.
      const caught = head.through === head.high;
      const ns = caught ? head.ns : events.at(-1)?.ns ?? "0";
      this.rows = rows;
      this.events = events;
      this.data = { ...head, ns, caught, rows: undefined };
      this.boundary = boundary;
      this.start = start;
    }
  }

  function distribution(values) {
    const sorted = values.map(BigInt).sort((a, b) => a < b ? -1 : a > b ? 1 : 0);
    const at = p => sorted[Math.ceil(sorted.length * p / 100) - 1];
    return { count: sorted.length, p50: at(50), p95: at(95), p99: at(99), peak: sorted.at(-1) };
  }

  function measurements(events) {
    const sets = [
      ["Region render", "ns", e => e.kind === "Rendered" && e.code === "1"],
      ["View batch", "ns", e => e.kind === "Batch" && e.code === "3"],
      ["Frame batch", "ns", e => e.kind === "Batch" && e.code === "1"],
      ["Dispatch batch", "ns", e => e.kind === "Batch" && e.code === "2"],
      ["Worker", "ns", e => e.kind === "Decision" && e.limit === "1"],
      ["Installed HTML", "bytes", e => e.kind === "Installed", e => e.limit],
      ["Encoded data", "bytes", e => e.kind === "Encoded" && ["1", "2"].includes(e.code)],
      ["Unsent queue", "bytes", e => e.kind === "Queue" && e.limit !== "0"],
      ["Merged causes", "extra causes", e => e.kind === "Selected" && e.value !== "0",
        e => BigInt(e.value) + BigInt(e.limit) - 1n],
    ];
    return sets.map(([name, unit, test, read = e => e.value]) => {
      let matches = events.filter(test);
      if (name === "Merged causes") matches = [...new Map(matches.map(e => [e.refresh, e])).values()];
      const values = matches.map(read);
      const stats = distribution(values);
      return { name, unit, ...stats, total: values.reduce((n, v) => n + BigInt(v), 0n),
        peakEvent: matches.find(e => BigInt(read(e)) === stats.peak) };
    });
  }

  // At most one poll in flight. Pausing an outstanding read cancels the
  // scheduling generation, so resolving it cannot restart live mode.
  function schedule(read, clock = globalThis) {
    let timer, pending = false, running = false;
    const step = async () => {
      if (!running || pending) return;
      pending = true;
      const start = clock.performance.now();
      try { await read(); }
      finally {
        pending = false;
        if (running) timer = clock.setTimeout(step, Math.max(0, 250 - (clock.performance.now() - start)));
      }
    };
    return {
      start() { if (!running) { running = true; step(); } },
      stop() { running = false; clock.clearTimeout(timer); },
    };
  }
  return Object.freeze({ kinds, decode, project, Mirror, schedule, distribution, measurements, min, max });
})();
