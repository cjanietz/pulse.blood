# Observing the reference host

The [aggregate recorder](../http/metrics.blood) accepts an enum and an
elapsed duration. It keeps counters and at most 64 samples. A consumer
can remove samples between turns. At capacity, counters keep advancing
and dropped increments. No observer callback runs in the request path.

For the local fixture set PULSE_REPORT=1. The host writes a small
`<port>.metrics` file in the private working directory after each turn.
This synchronous test export is optional. Leave it off on slow storage.
Use a bounded consumer of the in-memory samples for production monitoring.
Never label samples by session, tenant, request, resource or submitted
text. Keep request logs, browser traces, cookies and database dumps
out of CI artifacts.

| Signal | Meaning |
|---|---|
| mounts, watches | Retained pages and live topic registrations |
| streams, pending | Reactor streams including deferred replies, and admitted commands awaiting completion |
| queued, peak | Current and largest sampled unsent bytes for attached live streams |
| lag | Positions still uncovered in the most recent successful feed read |
| retry, resync | Accepted stream joins including first attach, and full feed refreshes |
| coalesced | Publications arriving while registry work was outstanding |
| renders, ms, failed | Delivery batches attempted, cumulative elapsed whole milliseconds and failed batches |
| busy, committed | Writer lock contention and confirmed changed outcomes observed locally |
| denied | Authorization retirements and failed stream handoffs |
| slow, closed | Failed stream pushes or stall signals, and transport close callbacks |
| throttled | Actor, tenant or process admission refusals |

Compare deltas on the same host. Rising lag and resync with little
contention suggest the reader cannot cover available work. Lag measures
known positions, so also monitor time since the last successful poll.
A growing busy count while queues are empty identifies writer
contention. A growing queue and stall signals confined to a transport
test identify a slow receiver. A closed connection alone is ambiguous.

In the [production checks](../tests/storage/production.py) the driver
holds a separate write lock, injects a render failure and fills the
actor stream budget. It checks each counter and records the totals
across both hosts after revocation, handoff, pressure, heartbeat and
drain. The five values following each Gauges label are mounts, reactor
streams, watches, queued bytes and pending commands in that order.
The final row must contain five zeros. The transport tests force partial
writes even when kernel buffers absorb the entire network fixture.

Serving accepts work. Draining disables readiness and new admissions
while previously admitted commands finish. Stopped has no live pages,
watches, queued writes or open listeners. Follow the
[deployment procedure](deployment.md) if a worker fails to finish.
