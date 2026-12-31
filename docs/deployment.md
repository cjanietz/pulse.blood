# Deploying the reference application

This is a same-machine reference for the [session authority](sessions.md),
[request policy](security.md), [capacity limits](limits.md) and
[monitoring](observability.md). The reference uses two Blood processes,
a local SQLite WAL database and an independent writer. Its proxy and
identity provider are test fixtures. Supply your own trusted services
before admitting users.

## Verify the distribution

Use the repository root on Apple silicon macOS with [Blood 0.0.25](development.md#select-blood-0025),
Python 3.11, OpenSSL and the system patch utility. Prepare locked packages
and the pinned Chromium runtime once. Each verification command then
runs from the checkout using disposable application directories.

```sh
sh tests/prepare.sh
sh tests/http.sh fetch
sh tests/storage.sh fetch
sh tests/browser.sh fetch
sh tests/verify.sh
sh tests/http.sh test
sh tests/http.sh native
sh tests/http.sh live
sh tests/board.sh native
sh tests/browser.sh test
sh tests/board.sh test
sh tests/storage.sh all
python3 -B tests/storage/suite.py cluster
python3 -B tests/storage/suite.py production
```

The runner rejects missing or repeated observations, secret sentinels,
startup failures and timeouts. Its negative controls intentionally omit
crash, recovery and final gauge results, inject a fake secret and
terminate a stalled process group. Only the test builds install crash,
render and upgrade barriers. Use the build command below for the
uninstrumented application.

## Stage the application

```sh
umask 077
export PULSE_DIR="$(mktemp -d)"
sh tests/storage.sh build
cd "$PULSE_DIR"
export PULSE_ORIGIN=https://app.example.test
export PULSE_MODE=production
export PULSE_KEY="$(openssl rand -hex 32)"
export PULSE_PROXY="$(openssl rand -hex 32)"
./server
```

Use the generated keys only in a private rehearsal. For deployment,
load stable independent secrets into the supervisor, identity provider
and designated proxy according to their respective roles. Start the
second process in the same private directory with the same environment.
Migrate and back up the database before concurrent startup. Each
instance prints its loopback readiness URL. Configure the proxy to
overwrite Pulse-Proxy with its secret and use that header for readiness
checks. A successful probe returns 200. The production binary requires
a valid pre-provisioned signed session for application pages. Demo login
is disabled. The [persistence quickstart](persistence.md) uses explicit
development mode for interactive evaluation.

Use one HTTPS origin with page affinity. Disable proxy buffering and
compression for event streams, flush each event and set upstream and
downstream idle timeouts above the 15 second heartbeat. The fixture
uses 35 seconds upstream. A 400 ms timeout disconnects an idle stream,
and a 600 ms buffer fails the half-second initial-frame target. With
buffering off the local direct and proxy runs both observed heartbeats
near 15 seconds, with a test window of 12–18 seconds.

## Replace or roll back

1. Check asset digests and schema compatibility. Start the replacement
   and verify readiness through the designated boundary. Retain the
   current database, revocations and receipt history.
2. Remove the old host from new routing. In its private working
   directory create an empty file named `<port>.drain` using the port
   from its printed URL. On the next turn the host rejects readiness,
   commands and new pages. Existing saves finish before reactor drain.
3. Allow up to three seconds for normal shutdown in this workload,
   including a one-second socket drain. Enforce an absolute supervisor
   deadline. Stop a nonresponsive process, then check authorized state
   and receipts. The fault test shortens the supervisor deadline to
   500 ms after admission stops. Never resend an uncertain POST.
4. Remove the drain file after exit. Confirm zero resources on a normal
   stop. Route fresh reads to the survivor. For compatible builds offer
   explicit draft restoration. If build compatibility fails, open the
   requested page with a full navigation. Warn about lost unsaved work.
5. Roll back only to a binary able to enforce the current session policy
   and read the current schema. Preserve revocation state. If compatibility
   is unknown, disable admission until it is restored.

## Scope of verification

The suite exercises the enforced limits on small boards and an isolated
loopback TLS proxy. M13 still needs repeatable throughput and latency
measurements, additional browsers and broader compatibility coverage.
Network filesystems, multiple machines, replicated authority, external
load balancers and automatic multi-host failover are unverified.
