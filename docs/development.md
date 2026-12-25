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

## Verify offline

Use Blood 0.0.20 with the matching standard store (vintage
`c0ae8ad1`), Clang 16 or newer and POSIX sh on macOS arm64. Keep
the distribution's `std-store` directory beside the compiler. The
toolchain check uses `realpath` to follow the Blood installer's symlink
and checks the SHA-256 of `std-store/sysroot.k2` against the pinned
macOS arm64 distribution.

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
blood test --asan
blood test --ubsan
```

The [CI workflow](../.github/workflows/ci.yml) verifies the Blood archive
checksum before extracting the compiler and standard store on macOS 15
arm64. Pull requests and pushes to main run the same verification script
as local development. The weekly schedule runs both sanitizer jobs.
Manual dispatch selects all eight jobs, including the independent [browser journeys](browser.md). Pull requests, pushes and manual dispatch also run the [HTTP fixture](http.md) independently and `sh tests/install.sh` in the verification job. The latter requires Git and network access to prepare the first disposable installation. The second runs offline. Each reports its own outcome
even if another fails. Local runs exercise the commands independently of
the hosted runner.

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
