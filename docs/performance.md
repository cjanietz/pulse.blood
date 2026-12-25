# Performance and capacity

Follow [preparation](qualification.md#prepare), then run
`python3 -B tests/qualification/prerequisites.py run`. This checks storage,
reconciliation and production, including the single-effect writer crash,
missed wake, slow socket, heartbeat, expiry and rolling replacement cases.
An input change invalidates that evidence. Run `sh tests/performance.sh` and
`sh tests/load.sh` separately. Reports go to build/qualification.

## Timing contract

The [workload](../tests/qualification/workloads.json) uses three independent
release-process pairs for each backend. Start with Tea, Coffee and Milk,
edit Coffee without saving and alternate Complete and Reopen on Tea.
Each pair includes a plain control and a build with probes in the disposable
client. Separate process startup through listener readiness from first GET
through live readiness. Discard six warmups. The control measures ten
round trips. Compare its median with the instrumented median. File probes
and browser scheduling add real overhead.

For the memory app stamp the changed model when dispatch returns, before
stream flush. For SQLite stamp the return from the writer transaction
before handing off the result. Match each synthetic version to the
guard, visible action and preserved draft in the foreground page after two
animation frame callbacks. Time through the observer's return, including
automation overhead. A second viewer is observed at least 50 ms later in
warmup. Its result cannot substitute for the foreground sample.

Exchange fresh tokens with the Blood host before and after each run.
Intersect the monotonic nanosecond offset intervals. Both must include
zero, have width at most 12 ms and midpoint drift at most 5 ms. Retain the
intervals alongside the data. A timeout, backwards timestamp, missing
commit or incomplete count invalidates the run. Use nearest-rank p50, p95
and p99 and median absolute deviation within each warm run. Record attempts
including warmups. The durable series uses 30 paced observations per run
and is descriptive only.

Record decoded document bytes against Content-Length, actual roots against
DOM and snapshot counts, encoded POST body totals, decoded SSE data bytes
and raw and gzip asset sizes. Divide warm totals by successful writes for
per-action values. Idle traffic covers event data over 500 ms and excludes
transport headers and comments. Server RSS deltas in KiB are relative to a
listening process. Browser heap is a separate approximate byte reading.
Durable counters include render attempts, successful commits, queue peak,
feed lag and sampled late wake time. Render samples time frame construction.
Reconnect starts at attachment replacement and ends at restored Live.

## Reference decision

The [reviewed budget](../tests/qualification/baseline.json) covers the
Apple M4 Max arm64 Darwin 27 profile only. The first three 1,000-write
memory runs had p95 values of 37.27, 24.44 and 24.67 ms and 38.41, 39.83
and 39.41 writes/s. Allow one 60 Hz frame over the slowest p95 and 20%
below the lowest rate. Every measured run must pass. An unmatched machine
can collect observations but cannot approve this budget. Review new
measurements and the rationale separately before changing the baseline.

Keep whole-region updates with the current keyed editor protection.
These runs stayed within the selected latency envelope. The editing tests
retain focus, guard and composition while the script policy stays intact.
There is no measured reason yet to introduce a second DOM owner. A future
alternative must replay the same traces and compare bytes, timing, focus,
ordering and script handling.

## One-host load

Two release processes share a database and origin. Two browser profiles
watch the same board number in separate tenants. Count them separately
from 1, 10, 100 and 126 protocol clients. The last phase fills 64 streams
per process and expects 503 on the next join. Actor-level saturation
returns 429 in the production fixture. Healthy recipients must reach the
authoritative total within three seconds. Divide delivered projections by
elapsed seconds for fan-out throughput. Unrelated viewers retain their
own content. Stall reads during bursts, churn attachments, revoke a
session, then drain both processes. Check the per-stream 64 KiB queue
bound, combined RSS growth below 256 MiB and zero final gauges. This
exercise makes no multi-host or 128-browser claim.
