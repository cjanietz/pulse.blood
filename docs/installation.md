# Install Pulse locally

From the checkout, run `sh tests/prepare.sh` with Git and network access.
This fetches the locked html_dsl 1.0.0 dependency and checks the version client.
Then run `sh tests/consumer.sh` offline to repeat the zero-grant check.
Expect one executed version test per run. Use `sh tests/pages.sh` to try
the checked HTML consumer. None of these commands need the HTTP cache.

For a separate application, copy root Blood files into a pulse workspace
member, add your client member and declare Pulse with empty grants as in
[the workspace runner](../tests/core.sh). When using the builder directly,
repeat the exact html_dsl dependency from [the manifest](../package.blood)
in the client. Keep one renderer revision. Run `blood pkg lock` and retain
the resulting workspace lock. A public Pulse remote is not required.

If preparation is missing, repeat the fetch. On lock drift inspect the
manifest and lock against the reviewed revision before fetching again.
Verification never regenerates the source lock to hide a mismatch.

## Keep a pinned client

Use Blood 0.0.20, store vintage c0ae8ad1, Clang 16+, Git and POSIX sh on
macOS arm64. Run `sh tests/toolchain.sh` to verify the compiler and store
digest. Start at the root of a clean Git checkout containing the desired
commit. Keep the checkout available as the client's file origin. Use an
empty destination outside it. Run the following in a subshell if you want
to keep your current directory.

```sh
source_dir=$(pwd -P)
revision=$(git rev-parse --verify HEAD)
mkdir ../pulse-client
cd ../pulse-client
printf '%s\n' 'Package { name: "client" }' >package.blood
blood pkg add "file://$source_dir" --name=pulse --rev="$revision"
blood pkg add https://github.com/cjanietz/html.blood.git --name=html_dsl --rev=7c51a9fedac03a65240345adcac53cbd93f94d59
blood pkg lock
cp "$source_dir/examples/basic.blood.example" basic_tests.blood
cp "$source_dir/examples/fragment.blood.example" fragment_tests.blood
blood pkg lock --offline
sh "$source_dir/tests/run-one.sh" "client.pulse consumer version"
sh "$source_dir/tests/run-one.sh" "client.shared builder"
```

Expect one executed and passing test per selection. Keep the manifest
and lock. Check the full Pulse hash and a single html_dsl entry with the
revision above. Both dependencies need empty grants. The fragment must
contain `<p>A &amp; B</p>`. In a source archive, use `sh tests/install.sh`
instead. It creates a private Git origin, repeats the client offline,
compares both locks, tests recovery and removes its workspaces. If the
check fails, restore the reviewed manifest and lock together, fetch with
`blood pkg fetch`, then repeat the offline check and compare the lock again.

## Use HTTP from the same revision

Return to the source root. The nested Git selection probe in the installer
can report “only direct root dependencies”. Use a workspace for the adapter.
See the exact [client manifest](../tests/http/package.blood.example),
[workspace](../tests/http/workspace.blood.example) and [lock](../tests/http/package.lock).
The [runner](../tests/http.sh) copies root sources to pulse, http sources
to pulse_http and the live example into client, dropping `.example`.
It places pulse.js and pulse.css beside the server. Keep all copies from
the same revision. The core and renderer have no grants. Give both http
and pulse_http Clock, Fs, Net, Process, Random and Scheduler. Grant Clock
via http → schedule, Fs via http → tls and Fs plus Net via http → tls.io.
A missing Clock grant must name the affected edge.

At the root, run `sh tests/http.sh fetch` once. `sh tests/http.sh native`
checks validation and the one-winner race. Run `sh tests/http.sh serve`
and follow the [browser walkthrough](browser.md#run-the-two-pages).
The script works by absolute path from another directory. Ctrl-C closes
the listener and removes the workspace. Review [compatibility](compatibility.md)
before deploying. Public remote installs and other toolchains remain unverified.

## Install the published version

After publication copy the full revision from the
[1.0.0 release](https://github.com/cjanietz/pulse.blood/releases/tag/v1.0.0)
into the shell variable `revision`. In an empty client with the manifest
shown above, run
`blood pkg add https://github.com/cjanietz/pulse.blood.git --name=pulse --rev="$revision"`
and `blood pkg lock`. Commit the lock. Add the matching renderer as above
only when using it directly. The [repository](https://github.com/cjanietz/pulse.blood)
provides the optional adapter and examples at the same revision.

## Verify a revision

In a clean full clone, set `revision` to the reviewed SHA. Prepare the
renderer with `sh tests/prepare.sh`. Run `sh tests/install.sh candidate "$revision"`
to check the local Git commit. After publication repeat with `sha` and
`main` in place of `candidate`. Only use main while it names the same
commit. Each invocation checks a Pulse-only client and an explicit builder
client in independent temporary directories, then repeats offline against
the corresponding prepared lock. Never update a lock to silence drift.

After [full preparation](qualification.md#prepare) use
`sh tests/export_check.sh` to check a detached source archive, including
the guided board extension and durable recovery.
