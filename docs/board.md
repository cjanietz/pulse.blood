# Task board

Select [Blood 0.0.25](development.md#select-blood-0025) and keep the
[prepared HTTP packages](http.md) in that private environment. From a checkout
or public export, these commands prepare the inputs once and start a local board.

```sh
sh tests/http.sh fetch
sh tests/browser.sh fetch
sh tests/board.sh serve
```

Open the printed loopback URL. Ctrl-C stops the listener. Restart to reset the
two boards to Tea, Coffee and Milk. All data is temporary. The example runs
as an independent client in a disposable workspace. It uses only the locked
packages, public Pulse APIs and the same two assets as the seat.

After preparation the following checks run offline.

```sh
sh tests/board.sh native
sh tests/board.sh test
```

## Walkthrough

Disable scripts. Try an empty New task and follow its linked error. Add a task,
follow Next, select Edit, change its title and Save. Complete and Reopen the row.
Search by pressing Enter, then Delete. Empty the search and submit again. Delete
the last task on page two. The redirect returns to page one. Refresh to see
changes by peers. Titles accept 1–100 UTF-8 bytes and each board holds 100 tasks.
Repeated Complete or Reopen at the current version leaves that version intact.

With scripts enabled, wait for Live. Open board 7 in two browser profiles.
In one, search for `tea`. In the other, edit Coffee to Green tea and back.
The matching row enters and leaves the first window without navigation.
Complete Tea from a scripts-disabled window and check the count in both.
Open a second tab of the editor and try a blank Save in the first. Only the
origin shows the error. Board 8 stays unchanged. For testing, new guest profiles
can enter via `/demo/2` for another tenant or `/demo/3` for a board 7 reader.
These loopback identities are unsuitable for production.

## Navigation contract

Each mount stores its validated query. The resource and verified session select
the model. The six roots own search, list, count, create, editor and notice.
List and count each watch the board once. The editor watches its selected
record, even outside the filter. Reads match a case-sensitive substring in
ascending ID order. Totals include all authorized rows before filtering.

`/boards/7?q=Green%20tea&page=2&edit=3` selects a query, page and optional
editor. Limit the encoded query to 400 bytes and q to 100 decoded UTF-8 bytes.
Scalar keys appear once. Numeric values are positive u64s. Links omit empty
search and page one. The server clamps page before computing the two-row offset.
An explicit GET remains native. Marked input waits 300 ms after typing or
composition, resets paging and replaces the history entry. Marked links push
one. Back and forward fetch a fresh authorized document. A clamped live page
replaces its entry. Superseded streams close and mounts expire after 30 seconds
detached or five minutes never attached. Capacity is 128 mounts and 64 streams.

Failed enhanced GETs keep the current page and offer a native link. Enter also
works. A refusal clears the protected area. Stale replies cannot install an
older mount. Enhanced writes use the same guarded operations as native POSTs.

## Local baseline

The browser job runs the same native and live walkthrough on new processes.
Each JSON line reports one sample from Playwright 1.58.0 and Chromium
145.0.7632.6 on Apple silicon with Blood 0.0.20. The harness counts CDP request
starts including redirects and assets, decoded response bytes from
Network.dataReceived (excluding transport headers), six rendered roots per
authorized document plus each SSE snapshot, and monotonic wall time through
the visible assertion. Search includes debounce. Timing and cache effects vary.
Only fixed step labels and numbers are emitted. Never log URLs, bodies or cookies.

| Step | Native requests / roots / bytes / ms | Live requests / roots / bytes / ms |
| --- | --- | --- |
| invalid | 2 / 6 / 3261 / 75 | 1 / 1 / 1178 / 50 |
| create | 3 / 6 / 3099 / 38 | 1 / 3 / 3112 / 29 |
| page | 2 / 6 / 3136 / 27 | 2 / 12 / 7129 / 121 |
| edit | 2 / 6 / 3858 / 24 | 2 / 12 / 8631 / 116 |
| rename | 3 / 6 / 3852 / 33 | 1 / 3 / 3362 / 30 |
| search | 3 / 6 / 2478 / 19 | 3 / 12 / 5753 / 358 |
| complete | 3 / 6 / 2490 / 34 | 1 / 3 / 1913 / 18 |
| reopen | 3 / 6 / 2478 / 32 | 1 / 3 / 1903 / 23 |
| delete | 3 / 6 / 1851 / 33 | 1 / 3 / 1222 / 34 |
| enter | 3 / 6 / 3107 / 20 | 5 / 12 / 21971 / 16 |
| clamp | 3 / 6 / 3053 / 34 | 3 / 15 / 9482 / 58 |

### With concurrent editing enabled

The table above records the initial board before editor protection. In a
second clean export with the same tools and one sample per step, live rename
still used one request and three roots. It transferred 3472 decoded bytes and
took 33 ms. Native rename used three requests, six roots, 4161 bytes and
32 ms. Search now keeps the selected record independent of filter membership.
With that editor open, live completion delivered a fourth root to refresh
its guard and review state (3037 bytes, 17 ms). These individual samples
describe the cost of the walkthrough and do not establish latency targets.
