# Qualification

## Prepare

Use the [isolated toolchain](development.md#select-blood-0025) and Python 3.11. From the
checkout or an extracted public tree, run the following with network access.

```sh
sh tests/prepare.sh
sh tests/http.sh fetch
sh tests/storage.sh fetch
sh tests/browser.sh fetch
```

Keep the complete private `PULSE_CACHE`, including hidden Git, tag and
workspace receipts. Each replay needs its original lock. On macOS, run
`python3 -B tests/offline.py sh tests/qualification.sh routine` or prefix
another verification command with `python3 -B tests/offline.py`. This sets
`PULSE_OFFLINE=1` and restricts outbound IP traffic to loopback with
`sandbox-exec` for the command, compiler, application servers and Chromium.

Firefox needs its own macOS content sandbox. The harness launches the
pinned Playwright driver on a private loopback endpoint outside the outer
sandbox. Each Firefox connection starts a fresh browser with its built-in
sandbox and a local proxy that refuses non-loopback HTTP and HTTPS.
Before testing, the harness requires a successful loopback page and a
403 for a reserved `.invalid` request observed by that proxy. No proxy
settings persist. Use `python3 -B tests/package_controls.py` to check missing,
corrupt and interrupted clients. Never repair an input during verification.
The local `sh tests/install.sh` fixture also checks the actual Git child
process. A file-only preparation must reject HTTPS, and an HTTPS-only
preparation must reject a local file, even with conflicting ambient settings.
Neither refusal test needs an external origin.
For a detached source rehearsal run `sh tests/export_check.sh working` in
the prepared working-tree export. The default command instead requires a
clean full checkout and uses its Git archive. Both compare every source
byte and reuse external packages. Keep the two browser environments under
the prepared checkout's ignored tools directory.

## Decisions

Run `sh tests/qualification.sh routine` for the consumer, adapter, both
engines, conformance, documentation and durable prerequisites.
`sh tests/qualification.sh automated` adds independent ASan and UBSan,
release timings and load. Run on the [reference profile](performance.md).
Each invocation starts a distinct run. Commands execute from the public
root with fixed arguments and deadlines. The disposable Git install uses
the prepared renderer. Run `sh tests/qualification.sh check` to recheck
the automated evidence and `sh tests/qualification.sh controls` for
rejection controls. The latter does not confer qualification.

The [inspector checks](inspector.md#verify-the-inspector) also run in the
routine profile. The separate [overhead profile](performance.md#inspector-overhead)
requires the pre-change control. Hosted extended runs exercise it without
changing the reference thresholds or replacing a release measurement.

The release check `sh tests/qualification.sh release` revalidates the
automated evidence and reports the [support limits](compatibility.md).
Native IME and screen-reader speech remain unverified for 1.0.0.
The [optional IME walkthrough](editing.md#record-a-hands-on-run) keeps
its observations separate from release evidence.
Keep private notes outside the tree. Never upload
a raw browser trace or the manual record. Retain only validated JSON
from build/qualification. The run inventory records fixed case names and
outcomes. Partial runs, mixed inputs, failed or skipped cases, contaminated
reports and incompatible measurement profiles cannot qualify.

Use `python3 -B tests/export.py "$destination"` with an empty temporary
directory for an uncommitted public rehearsal. Prepare there, run the
automated command, then run `sh tests/qualification.sh rehearse` to verify
the original and a damaged copy. Delete the temporary directory after
retaining the sanitized evidence. A public release still needs
release review and publication authorization.
