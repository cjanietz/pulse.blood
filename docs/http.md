# HTTP workspace

From the checkout run `sh tests/http.sh fetch` once with network access,
then `sh tests/http.sh test` offline. Expect an in-memory response test
and six grant refusals. The script resolves the inert asset relative to
the checkout. A missing asset or mismatched lock fails the check.
After preparation, `sh tests/http.sh lock` and `sh tests/storage.sh lock` resolve
a disposable copy offline and compare the result with the reviewed lock.
For deliberate upgrades, use scoped `blood pkg update` commands on the
affected direct packages in an isolated workspace. Review the full graph
before replacing a lock and its recorded digest together.

Use the [workspace](../tests/http/workspace.blood.example) and
[client](../tests/http/package.blood.example) templates with root Blood
files in pulse, http/*.blood in pulse_http at the same revision and your
application in client. Copy the fixture lock to the workspace root.
The adapter accepts completed `html_dsl.Html` and consumes it once. Internally
it transfers the checked bytes to native `html.Html` for `http.Response.html`.
The original status and UTF-8 HTML media type are preserved. Callers cannot
supply a raw string or reuse a moved page.
The response test runs in memory. The native example below adds request handling.

| Edge | Grants |
|---|---|
| Client or adapter to pulse, all edges to html_dsl, adapter and http to native html | Empty |
| Client to pulse_http, both packages to native http | Clock, Fs, Net, Process, Random, Scheduler |
| http to schedule | Clock |
| http to tls | Fs |
| http to tls.io | Fs, Net |

Blood 0.0.25 rejects the disposable local Git `--path=http` probe because
the workspace dependency resolves through transitive local Git. Use the
workspace above without local overrides. This probe makes no claim about
a hosted nested install.

## Native pages

With the locked HTTP inputs prepared, run `sh tests/http.sh serve`. Open the
printed loopback URL and a private window. Reserve and release, refreshing
the other window for changes when scripts are off. Use Ctrl-C to stop.
Run `sh tests/http.sh native` with Python 3.11 for the isolated HTTP checks.
The [host](../examples/live/server.blood.example) owns the listener, session
provider and policy. Its [handlers](../examples/live/app.blood.example)
own resource access and conditional writes.

| Method | Path | Purpose |
|---|---|---|
| GET | /seats/7 or /tasks/1 | Fresh mount, optional scalar page=1 |
| POST | Either page plus /action | Native or enhanced update |
| GET | /pulse-v1.js or /pulse-v1.css | Registered local asset |

Register disjoint prefixes and asset paths before binding. Resolve a numeric
resource and page once, then bind the canonical resource to a distinct scope
route ID. The example accepts only page 1. Check methods before dispatch
(404 unknown, 405 with Allow for wrong method). Supply the verified viewer
to the adapter. Use the retained mount handle after lookup. Check route
permission on every read and write and object ownership in the update.

Use URL-encoded POST with at most 4096 bytes, 32 fields, 64 decoded bytes
per name and 2048 per value. Pulse checks mount and csrf separately.
A seat sends event=reserve and version=0. Rename also needs title, where
an explicitly empty value reaches validation. Complete and Delete each
send only their selected event. Invalid shapes and overflowing versions
return 400, excessive input 413 and wrong media 415.

Configure the exact trusted origin independently of request headers.
POST requires that Origin and a session-bound proof. Missing or foreign
credentials return 403, including on enhanced requests. The demo issues
signed session cookies only on page GET and loses all state on restart.
Its loopback guest mode must stay disabled in production. Validate Policy
before binding, supply a verified application session and permission checks,
use HTTPS and secure HttpOnly SameSite cookies, and rotate secrets outside
the example. Personalized responses prohibit storage and framing.

Successful native writes redirect with 303 to a registered local GET.
Validation returns 422 with private feedback. Stale versions return 409
with current state and the submitted draft. Expired forms need a fresh GET.
On 500 read current state before deciding what to do. Never replay a
command to discover whether it committed.
