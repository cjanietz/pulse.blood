# Pulse 1.0.0 candidate readiness

## Entry review

This migration targets Blood 0.0.25 and store e480e909. The core takes
no host grants and pins one html_dsl 2.0.0 revision in the [lock](../package.lock).
The [API inventories](reference/README.md) contain 344 core and 218 HTTP
entries, including the optional [inspector](inspector.md) operations. The
adapter keeps its existing HTTP grants and uses native html with empty
grants. Pulse and the adapter remain at 1.0.0. SQLite and the inspector
remain at 0.1.0. The optional SQLite reference workspace supports a single host with local storage, schema 2
and migration from schema 1. Multi-host operation is unsupported.

The earlier development snapshot at 21f703847ad39c415d6c34529c8587cda576a981
used Blood 0.0.20, store c0ae8ad1 and html_dsl 1.0.0. It covered 227 core
and 195 adapter entries. Its [reference profile](performance.md) measured three 1,000-write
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
The inspector contributes 44 routine cases and seven cases in each browser.
Its paired profile checks four separate backend and mode comparisons in
extended runs. The provisional costs stay outside the release decision.
Weekly and dispatched runs add sanitizers and measurements. Hosted timing
observations never clear the [reference budgets](performance.md).
Dispatch adds the full distribution review. Only public main pushes and
main dispatches probe the public Git origin. Keep the sanitized per-suite
JSON and run URLs before the 14-day hosted retention period ends.
Reports bind the full revision, attempt, suite inventory, support profile,
compiler and store hashes, all three lock digests and the exact renderer
version, revision and content hash. A failure or changed input invalidates
the corresponding result and dependent release decisions. A local
rehearsal supplies no hosted or publication evidence.
Keep raw logs, manual notes and decision records private.
See [release review](releasing.md) for promotion steps.
