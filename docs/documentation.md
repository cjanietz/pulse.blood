# Check the guides

After [preparation](qualification.md#prepare), run `sh tests/docs.sh`.
Use `sh tests/docs.sh check` for the fast offline content and API check.
The full runner also executes the fixed client, browser, migration and
storage checkpoints. It never interprets Markdown as a shell program.

The [lesson manifest](../tools/lessons.json) maps stable IDs to starting
files, fixed command IDs, required observations and cleanup. The runner's
[command catalog](../tests/qualification/runner.py) defines exact arguments,
deadlines, engine selection and output checks. A block key is its source
path and ordinal. Shell blocks are reviewed by digest. Preparation,
interactive servers, Git administration and deployment instructions use
their named controlled equivalents or are explicitly operator-only.
Blood excerpts must match their clients. Archive edits apply literally.
Review every block before changing its entry. Never accept a generated
manifest as proof of execution.

Run `sh tests/docs.sh online` separately to check external links. Only the
proposed repository and its release listing can wait for M16, owned by
the release maintainer. An unrelated broken link always fails. Offline
checks verify local destinations, fragments, asset identities, support
evidence and the complete generated reference. See [reference maintenance](reference/README.md).
