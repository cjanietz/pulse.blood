# Session lifecycle

The host application authenticates a principal and provisions a unique
positive session ID for that principal and tenant. Never recycle an ID.
Keep the signing key common to every process for that application.
Use a private session database, authenticated transport and a trusted
server clock in UTC milliseconds. A production login returns a signed
HttpOnly, Secure, SameSite=Strict cookie scoped to /.

The [SQLite authority](../sqlite/sessions.blood) stores an idle deadline
and an absolute deadline. Both are exclusive. Choose the idle duration
and maximum lifetime in the identity provider. A protected read, status
check, delivery, heartbeat or reconnect never extends either deadline.
After verifying an explicit renewal, call renew with the trusted time and
requested deadline. The update cannot outlive the absolute cap. After
reauthentication call rotate with a new ID, check success, then issue
the replacement cookie. Clear the cookie on logout and call logout on
the authority. Administrative role and revoke operations affect all
sessions for that tenant and principal. Restrict these operations to
the trusted application. They share SQLite's writer ordering with edits.

## Reproduce the checks

Prepare the [deployment fixtures](deployment.md). Run
`sh tests/storage.sh policy` for deterministic before, at and after
deadline checks. Run `python3 -B tests/storage/suite.py production`
to start two processes and a local TLS terminator. The trusted test
client signs a provisioned session, uses a guarded native form, rotates
the session, checks rejection of the old cookie and proof on both
processes, then logs out and checks denial again. Neither host issues
a guest. The fixture's private command executable is a test identity
provider. Never expose it as an authentication endpoint.

## Where access ends

A sweep runs on each dispatch and at least once per second while healthy.
The reference allows two additional seconds for scheduling, processing
and the browser's first status check under the [tested load](limits.md).
Authorization is checked against the session snapshot before rendering,
inside a write transaction and again at protected handoff. Revocation
discards queued frames and closes the stream before another writable
dispatch. Bytes already accepted by an OS, proxy or browser cannot be
recalled. There is no remote erasure guarantee.

A missing authority refuses work with 503 and retires streams. The
[cluster checks](reconciliation.md) interrupt authority access, restore
it and require a verified read. A confirmed denial clears the browser's
protected roots, pending saves and in-memory edits. An offline browser
learns the decision on contact. A role downgrade retires the editor
mount. Fetch a fresh page to obtain the permitted reader controls.
A changed principal never inherits editor continuity.
