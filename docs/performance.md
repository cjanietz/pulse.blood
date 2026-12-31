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
listening process. Read each live child's resident byte count directly with
macOS `proc_pidinfo` and divide by 1,024. Missing readings invalidate the
trial. Browser heap is a separate approximate byte reading.
Durable counters include render attempts, successful commits, queue peak,
feed lag and sampled late wake time. Render samples time frame construction.
Reconnect starts at attachment replacement and ends at restored Live.

## Reference decision

The [reviewed budget](../tests/qualification/baseline.json) covers Blood
0.0.25 with store e480e909, Chromium 145.0.7632.6 and Apple M4 Max arm64
on Darwin 27. On 28 December 2026 three fresh 1,000-write memory runs
gave p95 values of 24.835167, 24.726667 and 24.588333 ms and rates of
39.91, 39.99 and 39.88 writes/s. Independent technical review checked the
source, prerequisites, controls and raw samples before adoption. The three
30-write SQLite runs had p95 values of 44.12, 40.31 and 53.42 ms. They
are descriptive.

Allow one 60 Hz frame (16,666,667 ns) above the worst memory p95. Cap the
20 percent rate allowance at the original 7.69 writes/s, about 19.28%
of the new minimum. Each memory run must meet both limits of **41,501,834 ns
or less** and **32.19 writes/s or more**. The [historical 0.0.20 budget](../tests/qualification/baseline-0.0.20.json)
retains its p95 samples of 37.27, 24.44 and 24.67 ms and rates of 38.41,
39.83 and 39.41 writes/s. It cannot qualify this toolchain.

Use `sh tests/performance.sh observe` for fresh observations and retain
the prerequisite, memory and durable reports with their exact source
before another run. After an input change, repeat the prerequisites.
Use `sh tests/performance.sh check` for an independent run against the
reviewed budget. A hosted observation or a different host cannot qualify
the reference profile. Budget review is separate from release approval.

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

## Inspector overhead

