# Pulse Inspector

Use the local inspector to explain why an application refreshed a region.
It runs beside one development host. For production counters, use the
[aggregate recorder](observability.md).

## Prepare the workspace

Select the [isolated Blood 0.0.25 environment](development.md#select-blood-0025)
with Clang 16+, Python 3.11 and POSIX sh on macOS arm64. Prepare all three
graphs from the source root. The memory client and viewer use the HTTP
lock. The durable pair also uses SQLite and shares the storage lock.
Both use one html_dsl 2.0.0 renderer and the separate native html package.

```sh
sh tests/prepare.sh
sh tests/http.sh fetch
sh tests/storage.sh fetch
```

The remaining probes work offline in a private temporary directory.
They compile the [optional package](../inspect/package.blood), board and
viewer with one copy of the HTTP lock and one renderer revision. The
ordinary core consumer still uses an empty grant list. Run the probes
individually to diagnose a setup problem.

```sh
sh tests/inspect.sh workspace
sh tests/inspect.sh timing
sh tests/inspect.sh socket
```

The timing probe measures a selected body through checked fragment
completion and verifies that a skipped sibling has no duration. The
compiler must reject storing the callback. The socket probe fills a
private socket, closes its reader, then requests the board from the same
host. Each probe removes its workspace and stops its own processes.

## Start a private development session

From a controlling terminal, choose one command. The first uses the
in-memory board. The second initializes a disposable SQLite demo with
test accounts. The SQLite option needs the storage cache prepared above.

```sh
sh tools/inspect.sh memory
sh tools/inspect.sh durable
```

1. Open the **Board** address printed on the terminal. The durable demo
   signs in through its local demo route. Both variants use new state.
2. Open the separate **Inspector** address in another tab. Paste one of
   the six one-time codes into the access form. Keep this terminal private.
   The launcher sends codes only to its controlling terminal. Never paste
   a code into an address, log or issue report.
3. Use a fresh code for each additional tab or reload. Codes expire after
   two minutes. Eight exchange attempts are available per ten seconds.
   Four viewers can read concurrently. A fifth can retry the same unused
   code when a viewer signs out or goes idle for 60 seconds. A new run
   revokes all previous codes and credentials.
4. Press **Ctrl+C** in the terminal to stop both processes and delete
   the temporary workspace, including the demo database. To disable
   inspection, start the usual board with `sh tests/board.sh serve` or
   start your ordinary durable host without `PULSE_INSPECT`. The assets,
   event protocol and storage schema are unchanged.

The [launcher](../tools/inspect.sh) builds development entry points from
the same example sources. Each binds an ephemeral port on 127.0.0.1.
Only demo mode with explicit development activation and a connected
private descriptor starts inspection. Production settings, including
loopback behind a proxy, are refused. `PULSE_REPORT=1` continues to mean
aggregate reporting alone. If the inspector exits, the board keeps
running, drops its diagnostic state and returns to ordinary rendering
and idle waits. Restart the development pair
to begin a new run.

The service checks the destination host and origin before exchanging a
code in a POST body. The resulting bearer credential lives in the tab's
memory and goes in an authorization header. Responses forbid caching and
framing. No application cookie, mount proof or request flag grants access.
The [terminal rehearsal](../tests/inspect/rehearse.py) exercises both
commands and verifies that interruption closes both listeners.

## Read a record

The one-way channel starts with two little-endian 64-bit words containing
the format version and run. The private format has version 1. Each record occupies 128 bytes, sixteen
little-endian unsigned words. The first five are version, run, sequence,
source time in monotonic nanoseconds and envelope × 256 plus event number.
The remaining words are page, connection, region, topic, action,
publication, refresh, code, value, limit and detail. Zero in a reference
position means unavailable. Each run has an independent alias allocator.
The inspector never uses application record IDs as labels.

Browser JSON omits the version word shared by the response and sends the
event number as a number. The other fields are decimal strings so a caller
can compare sequences with integer precision even when two clock samples
are equal. This publication has no submitting action and shares its clock
tick with the following subscriber visit. The [codec test](../tests/inspect/codec.blood.example)
round-trips both observations.

```text
["7","9007199254740993","10",10,"0","0","0","2","0","9","0","1","18446744073709551615","0","0"]
```

The host samples its monotonic clock at dispatch boundaries. Timestamp
units have one-nanosecond resolution in the record. Actual clock precision
depends on the host. Sequence establishes order within a run. Elapsed
times require explicit start and end measurements.

## Understand missing information

The reference profile reserves up to 4 MiB of diagnostic data in each
process, including owner indexes, state transfer and bounded buffers. This
is separate from process RSS, the HTTP reactor and browser memory. A
regular host allocates no history. On **Performance**, trace payload counts
the current state and history rows at their in-memory size. The capture
budget also includes reserved slots, indexes and buffers.
A checkpoint is the live state at one
sequence. The reader installs it only after the matching end marker and
then accepts consecutive events in that run.

- **Eviction** means fully captured history aged past 4,096 entries.
  A stale cursor needs a new checkpoint. Readers inside the window continue.
- **Capture loss** means a budget or a blocked exporter prevented complete
  observation. The next state transfer reports the gap, even if the
  application is now idle. A truncated current state stays marked incomplete.
- **Omitted causes** mean that a refresh has more contributing references
  than the capture limit. Known contributors stay visible. Missing links
  cannot be reconstructed from timing.
- **Restart** means that all prior links have expired. Matching sequences
  in two runs do not refer to the same event.

## Follow a merged refresh

A board publication visits the list and count on each subscribed page in
its tenant. A task publication can also reach the open editor. A private
validation message belongs to the sender alone. To see the difference
between eligible targets and work actually done, compare the publication,
subscriber visits and selections in that order.

For example, if two board publications and one task publication reach a
region watching both before dispatch, its selection links all three to
one refresh. Each subscriber has its own progress. A region already
refreshed before the second publication keeps its original explanation.
A new subscriber starts at the current publication number. A full route
refresh preserves pending selective causes only on affected regions.
The default history of causes per selection retains eight entries and
reports the omitted count.

An overflowed attachment closes without a successful delivery. The next
join synchronizes from current authorized state. A feed gap triggers a
full recovery instead of replaying commands. Detach removes live watches
immediately. A page during grace can still show its last installed
revision. Expiry removes it from current state. The [audience check](../tests/inspect/audience.blood.example)
compares those links with the actual installed watches, including another
tenant, another board and a seat with the same numeric key.

## Distinguish shared changes from private feedback

The in-memory board binds a request to a temporary action reference
after validating the page, live connection and input. Only a committed
decision publishes topics. Completing a task can publish both Board and
Task even when no editor is watching the latter. An unchanged write can
return the same HTTP 204 with no publication. A native success redirects
with 303. Validation and conflict can update the originating editor and
enqueue a private acknowledgment without touching a peer.

The SQLite board hands a temporary reference to its bounded worker.
The worker reports its decision even when the originating page has gone.
The feed is the sole source of shared refreshes. It may arrive before
settlement, and a delayed notification cannot turn a feed entry into a
second action. The lag measurement counts positions left after a successful
poll. A failed poll marks the previous measurement stale. A gap requires
full recovery. Independently published changes have no submitting action.

## Interpret timing and delivery

| Evidence | Meaning |
|---|---|
| Request dispatch | One reactor dispatch with its submission count. The pure HTTP callback has no per-command clock. |
| Worker duration | Time spent executing the individual durable command. |
| View and frame batches | The view call and the wider frame construction call, reported separately. |
| Region duration | One executed live body through fragment checking. Untimed calls, including native draws, remain unavailable. |
| Attempt | Zero is the first read. Later attempts share its refresh reference. A failed attempt leaves the previous installation intact. |
| Installed | Revision and checked HTML bytes, including the region wrapper. |
| Encoded | JSON data bytes after escaping, excluding SSE framing. Size refusal can occur after installation. |
| Handoff | Immediate send, queued, overflow, closure, stale connection, withheld authorization or abandoned output. Queue size and limit are bytes on one connection. |

An acknowledgment is a separate handoff. A queued snapshot can later time
out. No server observation proves the browser received or displayed it.

## Tune diagnostic rules

The inspector evaluates observations in delivery order using the host
clock. Each viewer starts with the same defaults and can change one rule
at a time. Thresholds are positive integers and include equality. Percent
thresholds allow 1 through 100. Only rolling rules accept a window, from
1 through 600000 milliseconds. Enter zero for other rules. Invalid input
names the problem and leaves the previous configuration intact. Changing
a rule reconsiders retained measurements for that viewer.

| Code | Measurement | Scope | Threshold | Unit | Window in ms | Suggested check |
|---|---|---|---:|---|---:|---|
| PULSE-D001 | Region time | Timed region attempt | 16000000 | ns | — | Inspect this region's projection and markup. |
| PULSE-D002 | Snapshot size | Encoded snapshot | 32768 | bytes | — | Compare escaped bytes with checked HTML and page the list. |
| PULSE-D003 | Render retries | Refresh | 2 | retries | — | Check changing reads and stale installations. |
| PULSE-D004 | Refresh rate | Live region | 10 | installs | 1000 | Review the publishers and the region's watch scope. |
| PULSE-D005 | Topic audience | Publication | 64 | targets | — | Compare the topic's members with the intended audience. |
| PULSE-D006 | Queue pressure | Connection | 80 | percent | — | Check slow readers, encoded size and the connection limit. |
| PULSE-D007 | Reattachments | Page | 3 | rejoins | 30000 | Check close reasons and proxy timeouts. |
| PULSE-D008 | Synchronization failures | Page | 2 | failures | — | Check readiness, rendering and authorization before handoff. |
| PULSE-D009 | Feed lag | Reader | 64 | positions | — | Check feed progress and writer contention. |
| PULSE-D010 | Missing observations | Run | 1 | losses | 10000 | Check capture capacity, omitted causes and exporter progress. |

D001 starts at 16 ms. It ignores untimed bodies. D002 starts at 32 KiB
of escaped JSON data and includes measured size refusals. D003 starts
counting after attempt zero. These observations and D005 are historical.
Several reasons for a single installation count once for D004. D005
counts eligible members before the registry merges targets. D006 compares
bytes to the exact per-connection fraction, with no rounding before the
comparison. D007 excludes the initial join. D008 counts a failed ready
handoff on a closed attachment and resets on success. A failed feed poll
makes the previous D009 result stale.

D010 uses changes in the independent loss and omitted-cause counters.
Ordinary history eviction leaves these counters alone. Rolling windows
include the newest sample and exclude samples exactly one window old.
A complete recovery resolves a warning. A gap leaves the affected rates
incomplete until their windows are complete again. A synchronization
streak with missing history needs a known success. The dashboard identifies
retired scopes and expired evidence. Findings are advisory and cannot
replay an operation.

Up to 128 findings and 4096 rolling samples are kept for each viewer.
Older historical and resolved findings leave first. One slot is reserved
for loss reporting. A full active set is flagged as limited. The [rule
checks](../tests/inspect/rules.blood.example) drive the source clock and
exercise real merged refreshes. The [catalog check](../tests/inspect/catalog.py)
compares this table to the authenticated service.

## Follow a refresh with the keyboard

1. Open two pages on the same board. In the second page, edit a different
   task and leave the draft unsaved. Connect the inspector. Use **Tab**
   and **Shift+Tab** to move between controls and **Enter** to activate.
   The outline marks keyboard focus.
2. Choose **Pages**, then a page button. Follow its **List** region to the
   **Board** topic. Follow another watching region back to its page. Each
   page, connection, topic and region has a temporary reference within
   this run. The list excludes subscriptions after detach.
3. Complete the first task in the first page. Under **Actions**, select
   **Complete**. Follow a shared publication to the other page's list.
   Read **Why refresh**, then **Attempts and delivery**. Follow the
   action back and compare the sender's private feedback. A failed
   installation leaves the last successful revision visible.
4. Choose **Timeline** and filter by page, topic, event kind or outcome.
   A table shows at most 20 results. Use **Next** or **Previous** to
   change pages. **Pause** stops this reader. **Resume** catches up or
   labels a history gap. **Clear history** hides this viewer's previous
   events while keeping current state and other readers intact.
5. Choose **Performance** to compare samples in the visible interval.
   Percentiles use the nearest rank. Select a peak to see the observation.
   Under **Diagnostics**, choose a rule, enter its threshold and applicable
   window, and activate **Apply rule**. Select a finding and follow the
   evidence link. An expired selection remains labelled as expired.
6. **Sign out** releases this viewer. Closing an abandoned tab lets its
   session expire. A paused viewer clears its display after 60 seconds
   without an authenticated read. The service uses a 250 ms live polling interval with
   one read at a time. A delayed or disconnected source displays stale
   values until recovery or expiry. Unavailable measurements and
   incomplete intervals have separate labels. A measured zero is numeric.

The [dashboard journeys](../tests/inspect/dashboard.py) use each pinned
browser independently. Prepare both engines as described in the
[development guide](development.md), then run these commands from the
source root.

```sh
PULSE_BROWSER=chromium sh tests/inspect.sh browser
PULSE_BROWSER=firefox sh tests/inspect.sh browser
```

## Verify the inspector

After [preparation](qualification.md#prepare), run the same checks from
the checkout or an extracted public tree.

```sh
sh tests/inspect.sh qualify
```

Expect separate results for `inspector`, `inspect-chromium` and
`inspect-firefox`. A missing engine fails the combined command and leaves
the other engine's result visible. Run `sh tests/inspect.sh engines` to
repeat only the two browser suites. Each one checks the dashboard and the
[concurrent board](../tests/inspect/acceptance.py) with inspection off,
on, stalled and disconnected. The test compares renderer entries, stream
targets, write outcomes and the other editor's selection. Deliberately
incorrect private owners and missing publication links must fail.

The routine checks include [durable recovery](../tests/inspect/durable.py),
the two launcher interruption cases and rejection of incomplete timing
reports. They retain no event log, credential, page content or database.
Only fixed case names and outcomes enter the qualification inventory.
See [inspector overhead](performance.md#inspector-overhead) for the
separate release-build measurement and its limitations.
