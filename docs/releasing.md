# Releasing Pulse

## Destinations

Verify the [public repository](https://github.com/cjanietz/pulse.blood)
and [private reporting route](https://github.com/cjanietz/pulse.blood/security/advisories/new)
at remote review. Verify the [stable release](https://github.com/cjanietz/pulse.blood/releases/tag/v1.0.0)
after publication. These are the only deferred links.

## Release notes template

Pulse 1.0.0 · MIT · full commit [revision]

Build server-driven Blood applications with checked HTML, native forms,
typed actions and live regions. For this migration use [Blood 0.0.25](development.md#select-blood-0025)
with store e480e909 and the locked html_dsl 2.0.0. The previously published
1.0.0 tag predates this toolchain. These instructions do not replace that tag.
Install with `blood pkg add https://github.com/cjanietz/pulse.blood.git --name=pulse --rev=[revision]`
and `blood pkg lock`. Use matching HTTP sources and build 1 assets with
protocol 1. SQLite 0.1.0 remains an optional single-host reference.
Include [tested profiles and limits], [public CI links], [verified
observations], [tagged installation and migration URLs] and [security
reporting link]. Replace every placeholder before publishing.

## Distribution review

Use a fresh full clone on main. Set `revision` to the reviewed full SHA.
Run `python3 -B tests/distribution.py audit "$revision"`. Review the
commit messages, author and committer details with `git log --format=fuller`
privately. Review every added file against [the inventory](../tests/distribution.txt).
Review licenses, notices, input provenance and any detection privately.
The scanner rejects binary files, blobs over 1 MiB, local paths and common
credential forms. It cannot certify the absence of all private information.
Stop on unresolved findings. An exception requires a reviewed change to
the policy and fresh qualification. Never rewrite public history automatically.

For a rehearsal, use an empty temporary directory outside the clone for
the outputs of `git archive --prefix=pulse/ --format=zip -o "$zip" "$revision"`
and `git archive --prefix=pulse/ --format=tar.gz -o "$tar" "$revision"`.
For publication, use the actual downloads. Run
`python3 -B tests/distribution.py archives "$revision" "$zip" "$tar"`
before unpacking either. Both must match the Git file names and bytes.

## Local, remote and released decisions

Complete [candidate readiness](readiness.md) first. Run
`python3 -B tests/release.py rehearse "$revision"` to test a synthetic
annotated tag identity, both archives and simulated hosted evidence. This
command computes the identity without creating a tag or updating any ref.
It writes only in a temporary directory. The verification commands never
publish or grant permission.

Use the same full clone and ignored `build/qualification/release/` for all
three stages. Keep a private backup elsewhere. Supply each stage's
`<stage>-review.json` independently. Copy the identity object exactly from
`build/qualification/candidate.json`. Set mode to `live`, reviewer to a
name and limitations to a nonempty account of the tested boundaries.
Use the exact ordered destinations and check names in
[the verifier](../tests/release.py). For each key in checks supply status
`passed` and sha256 of a nonempty, redacted `<stage>-<key>.log` in the
review directory. Record actual observations only. Keep the raw manual
record private. Never reuse rehearsal data. A retry invalidates its own
decision and all subsequent ones. Recheck the recorded candidate at
each stage and start over on any new candidate commit.

1. Confirm the documented limits on native IME and screen-reader speech. Run
   `sh tests/qualification.sh release` and review history, dependencies,
   support claims, automated accessibility checks, performance and limitations. Run
   `python3 -B tests/release.py local "$revision"` and verify local.json.
2. With publication authority, inspect owner, visibility, origin fetch and
   push URLs, main, existing tags and releases. Create cjanietz/pulse.blood
   empty and public only if absent. Verify description, topics, issues,
   Actions and private reporting without submitting anything. Publish only
   the reviewed main ref, without force or tag following. Confirm default
   branch, protection settings, anonymous checkout, SHA, tree and public links.
3. Follow [the public install guide](installation.md#verify-a-revision).
   Test the HTTP and storage workspaces and guided Archive extension.
   Check the main push and dispatch the full workflow on the same SHA.
   Record main and the two runs with numeric id and attempt, url, event,
   branch, sha, conclusion, jobs by name including checks, and artifacts
   mapping suite names to SHA-256 digests of the downloaded suite JSON.
   Preserve each as `pulse-checks-<id>-<attempt>/<suite>.json` under the
   review directory. Review hosted observations separately. Run
   `python3 -B tests/release.py remote "$revision"` and inspect remote.json.
4. With release authority, recheck origin, main, tag and release. Publish
   only the annotated v1.0.0 tag at the reviewed SHA. Verify object ID,
   type and peeled commit from another clone. Complete the template and
   publish a stable release. Verify the page and links anonymously.
5. Download source.zip and source.tar.gz from that release to the review
   directory. Follow the distribution checks above. Prepare and test
   each unpacked export separately, including native board, both browser
   suites, editing, durable recovery and the Archive tutorial. Repeat the
   pinned public install offline. Check reporting with appropriate access.
   Record main_at_tag, tag (name, type, object, commit), release (url, tag
   name in the tag field, object, stable boolean) and archives (zip and tar
   download hashes). Run `python3 -B tests/release.py released "$revision"`
   and retain released.json with both earlier decisions and supporting evidence.

## Interrupted publication

Read back live state before retrying an uncertain write. An exact main
needs verification only. A matching annotated tag without a release can
resume at release creation with current authorization. A matching stable
release needs remaining checks only. Stop on uncertainty or conflicts.
Leave public evidence intact. Issue corrections after tagging under a
freshly qualified version with mitigation or migration instructions.
