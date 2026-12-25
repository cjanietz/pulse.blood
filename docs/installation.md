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
