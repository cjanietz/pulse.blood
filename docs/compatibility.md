# Compatibility and upgrades

Pulse 0.1.0 is provisional. The [machine-readable matrix](../tests/support.json)
describes the combinations exercised by [qualification](qualification.md).
A change needs fresh evidence before it inherits a tested status.

| Area | Tested configuration | Boundary |
|---|---|---|
| Compiler | Blood 0.0.20, store c0ae8ad1 on macOS arm64, Clang 16+ | Other stores and platforms unverified |
| Packages | pulse and pulse_http 0.1.0 at one revision with html_dsl 1.0.0 locked once | Mixed revisions unsupported |
| Assets | /pulse-v1.js and /pulse-v1.css from the same package, build 1, protocol 1 | Reject digest mismatch. Remount on stale builds |
| Automation | Chromium 145.0.7632.6 with Playwright 1.58.0 and Firefox 162.0.1 with Playwright 1.66.1 | WebKit and other versions unverified |
| Accessibility | Keyboard, names, error links, focus and synthetic composition in both engines | Manual speech and real platform IME unverified pending release qualification |
| Storage | Optional pulse_sqlite 0.1.0, local schema 2, migration from empty or 1 | Unknown schemas and multi-host operation unsupported |

## Ownership and failures

Use [installation grants](installation.md#use-http-from-the-same-revision)
and a [trusted deployment boundary](deployment.md). The host authenticates
the [session](sessions.md) and checks membership on every read and write.
A mount is local to one process and page. A lost owner requires a fresh
authorized GET. Follow [limits](limits.md) for admission, grace and
backpressure. Native success redirects with 303. Live success uses 204.
Handle 409 as a conflict and 422 as private validation. Stop on 403.
Respect 429 and 503 without replaying a write. Follow [stream recovery](live.md)
and [editing](editing.md) to review unsaved browser-only text. Check the
receipt after an uncertain command. The database never recovers a browser draft.

## Rehearse an upgrade

1. Compare both [API inventories](reference/README.md), grants, locks,
   asset digests, protocol/build and schema before deployment. Document
   additions, changed defaults and fixes in the [changelog](../CHANGELOG.md).
   Treat removed members, incompatible signatures, new required grants,
   wire changes and unreadable stored data as breaking. Publish migration
   steps, version choices and rollback limits before the release.
2. Back up the database consistently and test restore. Run
   `sh tests/storage.sh schema` for interruption, re-open and refusal of
   unknown schemas. Upgrade the store only with compatible readers.
3. Run `sh tests/storage.sh production`. Drain old workers, serve the new
   assets and host together, and require remount for an incompatible build.
   Check the stale page cannot replay the previous POST. Recheck readiness,
   authorized traffic and final gauges.
4. To recover, restore the previous server, assets and locks together
   only if they can read the current schema. Otherwise stop writes,
   reconcile any post-backup commits and restore a compatible backup
   or roll forward. Never decrement the schema marker to force startup.
