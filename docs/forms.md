# Native forms

Build a typed action table with `pulse.bindings`. The [seat](../examples/seat-view.blood.example)
and [board](../examples/tasks-view.blood.example) show how to pass that
table to `v.form`. Run `sh tests/render.sh` to compile the complete clients.
All sample tokens are inert fixtures. These examples render HTML offline.

Use a nonzero mount ID, a same-origin path such as `/action`, a CSRF proof
from the adapter and a stable form key within the region. Bind a record ID
when the binding selects a record and a record version when it guards a
write. Never submit the display revision as the write precondition.

| Control name | Owner and behavior |
|---|---|
| mount, csrf | The HTTP adapter verifies both before decoding an action |
| event | Hidden for one action, selected submit button value for multiple actions |
| id, version | Typed unsigned descriptor fields when requested by the binding |
| Declared text fields | One scalar per field, including an explicitly blank value |

The mount value is the opaque result of `page.wire()`, including the
incarnation. Compare the entire value against the verified session’s live
mount. A reused numeric ID alone is insufficient.

Multiple choices on the same form must accept the same fields. Missing
or competing events fail decoding. Preserve repeated pairs until validation.
The HTTP adapter must still verify the method, request limits, origin,
session, mount ownership, CSRF and object permission. A hidden input
provides no proof by itself.

Derive the key from row identity so reordering preserves each label target.
Use a private validation outcome when supplying an erroneous value and its
message. A nonempty error produces an alert associated with the invalid
field. Remove the error on correction. Use `v.status` once per region for
ordinary feedback. Run `blood test -k 'native controls'` for round trips
and `blood test -k 'accessible feedback'` for the two-tab and reorder checks.

For several independent editors, see [keyed feedback](lifecycle.md#several-editors-on-one-mount).
Set `protect` on a text editor with stable root and form keys. Supply
`feedback_request` from its own private result. Render the original version
as the write guard, with `current` and `latest` describing the authorized
record for review. These data attributes never enter the action field list.
The [board views](../examples/board/views.blood.example) illustrate both
creation and guarded updates.
