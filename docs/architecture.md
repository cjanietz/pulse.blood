# Application boundaries

Blood 0.0.25 with store e480e909 supports both named
dispatch and a generic trait for projections. Prefer named application
functions for one explicit match over the message enum. The seat and
task probes in [experiments](../tests/experiments) exercise
`update(mut model, msg, ...)` returning a typed result, a parameterless
reserve and a rename carrying ID and expected version. Task also checks
`Preview<M>` and keeps the Stdio requirement on an application function.
Use synchronous `pulse.fragment(limit, body)` with a borrowed model.
Pass finished HTML to `h.insert` and continue reading the model.
The [HTTP boundary](http.md) consumes a completed page exactly once.
Only the adapter imports Blood's native HTML package. Keep the renderer
at the same grant-free 2.0.0 revision in every builder client.

Run `sh tests/pages.sh` to reproduce both clients in debug and release.
The three deliberate failures check the closure diagnostic when storing a
builder callback, type_mismatch when substituting a topic for a message
and use_after_move after taking a fragment. A failed prerequisite or
unrelated diagnostic fails the suite. These probe signatures test the
compiler and are separate from the supported page operations.

## Implemented calling convention

In the [seat application](../examples/seat.blood.example), the handler
borrows a model and message, accepts the trusted scope and returns
`pulse.Decision<Seat,Topic>`. Only Commit carries the replacement state.
The [seat view](../examples/seat-view.blood.example) uses a typed region
callback. Passing a second mutable context through a nested builder
callback produced a `view_escapes` diagnostic on Blood 0.0.20. Instead,
the view owns the limited builder and exposes it for the duration of a
`v.render` call. No callbacks survive rendering.

## Durable services

The core exports the operation, receipt, completion and feed types without
host capabilities. The [memory example](../examples/service.blood.example)
and [SQLite example](../examples/durable/store.blood.example) share that
contract. The optional SQLite package owns storage access. The HTTP host
passes guarded writes to a bounded worker and consumes completions on
the reactor. See [persistence](persistence.md) for the transaction boundary,
[reconciliation](reconciliation.md) for independent readers and
[deployment](deployment.md) for the tested topology.
