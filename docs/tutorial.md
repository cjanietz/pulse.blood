# From one fragment to two processes

Run the [preparation steps](qualification.md#prepare) once. Run each
checkpoint independently from the root. The scripts build copies of the
linked clients, close their listeners and discard temporary state on exit.
For interactive servers use Ctrl-C. Keep durable data only in your own
private directory.

## 1. Render the first page

Start with [the client](../examples/basic.blood.example). Add the matching
renderer dependency and the [fragment test](../examples/fragment.blood.example).
Pass literal text to the builder and insert the checked result once.

```blood
    let .Ok(card) = pulse.fragment(100) { h => h.p("A & B") } else { assert false; return }
```

Run `sh tests/pages.sh`. The shared builder check requires escaped output
`<p>A &amp; B</p>`. Move the card before reading it to see the ownership
diagnostic exercised by the runner.

## 2. Type a reservation

Replace the fragment client with [seat](../examples/seat.blood.example).
Define Reserve and Release for the seat. Derive the actor from the scope,
guard the expected version, and publish the seat interest on commit.
Run `sh tests/lifecycle.sh`. Check the seat lifecycle, including the
second claimant's conflict. Passing a board message must fail compilation.

## 3. Keep a field error private

Add [an editor](../examples/editor.blood.example) keyed by root, form and
record. Return a validation decision before committing when input is invalid.

```blood
    .Validation { draft: "private", error: "Invalid" }
```

The private editors check in `sh tests/lifecycle.sh` uses two mounts for
one session. Only the submitting editor sees the error. A valid save
clears it. Check real inputs and escaped errors with `sh tests/board.sh native`.

## 4. Upgrade the same native form

Use [the live app](../examples/live/app.blood.example) and
[server](../examples/live/server.blood.example). Bind the submitter,
render a watched region and install the matching assets. Run
`sh tests/http.sh native` and expect one 303 and one 409. Then run
`sh tests/browser.sh test`. Two independent profiles race for the seat.
Only one can release it. Follow the [interactive steps](browser.md).

## 5. Switch to a shared board

Start a new [board app](../examples/board/app.blood.example).
Use the [query](../examples/board/query.blood.example) to canonicalize
search, page and edit selection. Watch Board for totals and Task for the
selected editor in [views](../examples/board/views.blood.example).
Run `sh tests/board.sh test`. Search, page back, then change a record in
another tab. Review the latest value before deliberately resubmitting.
Check that a private error, selection and draft stay with their editor.
See [recovery](editing.md) before trying [Archive](archive.md).

## 6. Keep committed data

Use [the durable assembly](../tests/storage/assemble.sh) to replace the
in-memory write with [the store](../examples/durable/store.blood.example).
Run `sh tests/storage.sh live`. Change a task, leave a second value
unsaved and restart. Reauthenticate and mount again. The database holds
records and receipts. The old page and browser-only draft are absent.
See [persistence](persistence.md) to keep a local database between runs.

## 7. Commit outside the request

Run `sh tests/storage.sh cluster`. The [background command](../tests/storage/command.blood.example)
uses the same guarded service and publishes in the transaction. Follow
[the two-process exercise](../tests/storage/cluster.py) through idle
worker convergence. Both authorized pages update from the feed without
another browser command. The other tenant's board stays unchanged. After
writer loss, remount, check the receipt and explicitly restore any draft.
