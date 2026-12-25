# Page lifecycle

Run `sh tests/lifecycle.sh` for the [seat](../examples/seat.blood.example)
and [board](../examples/tasks.blood.example) with zero client grants.
The seat reads empty, commits a claim, rejects a competing claim at
the original version, shows the owner and accepts only their release.
After unmount the handler cannot run. A refused mount occupies no slot.

Supply monotonic times in a single unit, positive idle and grace periods
and an ID unique to the page. Bind the trusted session, principal, tenant,
canonical route including parameters and build separately from action
data. Use a single Pages owner for each registry lifetime. Retain the
returned handle including its incarnation, never reconstruct it from a
user-submitted ID. Establish access before admission and check it again
before operations. The later HTTP adapter supplies those checks.

```text
mount --> native --> attached --> detached --> expired
             |           ^           |
             v           +-----------+
           expired       resume before deadline
```

Native updates renew the idle timer. An attached page survives until
detach or unmount. An old close cannot detach a replacement. Detached
pages still cost one slot. Expiry includes the deadline itself. At
capacity mount first reclaims expired pages and otherwise refuses.
Call expire periodically. Its cleanup callback and the one successful
unmount result tell the host to cancel work associated with that exact
handle. Keep independent domain jobs outside that list. Check live
before accepting delayed work. Run `blood test -k mount` for the scope,
capacity, reconnect, reuse and cleanup traces.

## Typed actions and outcomes

Use `pulse.bindings<Msg>` with one stable name per action and an explicit
list of allowed scalar fields. ID and version are optional unsigned
descriptor fields selected by the binding. The decoder takes name/value
pairs, preserving duplicates for rejection. Remove the verified mount
and CSRF envelope first. A supplied blank title reaches the handler.
A missing title or unknown field never does. The client chooses the page
and translates the typed input to its application message.

Call `pages.update` with that message and a named handler. The handler
borrows the current model, checks the trusted scope and expected version
and returns a decision. Stage edits on a local copy. The task application
increments changed record versions and uses desired completion state.

| Decision | Observable result |
|---|---|
| Commit | Install the returned model, clear private errors and return distinct topics |
| Unchanged | Keep the current version and publish nothing |
| Validation or Conflict | Preserve the origin's draft with feedback |
| Denied | Return no protected data |
| Redirect | Pass destination intent to the host for validation |
| Failure | Discard staged changes |
| Reconcile | The service result is uncertain. Read authoritative state before further action |

Only Commit replaces the in-memory model. External services must enforce
their own transactions. Pulse cannot undo their writes and never retries
a lost reply. Run `blood test -k 'private outcomes'` to exercise the table's
noncommitting cases and `sh tests/lifecycle.sh` for the working examples and
two intentional cross-page compiler refusals.

## Several editors on one mount

Use [update_editor](../examples/editor.blood.example) with an Editor made
from the registered root, form and authorized record (zero for creation).
The board verifies the decoded operation and selected ID against the original
mount before choosing this key. Keep the request ID and submitted version
separate from business fields. A commit clears only that key. Validation and
conflict replace its feedback. The adapter exposes the private collection in
`Context.errors`. Use `pulse.feedback` with the same key during rendering.
One mount holds at most 16 rejected editors, each with a 4096-byte draft,
4096-byte error and 128-byte request ID. Excess feedback returns Failure
without eviction. The legacy update and view pair uses the all-zero key.
