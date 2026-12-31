# Application storage

## Baseline

Before enabling persistence, run `sh tests/verify.sh`, `sh tests/http.sh test`,
`sh tests/http.sh live`, `sh tests/board.sh native` and `sh tests/board.sh test`.
The Blood 0.0.20 control run passed the indexed producer and recovery tests,
the single-winner race (204 and 409), native 303 redirects, repeated Complete
without an extra version, and the Chromium lost-reply and draft recovery journeys.

## Application boundary

Run `sh tests/service.sh --dev` and `sh tests/service.sh --release` after
core preparation. The [memory client](../examples/service.blood.example)
uses no host grants. Read a Projection containing all related fields from
one version. Check the mount and binding before dispatch. The service owns
the transaction, access check and expected version. Pass its Completion
to Pages.settle for editor feedback. Publish the confirmed outcome once
through Registry.committed even if the submitting page expired. When using
Hub.complete on a live mount, it already publishes that outcome. Never
publish twice. An uncertain operation requires a read, never a repeated POST.

## Local SQLite

In the [private macOS arm64 environment](development.md#select-blood-0025) with Blood 0.0.25, use the same-revision
[workspace](../tests/storage/workspace.blood.example) and
[client](../tests/storage/package.blood.example). The optional pulse_sqlite
member owns a direct bsqlite edge with Clock, Fs and Stdio. Those grants
stay outside the core. Prepare the separate lock once and test offline.

```sh
sh tests/storage.sh fetch
sh tests/storage.sh grants
sh tests/storage.sh test
sh tests/storage.sh schema
sh tests/storage.sh worker
```

Every writer verifies WAL, foreign keys and synchronous FULL on opening.
A replacement repeats all checks. A failed publish requires a fresh handle
and a receipt read. The worker fixture holds an immediate transaction
from a separate Python process. With one admitted write and a 50 ms busy
budget, an independent GET completes before the busy response. A second
write is refused while occupied. After unlock a new write succeeds and the
other process reads it. The fixture allows up to one second for scheduling.
The deferred route reserves a raw stream, writes only the HTTP version
prefix and disables heartbeats until the final response closes the socket.

Use an application-owned private directory on a local filesystem. Keep
the database with its WAL and shared memory files. The schema probe also
checks reopening after a multiply linked WAL or shared memory file is
refused. Do not copy or link active sidecars between databases. Before an upgrade
stop writers and create a consistent SQLite backup. The schema check
interrupts the second migration with a conflicting table, confirms rollback,
restores a disposable backup, upgrades and checks the original receipts,
feed and data. For recovery, stop all users, preserve the failed directory,
restore into a fresh directory, verify the recovery point and use a
schema-compatible binary. A newer schema is refused without reseeding.

## Run the examples

For a disposable board use `sh tests/board.sh serve`. The initial three
tasks return at each restart. For the persistent example, first prepare
the storage and browser inputs with `sh tests/storage.sh fetch` and
`sh tests/browser.sh fetch`. From the checkout root run the following
in a private shell. Keep the same key and directory for the second run.

```sh
umask 077
export PULSE_DIR="$(mktemp -d)"
export PULSE_KEY="$(openssl rand -hex 32)"
sh tests/storage.sh serve
```

Open the printed /demo/11 link and /demo/21 in a second profile. Visit
/boards/7 or /seats/7. Reserve a seat, add two tasks, complete a task,
and stop with Ctrl-C. Repeat the last command, open /demo/11 again and
verify the same principal still owns the seat. The example provisions
four one-hour demo sessions on startup. Anyone on loopback can select
these accounts. Use a dedicated demo directory, never a production file.
The launcher copies the compiled server and its two assets there.
Keep the directory private and never publish the key.

## Operation identity and recovery

The host issues a signed form token for a principal, tenant, route, form
family, record and fresh render nonce. It expires after 15 minutes.
Verify the proof before forming a Write. Inputs use a versioned digest of
the action, record, guard and title. The receipt lookup compares the
original inputs after checking current access. An operation token is
independent of Pulse-Request-Id. Do not reuse another form's token.

| Result | Observable behavior |
|---|---|
| New change | One receipt, the domain update and distinct topic changes commit together. Native 303 or live 204. |
| Duplicate | Return the prior record and version with no new mutation or publication. |
| Unchanged | A receipt can acknowledge Complete without advancing the domain or feed. |
| Conflict or invalid input | 409 or 422 with private feedback. Review current state before a new operation. |
| Invalid binding or lost permission | Refuse access without a business change. |
| Unknown commit or failed rendering | Read the authorized state and consult the original receipt. Never resend a command to discover its result. |

Keep verification keys through the operation window or reject obsolete
tokens on rotation. Server time is authoritative. Prune expired receipts
after an additional minute of clock allowance. Reject expired proofs even
if the receipt has disappeared. Applications must use a reliable clock.
When lookup returns no receipt, keep the outcome uncertain until a
consistent authorized read resolves it. Leave edits available for review.

Call read_feed with the last covered position and a limit of 1–1024.
The numeric topic codec in this example reserves 7–9 for boards and seat
and uses ten times the task ID plus its board for row interests. Publish
only keys and versions. Advance a retention floor transactionally with
pruning. When behind that floor, reload all authorized interests before
advancing. The host owns the pruning schedule. The example keeps history
until explicit pruning.

Run `sh tests/storage.sh all` for the public verification suite.
The fault client instruments only a disposable copy. It kills a writer
immediately before and after commit, checks the reopened database and
caps file growth during a write. The browser test drops a committed reply
and counts exactly one POST, then a fresh GET verifies the stored task.
