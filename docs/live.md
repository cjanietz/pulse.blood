# Live delivery

Run `sh tests/http.sh fetch` once. Run `sh tests/http.sh test` for the
adapter and shared [wire cases](../tests/http/frames.json), `sh tests/http.sh native`
for ordinary HTTP, `sh tests/http.sh live` for the concurrent loopback
race and `sh tests/http/pressure.sh` for the pinned reactor's deterministic
partial write, overflow and heartbeat tests. The last command builds only
the relevant upstream tests in a temporary workspace using the same cached
sources. No browser is needed.

## Wire contract v1

The checked document advertises protocol, build, mount and the canonical
page path. GET its /events?mount=M with the existing session. Every event
has a named SSE event type and one JSON data object. Protocol, build,
mount, counters and identifiers are strings. An unused string is empty
and an unused list is empty. The SSE id is a stream cursor only. Compare
revision as a canonical unsigned 64-bit decimal within one mount and target.

| Event | Fields and meaning |
|---|---|
| snapshot | target, revision, html containing exactly the checked root |
| ready | attachment and regions after all current snapshots |
| ack | request and outcome matching the empty POST response status |
| navigate | request and approved destination for a fresh local GET |
| resync | mode resume for a fresh read or fresh for a new page |
| access-lost | Clear private content and stop actions |

Submit the [native body](http.md) with Pulse-Live set to 1, the current
Pulse-Attachment and a fresh Pulse-Request-Id of 1–64 ASCII letters,
digits or hyphens. An admitted command returns the ID and an empty 204
(commit, unchanged or navigation), 409 (conflict) or 422 (validation).
Only the sender sees its ack. Stream and HTTP results can arrive in either
order. An unrelated snapshot can precede both. Neither the ID nor the
cursor is a durable receipt. Never retry a mutation to recover a missing
reply. On uncertainty re-read current state. Invalid context, denied
access and service failure can reject a command without an ack.

## Connection lifetime

```text
native --> attached --> detached --> expired
              ^             |
              +-------------+
              before grace expires
```

The example keeps 128 mounts, five minutes of native idle time and 30
seconds of disconnect grace. Only the matching connection generation can
detach. A replacement closes its predecessor. GET /status?mount=M under
the page path returns 200 resume, 409 fresh page or 403 denied without
renewing a mount or creating a guest. Reconnect always sends all current
regions. A stale Last-Event-ID cannot suppress any of them.

One synchronous reactor owns the in-memory model. Register before reading.
Check the application version around each render and retry a changing
read up to three attempts. A later commit publishes the verified tenant and
[typed resource topics](topics.md). Both native and enhanced writes go
through Hub.complete. Register watches in each shared region. A private
validation can select its own feedback key without changing the others.
The transport delivers
complete display state and can skip intermediate revisions. A failed
refresh, revoked permission or queue failure closes the connection.
The client checks authorization before resuming. No cross-process delivery
or event history is provided.

The default limits are 64 active streams, one dirty flag and 16 pending
controls per stream, 16 KiB per example region, 64 KiB per checked document,
48 KiB per JSON event including a conservative framing allowance, and
64 KiB unsent bytes per socket. Coalescing refreshes preserves ordered
controls. At overflow, close and reconcile. The reactor sends a heartbeat
after 15 seconds idle and closes a stalled writer after 10 seconds.
Partial writes belong to the reactor and are never edited in place.

## Protocol conformance

After `sh tests/http.sh fetch` and `sh tests/browser.sh fetch`, run
`sh tests/conformance.sh` offline. This runs the isolated Blood and HTTP
checks, including partial writes, queue overflow and the loopback race.
A local fixture sends the same [frame inventory](../tests/http/frames.json)
through a real EventSource to the bundled runtime. The transport accepts
JSON envelopes independently of whether a particular mount can use them.
For example a foreign snapshot can encode correctly and still be ignored.
A truncated event must never reach the DOM, even briefly, before the
replacement stream supplies the latest revision.

Run `sh tests/http.sh board-traces` to repeat the seeded editor schedules.
The trace model compares pending state, stream generation, accepted revision,
newer edit retention and POST count after each step. The diagnostic names
only the generator version, seed, step and event. An intentional revision
fault must produce the same first divergence twice.

For the durable profile, prepare the [storage fixtures](persistence.md) and
run `python3 -B tests/qualification/prerequisites.py run`. The storage,
cluster and production suites must all pass against unchanged sources.
Use `python3 -B tests/qualification/prerequisites.py check` to reject a
missing, incomplete or stale profile under `build/qualification/`.
