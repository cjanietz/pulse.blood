# Changelog

## Unreleased

- Added the optional [Pulse Inspector](docs/inspector.md) for the in-memory
  and SQLite development boards. Trace a write from dispatch to delivery,
  inspect current watches and tune ten diagnostic rules per viewer.
- Added bounded, content-free capture, a separate loopback viewer and
  independent Chromium and Firefox checks. Existing clients keep their
  grants, assets, protocol and storage schema. The [paired measurements](docs/performance.md#inspector-overhead)
  use a separate pre-change control.

## 1.0.0

First stable contract for pulse and pulse_http. See [compatibility](docs/compatibility.md)
and [migration](docs/migration.md). SQLite remains a 0.1.0 reference adapter.

- Added `pulse.version()` and pinned html_dsl 1.0.0 with empty grants.
  Prepare the dependency once before running offline checks.
- Added scoped page lifetimes, typed action decoding, staged model changes
  and private validation feedback.
- Added bounded HTML regions, atomic watch replacement and native forms.
- Added standalone seat and board clients and an optional HTTP response adapter.
- Added native HTTP routing, request checks, private feedback and loopback examples.
- Added bounded SSE attachments, personalized snapshots and reconnect recovery.
- Added the versioned browser runtime, optional CSS and independent Chromium checks.
- Added tenant-scoped typed subscriptions, bounded publication and selective live refreshes.
  Stored HTTP hubs now take a topic type such as `Hub<u64>`. Draw callbacks take
  an owned context. See the [migration examples](docs/topics.md).
- Added a standalone in-memory board, opt-in GET navigation, keyed form
  feedback, draft recovery and an [Archive extension](docs/editing.md).
- Added an optional [SQLite adapter](docs/persistence.md) for guarded
  transactions, operation receipts and a retained change feed.
- Added process-scoped mounts, independent readers and
  [same-host failover](docs/reconciliation.md) with draft recovery.
- Added a [deployment example](docs/deployment.md) with shared sessions,
  proxy and asset checks, admission budgets, aggregate measurements
  and controlled shutdown.