Use `sh tests/inspect.sh profile` after [preparation](qualification.md#prepare)
in a full checkout. From a public export, set `PULSE_INSPECT_CONTROL` to
an extracted copy of commit `77bb8769408b225749b92ce8b9e743ef08d19099`.
The [historical control](../tests/inspect/control.json) preserves its
original build hashes and release budget. The driver verifies the export
before making a private copy. It substitutes only three locks, four
manifests and the checked native HTML handoff in the HTTP adapter.
The [target manifest](../tests/inspect/target.json) pins all eight files,
the adjusted build and the reviewed budget. An absent or mismatched
control is inconclusive. The driver builds only the adjusted control and
candidate with the same Blood 0.0.25 compiler, store, lock inputs and assets. Disabled and enabled use one candidate
executable per backend. Enabled adds a separate service and one signed-in
Overview tab polling at 250 ms. Each trial starts new processes and
fresh board state. Mode order rotates once per round.

Read `build/inspector/paired.json` locally with `sh tests/inspect.sh profile-check`.
Run `sh tests/inspect.sh profile-controls` for arithmetic and rejection tests.
The private report contains the host profile, input digests, counts and
numeric samples. These measurements stay separate from the [release
budget](#reference-decision).

The same foreground Chromium workload alternates Complete and Reopen
while preserving a second task's draft. Measure from just before submitting
through the updated version, button, live connection and two animation
frames. Both endpoints use one driver monotonic clock. The interval
includes automation and frame scheduling. It starts before the server
commit, so the numbers cannot be substituted for commit latency. Discard
six warmups per trial. Measure 1,000 memory writes or 30 SQLite writes
with a 100 ms pause between SQLite writes. Throughput divides the warm
count by elapsed time including those pauses.

For each matched round, p95 cost is 100 × (candidate p95 / control p95 − 1).
Rate cost is 100 × (1 − candidate rate / control rate). A negative value
means the candidate was faster in that trial. Use unrounded values. Each
cost must stay strictly below its provisional target in **every** memory
round. SQLite is descriptive. A p95 or throughput range larger than 20%
of that mode's median across rounds flags the comparison as unstable.
The check measures variability and provides no statistical confidence bound.
Missing controls, incomplete samples, unreliable clocks, mismatched
outcomes, missing actions, dropped detail or a reader gap make the result
inconclusive. Ordinary eviction after the reader consumes a row is fine.

### Blood 0.0.25 measurements on 28 December 2026

All three memory rounds met both provisional targets on Apple M4 Max,
Darwin 27 arm64 with Chromium 145.0.7632.6 and store e480e909. The
paired input digest was
`55f599e77a1a844e5cde0e04a761372eac38a5076d0349ee531ea2b5e6c74dac`.
The adjusted control build digest was
`12515ae9e2b2d2b4064c0b149e97bf28edfb5f89dc00a53d8219d2772281febe`.

| Backend | Inspector | p95 cost range | Rate cost range | Interpretation |
|---|---|---:|---:|---|
| Memory | Disabled | −1.219% to −0.052% | −0.191% to −0.018% | Both below 1% |
| Memory | Enabled | −1.683% to −1.538% | −0.240% to +0.034% | Both below 5% |
| SQLite | Disabled | −15.562% to +2.755% | −2.073% to +2.528% | Descriptive |
| SQLite | Enabled | −15.410% to +34.277% | −1.912% to +5.363% | Descriptive |

All 18 trials returned HTTP 204 for every write, including warmups.
Each memory trial had 1,006 successes and 3,024 snapshots. Each SQLite
trial had 36 successes and 114 snapshots. All six enabled trials captured
every action, decision and reply with no gaps, loss or truncation.
Negative costs in this sample do not establish a speedup. SQLite timing
varied considerably across runs, especially with inspection enabled.
These local measurements confer no release approval.

### Results on the development host

On 26 December 2026 the host was Apple M4 Max, Darwin 27 arm64, Blood
0.0.20 (9858feae, store c0ae8ad1) and Chromium 145.0.7632.6. Python
reported 42 ns resolution for `mach_absolute_time()`. The measured
candidate input digest was
`9ae51a125ab4b8cdc26d8af3d3c6efacfbc32a0646a668bc863fd23836ea6611`.

| Memory mode | Provisional target | p95 cost range | Rate cost range | Result |
|---|---|---:|---:|---|
| Disabled | Both below 1% | −0.590% to +0.177% | −0.151% to −0.002% | Met in all three pairs |
| Enabled | Both below 5% | −0.498% to +0.109% | −0.151% to +0.001% | Met in all three pairs |

Each memory row had 1,006 successful HTTP 204 writes and 3,024 snapshots.
Each SQLite row had 36 successful writes and 114 snapshots. These counts
include warmups and the six initial snapshots. Every enabled trial captured
all actions, decisions and responses with zero lost observations, omitted
causes, truncated state or reader gaps. The two other modes had no capture.
Trace bytes count the retained history and live rows in one projection.
The conservative reservation was 3,571,712 bytes per active trace.
RSS samples cover the board and viewer service at trial end. They exclude
Chromium and are separate from trace payload and reservation.

### In-memory board

| Round | Mode | p50 ms | p95 ms | p99 ms | Writes/s | p95 cost | Rate cost | RSS KiB host + viewer | Trace B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Control | 16.649 | 18.055 | 18.567 | 59.97 | — | — | 3136 + 0 | 0 |
| 1 | Disabled | 16.646 | 18.087 | 19.074 | 59.97 | +0.177% | -0.002% | 3232 + 0 | 0 |
| 1 | Enabled | 16.661 | 17.965 | 18.517 | 59.97 | -0.498% | +0.001% | 3872 + 3856 | 495120 |
| 2 | Disabled | 16.652 | 17.961 | 18.920 | 59.94 | -0.084% | -0.101% | 3232 + 0 | 0 |
| 2 | Enabled | 16.663 | 17.996 | 18.884 | 59.97 | +0.109% | -0.150% | 3872 + 3840 | 495120 |
| 2 | Control | 16.651 | 17.977 | 18.894 | 59.88 | — | — | 3136 + 0 | 0 |
| 3 | Enabled | 16.662 | 18.020 | 18.557 | 59.94 | -0.474% | -0.151% | 3872 + 3856 | 495120 |
| 3 | Control | 16.648 | 18.106 | 19.240 | 59.85 | — | — | 3136 + 0 | 0 |
| 3 | Disabled | 16.646 | 17.999 | 18.950 | 59.94 | -0.590% | -0.151% | 3232 + 0 | 0 |

The foreground tab is limited by animation frames. Differences smaller
than a frame are sensitive to scheduling. Three matched pairs on one
laptop cannot establish a general speedup or a production service level.

### SQLite board

| Round | Mode | p50 ms | p95 ms | p99 ms | Writes/s | p95 cost | Rate cost | RSS KiB host + viewer | Trace B |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | Control | 15.776 | 25.404 | 31.868 | 8.08 | — | — | 11888 + 0 | 0 |
| 1 | Disabled | 15.597 | 23.247 | 24.072 | 8.11 | -8.489% | -0.458% | 12016 + 0 | 0 |
| 1 | Enabled | 15.181 | 19.946 | 23.236 | 8.24 | -21.482% | -2.058% | 11920 + 3440 | 172320 |
| 2 | Disabled | 16.090 | 24.619 | 31.017 | 8.06 | +1.385% | +0.409% | 11872 + 0 | 0 |
| 2 | Enabled | 16.109 | 23.413 | 23.498 | 8.08 | -3.584% | +0.201% | 12544 + 3424 | 172320 |
| 2 | Control | 15.946 | 24.283 | 26.234 | 8.09 | — | — | 12000 + 0 | 0 |
| 3 | Enabled | 15.208 | 18.235 | 23.554 | 8.22 | -42.655% | -3.364% | 11904 + 3424 | 172320 |
| 3 | Control | 18.948 | 31.798 | 31.876 | 7.95 | — | — | 11872 + 0 | 0 |
| 3 | Disabled | 15.890 | 25.745 | 31.654 | 7.99 | -19.037% | -0.445% | 12080 + 0 | 0 |

SQLite p95 costs ranged from −19.037% to +1.385% disabled and −42.655% to −3.584%
enabled. Rate costs ranged from −0.458% to +0.409% disabled and −3.364% to +0.201%
enabled. The control p95 ranged from 24.283 to 31.798 ms.
These short, paced trials are descriptive only.
