# Topics and live regions

Run `sh tests/lifecycle.sh` after core preparation. The [external client](../examples/topics.blood.example)
uses only Pulse with empty grants. Its route IDs 100 and 101 represent
two different searches on board 7. Both watch Board(7). Board(8), Seat(7)
and another tenant's Board(7) are independent. Watch the board even for
an empty search result so that a rename can bring a new row into view.

Bind the entire canonical route to the mount. Resolve the resource in
the verified tenant before calling `pulse.interest(scope, topic)`. Never
let a form select its viewer or the topics it publishes. A topic selects
candidates for a new authorized read and confers no permission.

The numeric adapter constructor `pulse_http.Hub.new(pages)` returns
`Hub<u64>`. For an enum use `pulse_http.typed_hub<Resource>(pages)`.
Annotate stored hubs with their topic type. The generic draw, frames and
flush callbacks receive an owned context with `{ b, move ctx => ... }`
so a staged batch cannot borrow a temporary record. A slot index can
change on removal. Retain the full Mount and resolve it with position
inside the current turn. Run `sh tests/http.sh test` for both clients.

## Ownership

Start a checked batch with `index.begin(screen)` and use `index.install`
for a live screen. A full document replaces its entire set. A partial
refresh replaces one region. Failed or stale candidates keep the last
successful bytes, revisions and both directions of membership. The
default WatchLimits allow 32 distinct watches per region, 128 per mount
and 8192 memberships per registry. Repetition within a region costs one
slot. A WatchLimit failure leaves the prior registration in place.

Hub owns the live registry. A fresh attachment reads all roots before
ready. Replacement drops the old memberships and pending work, and an
old close cannot detach the replacement. Detach drops delivery interest
immediately even during grace. Use Hub.discard to unmount explicitly and
Hub.expire on timer turns to reclaim idle slots (also called by open and
flush). A core-only owner calls Registry.retire on unmount or expiry.
The indexed teardown test drives the grace boundary with explicit times.

## Scheduling

Use Registry.begin before loading a projection. The registry remembers
the last 256 scoped publications by default. Installation checks old and
candidate watches against changes since the read, including the first
read. A lost history window or a sibling install returns Stale. Rebuild
from a fresh read. The HTTP owner tries up to three times, then closes
the stream so the client can reconcile. No command is replayed.

Registry.advance visits at most the supplied subscriber budget and rotates
among topic buckets. Pending entries coalesce by full mount and region.
Drain next_overflow before next_target. The default 512 pending target
slots are separate from one reserved disconnect indication per affected
mount. Close an overflowed attachment and retire its work. A new attachment
reads every root. Acknowledgements stay in the ordered control queue
(16 per connection). If it fills, close and reconcile rather than guessing
which command succeeded.

## Rendering and recovery

Call Hub.complete with the full verified Outcome for both native and
enhanced actions. Use the same board key in the action and each shared
region's watch. The [live fixture](../examples/live/app.blood.example)
has a single resource per route and uses the route number as its topic.
For filtered routes use the resolved board ID instead. Hub.outcome and
invalidate retain the original route-wide behavior for older callers.

The reactor calls Hub.flush every turn. It dispatches up to 128 subscriber
visits and combines selected keys into one view per affected attachment.
While index.busy() is true, use a zero wait cap to continue work even
without more network traffic. The live owner serves at most max_streams
attachments per turn. Only selected region bodies execute. Keep private
feedback separate and supply a consistent authorized model to each view.

Hub.delivery checks permission before reading and after rendering. Flush
checks again before each push. On failure it drops unsent application
events, retires the subscription and closes that socket. The status route
must repeat authorization and return 403 for revoked access so the browser
clears protected roots. Already delivered bytes cannot be recalled.
After a render failure the client can reconnect for complete current roots
and ready. Recover by reading the committed model once more, never by
resending the action. The indexed recovery test checks this with a tiny
output budget and a revocation between rendering and handoff.

## Background changes

A trusted service calls `index.publish` after committing its write. Supply
a Publication with the tenant, typed topic and committed version. The
version is a hint. It does not set the region revision or supply model
data. A duplicate or delayed notification can cause another current read.
The adapter test sends versions 3, 3 and 2 after the model reaches 3.
All three reads show 3, with no command or private acknowledgement.

The [background publisher](../examples/topics.blood.example) needs no
mount, grants or HTTP packages. With no subscribers it leaves no scheduled
work. The bounded change journal still covers provisional reads. In a
live application deliver worker notifications to the registry owner
between reactor turns and wake the reactor when work arrives.
