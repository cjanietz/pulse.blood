# Qualification

## Prepare

Use the [pinned toolchain](installation.md) and Python 3.11. From the
checkout or an extracted public tree, run the following with network access.

```sh
sh tests/prepare.sh
sh tests/http.sh fetch
sh tests/storage.sh fetch
sh tests/browser.sh fetch
```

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
