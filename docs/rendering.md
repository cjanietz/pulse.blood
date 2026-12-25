# Checked regions

See the [seat](../examples/seat-view.blood.example) and
[board](../examples/tasks-view.blood.example). Run `sh tests/render.sh`.
Use one screen per live mount. Begin a batch and declare top-level regions
with distinct numeric keys. Each emits one stable `pulse-KEY` wrapper
including when empty. Reserve IDs beginning with `pulse-` for the library.
Call `v.claim` for custom IDs you need checked against other regions.
The library checks registered and generated IDs, without parsing arbitrary
application markup. Only the batch registers regions. The view borrows a
bounded HTML builder through `v.render` and collects typed keys via
`v.watch`. It cannot register nested regions.

Install with a document byte budget for a complete page or omit that
argument to refresh one root. Completed fragments are inserted once.
The screen assigns the next epoch to each affected region. Unchanged
siblings keep their previous revision. The application owns record versions.
An installed snapshot includes the last successful distinct watches.
Replacing watches A/B with B/B/C leaves B/C. Declaring none removes all
interest for that region. The [topic registry](topics.md) uses these watches for live delivery.

All IDs, bytes, revisions and watches are staged. A failed document
including outer layout overflow leaves the old set intact. A newer
installation invalidates any batch begun earlier, even for another key.
Discard that stale batch and render again. Check access before every
read and install. On revocation unmount and discard the screen. Run
`blood test -k region` for the watch, failure and stale completion cases.

## Failure and recovery

| Condition | Result and action |
|---|---|
| Initial invalid context or byte limit | Html failure, no partial result. Render an independent error page |
| Duplicate registered ID or region | Duplicate, repair the keys and start another batch |
| Invalid form or empty batch | Invalid, repair the caller inputs |
| Stale mount or base epoch | Stale, check access and rebuild from the current state |
| Ordinary refresh failure | Keep the prior authorized snapshot and its watches |
| Render error following a committed write | Pass committed=true and handle Resync with an authorized read and a fresh batch. Never repeat the write |
| Access loss | Retire the mount immediately. No snapshot fallback |

The fragment and document byte limits include escaping and wrappers.
The renderer's other safety limits still apply. Run `blood test -k 'render '`
for exact UTF-8 boundaries and recovery after a single confirmed mutation.
