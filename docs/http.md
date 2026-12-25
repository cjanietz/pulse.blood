# HTTP workspace

From the checkout run `sh tests/http.sh fetch` once with network access,
then `sh tests/http.sh test` offline. Expect an in-memory response test
and six grant refusals. The script resolves the inert asset relative to
the checkout. A missing asset or mismatched lock fails the check.
Only use `sh tests/http.sh lock` for intentional dependency upgrades.

Use the [workspace](../tests/http/workspace.blood.example) and
[client](../tests/http/package.blood.example) templates with root Blood
files in pulse, http/*.blood in pulse_http at the same revision and your
application in client. Copy the fixture lock to the workspace root.
The adapter accepts completed html_dsl.Html and consumes it once.
No listener or request policy is included.

| Edge | Grants |
|---|---|
| Client or adapter to pulse, all edges to html_dsl | Empty |
| Client to pulse_http, both packages to native http | Clock, Fs, Net, Process, Random, Scheduler |
| http to schedule | Clock |
| http to tls | Fs |
| http to tls.io | Fs, Net |

Blood 0.0.20 rejects the disposable local Git `--path=http` probe because
the workspace dependency resolves through transitive local Git. Use the
workspace above without local overrides. This probe makes no claim about
a hosted nested install.
