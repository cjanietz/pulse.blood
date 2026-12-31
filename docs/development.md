# Development

## Optional local planning files

Git keeps local excludes in the repository's administrative directory.
Clones do not inherit them. If you use OpenSpec or a local roadmap, run
this from the checkout root before staging files. Repeating the block
preserves custom rules and skips entries already present.

```sh
(
set -eu
root=$(git rev-parse --show-toplevel)
if [ "$root" != "$(pwd -P)" ]; then
    echo "Run from the repository root at $root" >&2
    exit 1
fi
exclude=$(git rev-parse --git-path info/exclude)
mkdir -p "$(dirname "$exclude")"
touch "$exclude"
while IFS= read -r rule; do
    if ! grep -Fqx "$rule" "$exclude"; then
        printf '\n%s\n' "$rule" >> "$exclude"
    fi
done <<'RULES'
/openspec/
/.openspec/
/.agents/skills/openspec-*/
/.codex/skills/openspec-*/
/.claude/skills/openspec-*/
/.claude/commands/opsx/
/.github/prompts/opsx-*
/MILESTONES.md
RULES
)
```

Check a rule with `git check-ignore -v --no-index openspec/config.yaml`.
The source should end in `info/exclude`. Shared project rules live in
`.gitignore`. Public guides, examples, CI and package locks stay trackable.

## Check the index

Ignore rules leave previously staged files in the index. Review the
following output before committing. The check fails if ignored files
are indexed, including any local planning files covered by the rules
above. Review flagged paths individually before changing the index.

```sh
(
set -eu
git status --short --untracked-files=all
git diff --cached --name-only
indexed=$(git ls-files --cached --ignored --exclude-standard)
if [ -n "$indexed" ]; then
    printf 'Review ignored files in the index:\n%s\n' "$indexed" >&2
    exit 1
fi
)
```

## Select Blood 0.0.25

Use macOS arm64, Clang 16 or newer, Git, POSIX sh and Python 3.11.
From the checkout root start a fresh `sh` subshell for this run. Verify
the [official release](https://github.com/anomalyco/blood/releases/tag/v0.0.25)
before extracting. Keep the whole distribution together. The following
commands run inside that shell.

```sh
set -eu
umask 077
private=$(mktemp -d)
private=$(cd "$private" && pwd -P)
export PULSE_TOOLCHAIN="$private/toolchain" PULSE_CACHE="$private/cache"
mkdir "$PULSE_TOOLCHAIN" "$PULSE_CACHE"
curl -fsSL --retry 3 https://github.com/anomalyco/blood/releases/download/v0.0.25/blood-0.0.25-macos-arm64.tar.gz -o "$private/blood.tar.gz"
echo "d480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566  $private/blood.tar.gz" | shasum -a 256 -c -
tar -xzf "$private/blood.tar.gz" -C "$PULSE_TOOLCHAIN"
. ./tests/environment.sh
sh tests/toolchain.sh
```

Expect `blood 0.0.25 (store vintage #e480e909)` and one executed probe.
[Selection checks](../tests/runtime.py) verify the executable and adjacent
`std-store/sysroot.k2` by SHA-256 before invocation, then compare the full
store vintage. [The environment](../tests/environment.sh) selects local
dispatch for shell and Python, disables verdict caching and defaults to
offline resolution. Explicit fetch commands use separate package stores
keyed by the three reviewed locks. The executable [Git helper](../tests/git-transport.sh)
allows only HTTPS for package fetches or only file transport for a local
installation. Blood strips the ambient Git transport setting, so the helper
sets it immediately before calling Git. Offline lock replay disables Git.
Use a new private cache for a new run.

Exit the subshell to restore PATH and all prior settings. Keep the directory
if needed for offline checks. Discard only that run's private directory
afterward. No machine defaults or shared caches need changing. To roll back
a migration, restore its reviewed source, lock, control and guide changes
together from saved inputs after checking for intervening edits. Retain
unrelated work, recorded observations and databases.

## Verify offline

Prepare the locked renderer once with `sh tests/prepare.sh`. From the project root run

```sh
sh tests/verify.sh
```

The script checks the toolchain and manifest, runs `blood check` and
`blood lint`, then runs the named package test in debug and release
and the [example](../examples/basic.blood.example) in an independent
client. Expect individual summaries with `picked=1 executed=1 passed=1`.
The verifier also checks 20 Pulse tests in each mode, independent
seat, board and topic examples and compiler rejection controls.
Verdict caching is disabled so a repeat run must still execute the tests.
No dependency fetch, Git checkout, planning tools or network access
are needed once the toolchain and dependencies are prepared.

For a failed check, inspect the first diagnostic. A missing test, an
unexpected summary or a version mismatch fails verification. To isolate
the client, run `sh tests/consumer.sh`.

## Sanitizers and CI

Run the two native sanitizer checks independently from the project root.
Each command should execute the full test selection, including renderer tests.

```sh
export BLOOD_NO_VERDICT_CACHE=1
blood test --frozen --asan
blood test --frozen --ubsan
```

The [CI workflow](../.github/workflows/ci.yml) verifies the Blood archive
checksum before extracting the compiler and standard store on macOS 15
arm64 and checks both members before use. A single hosted checks job runs
the [event matrix](../tests/suites.json) with separate results for Chromium,
Firefox, the [HTTP fixture](http.md), storage and core. All four events run
the routine suites. Schedule and manual dispatch add both sanitizers and
measurements. The dispatcher runs both sanitizers even if one fails. Manual
dispatch adds distribution checks. Only main pushes and main dispatches in
the public repository run the two anonymous HTTPS installation probes.

Local `sh tests/install.sh` needs Git and a prepared core cache. The file
fixture and its locked replay run without external network access. The
[offline harness](qualification.md#prepare) also verifies external denial
and loopback access before running the browser suites.

## Board verification

The HTTP job also runs `sh tests/board.sh native`. After the same package
preparation and `sh tests/browser.sh fetch`, run `sh tests/board.sh test` for
the [board baseline](board.md), [editing races](editing.md) and separate
Archive build. The reconnect case waits through a real 30-second disconnect
grace interval. All clients run against disposable loopback listeners.

## Durable application checks

The storage, cluster and production jobs each use the separate
[storage lock](../tests/storage/package.lock) and prepared browser
inputs. The production job also prepares the HTTP transport tests.
Follow the [deployment verification sequence](deployment.md) to run
the same checks locally. A public runner validates positive observations
and exercises missing observations, privacy and timeout handling.
