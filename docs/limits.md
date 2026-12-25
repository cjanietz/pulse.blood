# Limits in the durable example

The [reference budgets](../http/limits.blood) are local to each process.
An actor is a principal within a tenant, across sessions and tabs.
Commands and stream joins use aligned one-second monotonic windows.
Two processes can admit twice each local allowance, including for a
single actor routed to both. The table gives simultaneous counts except
for the last two rows.

| Resource | Actor | Tenant | Process | Two processes |
|---|---:|---:|---:|---:|
| Retained and active pages | 24 | 80 | 128 | 256 |
| Attached streams | 8 | 40 | 64 | 128 |
| Reserved watch slots | 32 | 160 | 256 | 512 |
| Outstanding commands | 4 | 12 | 16 | 32 |
| Commands per second | 12 | 48 | 96 | 192 |
| Stream joins per second | 16 | 64 | 128 | 256 |

This board reserves four watch slots per attached screen, including
replacement attachments. A custom view with more interests needs a
matching reservation policy. Detached pages retain their mount charge
for 30 seconds. A never-attached page lasts five minutes. Sessions may
expire earlier. The example admits at most 128 active session records
and six fixed projections with up to 100 tasks per board. A single
writer runs per host. Its SQLite lock wait is 50 ms.

The reactor has 128 connection slots. A live queue holds 65,536 bytes
and each encoded event has a 49,152 byte limit. One blocked stream
times out after ten seconds. A parked HTTP response has a 131,072 byte
queue. At 64 attached streams the live queue ceiling is 4 MiB per host.
At most 128 parked responses would consume 16 MiB per host, sharing
the same slots. These figures exclude kernel buffers, HTML, page
models and allocation overhead. The browser holds at most 16 drafts
of 4,096 encoded bytes each and eight deferred roots of 65,536 UTF-8
bytes each. A full draft store restores the prior edit. A full deferred
queue requires explicit recovery with accepted drafts retained.

The host visits up to 128 subscription targets per turn, handles up to
64 feed records per poll and renders at most one batch per attached
screen per pass. The board has six roots and a 65,536 byte document
limit. Queued controls are capped at 16 per attachment. A failed
delivery closes that attachment. Polling, expiry and cancellation
continue under application throttling. Actor or tenant exhaustion
returns 429 and service exhaustion returns 503. Retry-After is one
second. Browser recovery owns one timer with jitter from 75% to 100%
of a doubling 250–5000 ms interval. It retries reads only.

Use the [policy tests](../tests/storage/policy.blood.example) to check
the defaults, equality, overflow, grace and counter release. The
[operational suite](deployment.md) holds a slow connection, fills the
remaining actor slots, bursts commands and requires quiet-board progress
and idle retirement within three seconds. The browser suite tests
composition at both draft and deferred limits. These are small reference
workloads. Size other applications separately.
