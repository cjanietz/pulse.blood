# Browser runtime

## Run the two pages

Use the [HTTP workspace](http.md) and its prepared packages. Select
[Blood 0.0.25 and Clang 16+](development.md#select-blood-0025). Keep the
same private browser cache for preparation and verification. From the
checkout root run the following commands.

```sh
sh tests/http.sh fetch
sh tests/browser.sh serve
```

Open the printed /seats/7 URL in two browser profiles. Wait for Live.
Reserve the seat. The second profile sees that somebody else has it.
Release and switch profiles. Disable scripting to try the same POST and
303 journey. Other people's changes then require a manual refresh.

Visit /tasks/1 on the same origin in two tabs. Submit an empty title in one
tab. Only that tab shows the field error. Rename to Coffee and watch the
headings change in both tabs. Complete and Delete share one form. This
minimal fixture demonstrates submitter selection, not a persistent board.
Stop with Ctrl-C. The server discards all records and the guest signing key.

## Application contract

The [Blood host](../examples/live/server.blood.example) registers versioned
same-origin assets. Both [views](../examples/live/app.blood.example) use
the same [runtime](../assets/pulse.js) without a bundler or custom client
scripts. The server owns the application model. Applications supply
their own access policy, synchronous view and typed handlers.

1. Install the checked page with the adapter. The live shell includes
   data-protocol, data-build, data-mount and data-page on the body.
   Give each region a stable numeric key under the main element with ID
   pulse. Register the same keys when opening the mount.
2. Use generated forms with a stable key, URL-encoded POST and the canonical
   page path plus /action. The runtime captures successful controls before
   sending, including the selected submitter. Search, file controls,
   unsupported encodings, target overrides and unconnected forms use
   native handling. When the runtime is unavailable, no setup is needed.
3. Listen for the [v1 events](live.md) through one EventSource. The
   connection status is separate from all regions. Equal revisions confirm
   initial synchronization without changing the DOM. Only a strictly newer
   matching root can replace a region. A ready event must cover every key.
4. A pending form blocks duplicate activation. Its private acknowledgement
   and HTTP status can arrive in either order. The POST body never replaces
   HTML. A confirmed rejection releases pending state. If either signal
   is lost for eight seconds the status reports uncertainty and Pulse
   checks the mount by GET. Check the refreshed state before trying again.

Pulse closes an interrupted stream, checks the mount with bounded retry
intervals and resumes from full snapshots. On history restoration the
runtime holds actions until the new connection synchronizes. An expired
mount or incompatible build requires the fresh-page link. Denied access
clears protected regions. A failed POST is never retried automatically.

The runtime replaces complete roots and restores focus by stable ID where
possible. The [board](board.md) also opts into search and paging.
See [concurrent editing](editing.md) for private draft handling, selection,
composition and deliberate conflict recovery.

## Verify Chromium and Firefox

Install Python 3.11 with venv support. With HTTP dependencies prepared, run

```sh
sh tests/browser.sh fetch
sh tests/browser.sh test
sh tests/board.sh test
PULSE_BROWSER=firefox sh tests/browser.sh test
PULSE_BROWSER=firefox sh tests/board.sh test
```

Preparation installs Playwright 1.58.0 and Chromium headless shell
145.0.7632.6 in the default environment and Playwright 1.66.1 with Firefox
162.0.1 in a separate environment. Firefox 146 timed out during startup on
the macOS 27.2.1 arm64 reference host. Each engine checks its own binary and [asset hashes](../tests/assets.json)
before running. Review and refresh those SHA-256 values with any intentional
asset change. Only preparation downloads packages. The seat command requires seven named journeys. The board command also
checks concurrent editing and a separate Archive build. Each engine prints
its completed journey names. Only Chromium emits the optional CDP
walkthrough measurements. For the [protocol suite](live.md), use
`PULSE_BROWSER=firefox sh tests/conformance.sh` to select Firefox. Each run uses a temporary
workspace and ephemeral loopback listener.

The suite races isolated sessions, checks private feedback, forcibly
replaces a real stream and drops a committed POST response. It also
injects protocol events to test malformed roots, precision, pending
commands, history callbacks and terminal recovery deterministically.
The restoration check simulates persisted page lifecycle events. It
does not measure browser history cache eligibility or proxy behavior.

## Interrupted runs

Run `python3 -B tests/qualification/browser_cleanup.py` after preparation.
It keeps the Firefox result while timing out and interrupting disposable
Chromium workers, then checks the process group, temporary directory and
loopback port. Each engine has a separate CI result. If one fails, rerun
its seat and board commands with the same `PULSE_BROWSER` setting. A missing
engine or incomplete journey prevents qualification. Never kill unrelated
browser processes or reuse a partial run as release evidence.
