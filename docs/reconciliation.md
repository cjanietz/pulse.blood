# Two processes on one machine

Use [Blood 0.0.25](development.md#select-blood-0025), a single local SQLite file and its WAL, one signing
key and one public origin. This example tests two loopback processes,
a third independent writer and Chromium on macOS arm64. It assumes
local file locking and a common system clock. It does not cover network
filesystems, replication or recovery from host loss.

Prepare and run from the project root.

```sh
sh tests/storage.sh fetch
sh tests/browser.sh fetch
python3 -B tests/storage/suite.py cluster
```

The [fixture](../tests/storage/origin.py) supervises A and B on ephemeral
ports. The proxy uses a test-only cookie to pin each profile. Login selects
a pre-provisioned shared identity in this disposable database. See
[persistence](persistence.md) for running one local instance. Keep the
same working directory and PULSE_KEY across instances, set PULSE_ORIGIN
to the proxy origin and route a page's events, status and actions to
the same process. Never expose the development login to other users.

## Position and recovery

Each process owns one Reader, a new random incarnation and a local
subscription registry. A cursor means that all earlier positions have
been scheduled locally or covered by a full refresh. It says nothing
about socket delivery. New instances start at zero with no old subscriptions.
Each read captures floor, high and up to 64 rows. A publication contains
a tenant, numeric topic and domain version. Only the local process
renders HTML and sends the submitting attachment its private response.
The v1 topic encoding is described in the [storage guide](persistence.md).
Unknown tags force an authorized refresh. Hints wake a reader and never
advance its position. The registry coalesces overlapping notifications.
An exhausted target queue retires the affected stream for explicit recovery.

PULSE_POLL_MS defaults to 1000 ms, with a range of 10–60000 ms. No
cross-process notification is required. A nonempty backlog continues
immediately. A failed poll retains the cursor and retries at 125, 250,
500, 1000, 2000 and then 4000 ms. Authority failure closes affected
streams and refuses requests until revalidation. A gap takes the upper
bound before reading the six projections. All attached interests are
marked dirty, including changes in watches. Continue after the captured
bound so commits during the reload cannot disappear.

To reproduce the gap, the cluster command stops B, commits on A's store,
waits for A to refresh and prunes through high in one transaction. It
resumes B, holds the last read at a barrier and commits again. The test
checks both changes without a later mutation, then injects an unknown
topic. Only the disposable build has these barriers.

For up to six active views on the two small boards, with ten background
writes 150 ms apart and healthy local storage, allow one second to poll
and two seconds to refresh. The driver measures from before submission
through the DOM assertion using one monotonic clock. The printed timings
include browser test overhead. Outages and deliberately paused readers
are outside this bound.

## Owner failure and rollback

A foreign permitted mount returns 409. A denied session returns 403.
After a lost response check current state and the original receipt.
Do not retry the POST. Choose **Open a fresh page** and wait for every
region to arrive. **Restore draft** is offered only for compatible
in-document editor continuity and retains the original guard. A full
navigation loses memory-only edits. A changed identity loses access to
the old page. Roll back by removing the failed process from routing,
keeping the shared schema, receipts and session authority, and sending
reads to the compatible survivor. Never forward a stale command.
