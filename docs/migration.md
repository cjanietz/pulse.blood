# Migrate one form at a time

Start with the seat. Keep the existing POST endpoint, CSRF field, version
and submitter. On the server derive tenant and principal from the session,
validate origin and ownership on every command and authorize each read.

| Existing HTML or HTMX behavior | Pulse change |
|---|---|
| Form POST, then 303 and GET | Keep the native action. Bind Reserve to the typed message and validate the version in the transition. |
| `hx-post` targeting a seat fragment with `hx-swap="outerHTML"` | Remove the old handler and target attributes. Give the seat one stable region and watch the seat topic. |
| Out-of-band totals | Watch the board in both the list and totals regions. Publish once on commit. |
| Error fragment next to an input | Return validation and render its field error only for the originating mount and editor. |
| Boosted links and pushed URLs | Keep a canonical GET for filters and paging. Enable Pulse navigation for approved same-origin links only. |

Use [the seat forms](../examples/live/app.blood.example) with
[the HTTP host](../examples/live/server.blood.example). First run
`sh tests/http.sh native` and check the winning redirect and stale
conflict. After [browser preparation](browser.md), run
`sh tests/http.sh migration`. It submits a native form with HTMX attributes
and scripting off, then opens the same seat with the bundled runtime,
checks that no HTMX owner remains, releases live, and verifies a native GET.
This tests migration and fallback without installing a particular HTMX version.

To roll back, serve the native document without the enhancement, then
restore the original handler on a fresh GET. Never attach both runtimes
to one root. Retain the same server guards. A disconnected draft lives
in the browser. Review the current record before saving again. For an
uncertain result check persisted state or its receipt before any new action.
