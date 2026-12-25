# Editing while others write

Start the [board](board.md) and open `/boards/7?edit=2` in two profiles.
In Bob's window type a draft and select some text. Have Alice save a new name.
Bob sees the latest value and keeps his text, selection and base version.
Open a second tab as Bob to see that private feedback stays in its own tab.

* **Keep editing** returns focus without changing the guard. Saving an old
  version returns 409. Even a record outside the active search can be reviewed.
* **Reload latest** discards local work and uses the authorized value and version.
* **Review and resubmit** accepts the displayed version. Press Save separately
  to send the command. An intervening write can still produce another conflict.
* **Task deleted** leaves a read-only copy and a Discard draft button.
  Pulse cannot recreate the task or move the draft to its replacement.

## What survives

The board opts into [keyed feedback](forms.md) and issues a continuity value
bound to session, principal, tenant and board. Only a fresh authorized document
can establish continuity. The value grants no access. Each draft belongs to
one mount, root, form and record or creation slot. It carries a local sequence,
editable values and the original write guard. Hidden credentials, action URLs
and permissions come from the server on each render.

A document holds 16 drafts of at most 4096 UTF-8 bytes each, measured as the
JSON array of control IDs, types and values. The previous value is restored
and a limit is announced on overflow. A composing control or a file selection
holds back its root, with one validated snapshot up to 65536 JS code units
per root. Other regions advance. Clear the file selection to release that root.
File forms use native submission. Pulse never reconstructs a file value.

The shared runtime keeps drafts in page memory. It does not put them in
browser storage, history, query strings or metrics. A temporary disconnect
checks the mount and receives current snapshots. If the mount expired, use
Open a fresh page. Compatible in-page navigation and remounts require
**Restore draft** before the new editor can use the old text and guard.
Return to the same editor to recover a draft when navigating between rows.
A different owner loses access to those drafts. Denial clears protected
content immediately. History-cached pages stay hidden through reauthorization.
A full navigation may prompt for unsaved work where supported. Closing,
reloading or losing the document can permanently lose the draft.

## Saving

One request per editor may be pending. Typing can continue. Pulse captures
the successful submitter, editor identity, sequence and guard before sending.
An acknowledgement only counts for the active attachment and request.

| Evidence | Result |
| --- | --- |
| Either success signal alone | Wait up to eight seconds for its counterpart |
| HTTP 204 and matching private 204 | Clear only the exact submitted edit |
| A later edit exists | Keep the newer values, caret and original guard |
| Matching 422 or 409 | Keep input and link the field error to the attempted edit |
| Definite malformed request | Release pending state and report rejection |
| Access denied | Discard private state and stop interaction |
| Lost, timed out or inconsistent result | Report uncertainty, reconnect by GET and inspect current state before retrying |

The runtime never retries a write. Neither matching text nor a new revision
proves which writer committed. A subsequent save is an explicit new command.

## Manual keyboard, screen reader and IME walkthrough

1. Enable a screen reader. Tab from Search to a row, follow Edit and submit
   a blank title with Enter. Check the linked error is read with the field
   and that focus returns to the surviving control.
2. Select text backwards. In another window complete another task. Verify
   the selection and scroll stay fixed. Delete a focused row and listen for
   the update while focus moves to the Tasks heading.
3. Switch to a composition input method. Start a multistage conversion in
   Edit title. Rename the task twice from another profile. Check the candidate
   window stays open and count changes continue. Commit the conversion and
   check only the newest authorized value appears for review.
4. Save once while typing ahead. Check Saving and the final result are announced
   and the newer input remains. Repeat with the network disconnected.

The two [browser suites](browser.md) exercise keyboard submission, focus,
accessible names, error descriptions, selection, scroll and synthetic
composition. They deliberately remove a label and reload a live document
to verify both faults are detected. These checks cannot establish what
a screen reader says or whether the platform candidate window stays open.

### Record a hands-on run

Use the versions in the [browser guide](browser.md) in visible windows.
The default automated Chromium download is a headless shell. Use the
matching full browser for the walkthrough. Verify the running versions
before recording observations. Start a clean board with
`sh tests/board.sh serve` and use two separate profiles. Restart between
scenarios to restore the seed data. Keep the editor on Coffee and use
Tea for unrelated updates. For step 3 also change Coffee twice in the
second profile. A concurrent change can require explicit review before
another save.

Run `python3 -B tests/qualification/accessibility.py template` once from
the checkout root. It creates a new local `build/qualification/manual.json`
with the current build fingerprint, platform, required browser versions and
unverified observations. It refuses to overwrite an existing report.
Keep previous reports separately when changing builds.

For each engine, enter the actual screen reader and input method names
and versions under their respective tool fields. Set each result to
`pass`, `fail` or `unverified` from what you observe. Leave unavailable
observations unverified. Keep form contents and personal data out of reports.

| Walkthrough | Record a pass only when |
|---|---|
| 1 · validation | The reader announces the error associated with the focused field. |
| 2 · focus-change | The reader announces the replacement and reaches the Tasks heading. |
| 3 · candidate-continuity, committed-text, latest-review | The platform chooser stays open, the selected conversion lands intact and the newest peer change is available for review. |
| 4 · saving, final-status, uncertain-status | The reader announces the pending state, then completion, and identifies the uncertain outcome on a lost response. |
| 4 · typing-ahead | Newer text survives the earlier acknowledgement with selection intact. |

Run `python3 -B tests/qualification/accessibility.py check` to print the
four engine and tool outcomes. The command exits unsuccessfully on any
missing or failed observation or mismatched build. Use
`python3 -B tests/qualification/accessibility.py controls` to verify the
decision logic without producing review evidence.

## Add Archive in Blood

Run `sh tests/board.sh archive` after the normal board preparation. The command
copies the public example into a fresh client and applies the
[complete extension diff](../examples/board/archive.patch) with
`patch -s -p0` from the generated workspace root before building.
Run `sh tests/board.sh archive-test` to repeat the native and live checks.

The patch adds a guarded Archive binding, a flag and a versioned transition
in the task model. Query parsing accepts `archived=1`. The projection selects
the active or archived set before counting and searching. Views add a button
and links. The existing typed board watch refreshes both sets. The transport,
framework and browser assets are unchanged. Archive Tea while Bob edits Coffee.
Check that Tea moves to the archive and Bob's selection survives. Repeat from
a scripts-disabled window with Milk.
