# Extend the board with Archive

Start with the unmodified [board](../examples/board). Copy the three example
files named below into the HTTP client, dropping the final `.example` suffix.
Keep the server and both runtime assets unchanged. The numbered sections are
independent edits in order. Each pair replaces one literal substring on the
left with the text on the right. Preserve the indentation of the original
first line. The line containing only `=>` separates the two blocks.

## 1. Add state and a typed event

In `app.blood`, keep existing rows active by default. Register the event
with the same record and version requirements as Complete.

```edit app
done: bool = false, version:
=>
done: bool = false, archived: bool = false, version:
```

```edit app
Complete, Reopen, Delete
=>
Complete, Reopen, Archive, Delete
```

```edit app
.{ name: "delete",
=>
.{ name: "archive", message: .Archive, record: true, guarded: true },
        .{ name: "delete",
```

## 2. Guard the transition

Keep the existing authorization, lookup and stale version checks. Reject
changes to an archived row. Use the existing version increment and Board
and Task publications for successful changes.

```edit app
if edit.message == .Delete {
=>
if next.rows[i].archived { return .Denied }
        if edit.message == .Delete {
```

```edit app
if edit.message == .Rename { next.rows[i].title
=>
if edit.message == .Archive { next.rows[i].archived = true }
            else if edit.message == .Rename { next.rows[i].title
```

## 3. Preserve the filter in the URL

In `query.blood`, accept only the literal 1 and serialize it in canonical
order after the search term. Keep the existing duplicate-key rejection.

```edit query
struct Query { q:
=>
struct Query { archived: bool = false, q:
```

```edit query
"page" => {
=>
"archived" => {
                if value != "1" { return .None }
                query.archived = true
            }
            "page" => {
```

```edit query
if page > 1 { out =
=>
if query.archived { out = "${out}${sep}archived=1"; sep = "&" }
    if page > 1 { out =
```

Keep the selected row visible to the editor logic even if it leaves the
list. Filter before counting, searching or paging so each set has its own totals.

```edit query
result.total += 1
=>
if t.archived != query.archived { continue }
        result.total += 1
```

## 4. Render links, search state and controls

In `views.blood`, make the archive read-only. Reuse the current form and
the query-aware navigation helpers. Preserve the search filter on GET.

```edit views
let edit = writable(ctx.scope)
=>
let edit = writable(ctx.scope) && !query.archived
```

```edit views
h.h1("Board ${id}")
=>
h.h1("Board ${id}")
            if query.archived { nav(mut h, base, "Active") }
            else { nav(mut h, "${base}?archived=1", "Archived") }
```

```edit views
f.label("search", "Search tasks")
=>
if query.archived { f.input("archive-filter", .Hidden, .{ name: .Some("archived"), value: .Some("1") }) }
                f.label("search", "Search tasks")
```

```edit views
.{ event: "delete", label: "Delete" }
=>
.{ event: "archive", label: "Archive" },
                              .{ event: "delete", label: "Delete" }
```

## 5. Retire a stale editor

Within the existing Task watch, replace the form with a removal notice
when another user archives the selected row. Leave other drafts alone.

```edit views
if list.selected is .Some(t) {
=>
if list.selected is .Some(t) {
                if t.archived {
                    v.render { h => h.p("Task archived.", html_dsl.Attrs.new().role("status").data("pulse-removed", "${query.edit}")) }
                    return
                }
```

## 6. Check the result

Run `sh tests/http.sh board-guide-test` after [preparation](browser.md).
To try it yourself use `sh tests/http.sh board-guide`. Open the active list
and Archived as Alice. In two Bob tabs edit Coffee. Submit an empty title
in one, then select text in an unsaved draft in the other. Archive Tea as
Alice. Active now has two tasks, Archived one. Check the selection and
version remain intact and the error stays in its own tab. With scripting
disabled archive Milk and follow the redirect. Only Coffee remains active.
Stop the server with Ctrl-C. Repeat the test against the independent patch
using `sh tests/board.sh archive-test`.
