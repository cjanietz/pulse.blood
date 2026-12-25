# Pulse 1.0.0 candidate readiness

## Entry review

The development snapshot at 21f703847ad39c415d6c34529c8587cda576a981
uses Blood 0.0.20 and store c0ae8ad1. Its public core takes no host
grants and pins one html_dsl 1.0.0 revision in the [lock](../package.lock).
The [API inventories](reference/README.md) cover 227 core and 195 adapter
entries. The adapter has explicit HTTP grants. The optional SQLite
reference workspace supports a single host with local storage, schema 2
and migration from schema 1. Multi-host operation is unsupported.

The [reference profile](performance.md) measures three 1,000-write
memory runs on Apple M4 Max, Darwin 27 arm64. Development p95 ranged
from 25.02 to 25.25 ms. Three 30-write SQLite runs are descriptive.
The load probe reached 128 streams including two browser witnesses.
These observations cannot qualify another source revision.

The development automation passed on Chromium 145.0.7632.6 and Firefox
162.0.1. Native IME and screen-reader speech remain unverified in both
browsers and are outside the 1.0.0 release criteria. The automated keyboard,
focus, accessible name, error description and synthetic composition checks
remain required. The [native IME walkthrough](editing.md#record-a-hands-on-run)
is available for separate testing.

## Reproduce the checks

Prepare a clean, full main clone using [the locked inputs](qualification.md#prepare).
Use Python 3.11 with assertions enabled and the matching Blood and Clang
toolchain. Set `revision` to the reviewed full commit. Run
`python3 -B tests/readiness.py routine "$revision"` for the development
profile. For the entire local candidate run use
`python3 -B tests/readiness.py full "$revision"` on the reference host.
The full profile includes load, both sanitizers, an independent Git install,
the second protocol engine, source export, distribution and rehearsal.
Check the reports again with `python3 -B tests/readiness.py check "$revision"`.
Both profiles replace previous results. Copy previous evidence outside
the checkout before retrying. Automated evidence expires after 24 hours.

The [suite inventory](../tests/suites.json) selects independent checks
on one macOS runner. Each suite records a separate result and a failure
leaves the remaining suites scheduled. The counts measure required output markers. The underlying runners
check actual executions, including both development and release clients.
Weekly and dispatched runs add sanitizers and measurements. Hosted timing
observations never clear the [reference budgets](performance.md).
Dispatch adds the full distribution review. Only public main pushes and
main dispatches probe the public Git origin. Keep the sanitized per-suite
JSON and run URLs before the 14-day hosted retention period ends.
Keep raw logs, manual notes and decision records private.
See [release review](releasing.md) for promotion steps.
