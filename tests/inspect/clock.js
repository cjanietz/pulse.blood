async () => {
  const { schedule, distribution, Mirror, decode } = PulseInspection;
  const ok = (v, name) => { if (!v) throw new Error(name); };
  let now = 0, pending = 0, timer, starts = [], release;
  const clock = {
    performance: { now: () => now },
    setTimeout: (callback, delay) => { timer = [callback, now + delay]; },
    clearTimeout: () => { timer = null; }
  };
  const loop = schedule(async () => {
    starts.push(now);
    ok(++pending === 1, "Concurrent read");
    await new Promise(done => { release = done; });
    pending--;
  }, clock);
  const settle = async () => { release(); await Promise.resolve(); await Promise.resolve(); };
  const fire = () => { const [fn, time] = timer; timer = null; now = time; fn(); };
  loop.start();
  now = 37;
  await settle();
  fire();
  now = 315;
  await settle();
  fire();
  now = 1250;
  loop.start();
  ok(!timer && pending === 1, "Busy poll");
  await settle();
  fire();
  loop.stop();
  await settle();
  ok(!timer && String(starts) === "0,250,500,1250", "Clock drift");
  const values = Array.from({length: 100}, (_, i) => String(i + 1)).reverse();
  const stats = distribution(values);
  ok(stats.count === 100 && stats.p50 === 50n && stats.p95 === 95n && stats.p99 === 99n &&
    stats.peak === 100n && distribution([]).p50 === undefined && distribution(["0"]).peak === 0n, "Distribution");
  const high = "9007199254740993";
  const meta = {version: 1, run: "7", high, floor: "9007199254740994", ns: "1", lost: "0", omitted: "0", retained: "120", reserved: "4194304",
    through: high, next: "0", stale: false, state: true, truncated: false, rows: [], boundary: "initial"};
  const mirror = new Mirror();
  await mirror.update(async () => meta);
  for (const bad of [{version: 2}, {run: "07"}, {next: "18446744073709551616"}, {rows: [[1, 2]]},
                     {retained: "4194305"}, {reserved: "4194305"}]) {
    let rejected = false;
    try { await mirror.update(async () => ({...meta, ...bad})); } catch (_) { rejected = true; }
    ok(rejected && mirror.data.through === high, "Unsafe transition");
  }
  const seq = "9007199254740994";
  const next = {...meta, state: false, boundary: "", high: seq, through: seq,
    rows: [["7", seq, "1", 1, "1", ...Array(10).fill("0")]]};
  await mirror.update(async () => next);
  ok(mirror.rows[0].seq === seq, "Wide cursor");
  let duplicate = false;
  try { await mirror.update(async () => next); } catch (_) { duplicate = true; }
  ok(duplicate && mirror.events.length === 1, "Duplicate event");
  return true;
}
