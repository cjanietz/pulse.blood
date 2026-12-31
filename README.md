# ![Pulse — Build live pages in Blood.](brand/media/pulse-banner.svg)

**Pulse** is a [Blood](https://github.com/anomalyco/blood) library for live,
server-rendered pages. You write typed actions and checked HTML views.
Your model stays on the server.

When you reserve the last seat, your page gets a **Release seat** button.
Everyone else sees “Someone else has the seat.” The server renders both
views from the same reservation.

Ordinary HTML forms work with JavaScript disabled. For live updates, the
[HTTP adapter](docs/http.md) sends each page a single stream of server-sent
events. The [bundled script](docs/browser.md) replaces the affected regions
in place. Both modes use the same forms, handlers and views.

[Quickstart](#quickstart) · [Installation](#installation) · [Your first region](#your-first-region) · [Examples](#examples) · [API reference](docs/reference/README.md)

## Quickstart

Run the [reservation example](examples/live/app.blood.example) from this checkout
on **macOS arm64** with Clang 16+, Python 3.11, Git and a POSIX shell.
The demo runs in memory and listens only on loopback. First, prepare
[Blood 0.0.25](docs/development.md#select-blood-0025) in a fresh shell.

<details>
<summary>Set up Blood 0.0.25 and its standard store for this shell</summary>

From the checkout root, start a fresh shell with `sh` and run these commands.
They verify the download and keep the compiler and caches outside the checkout.
If you already ran this setup, keep using that shell.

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
set +e
```

Look for `blood 0.0.25 (store vintage #e480e909)` and one passing test.
The last line keeps this shell open when you stop the demo with Ctrl-C.
Exit the shell when you finish to restore your previous toolchain.

</details>

In the prepared shell, fetch the locked HTTP dependencies once and start the server.

```sh
sh tests/http.sh fetch
sh tests/http.sh serve
```

1. Open the printed `/seats/7` URL in two browser profiles so each has its own session.
2. Wait for **Live** in both windows. Choose **Reserve seat** in one. Both pages update without a reload.
3. Choose **Release seat**. Both viewers can reserve again.

Try the same page with JavaScript disabled. A successful form submission
redirects back to the page with HTTP 303. Refresh the other window to see the change.
Stop the server with Ctrl-C to discard the demo state.

## Installation

The `pulse` core needs **no host capabilities**. Run `sh tests/prepare.sh` from
the checkout root in the prepared shell to fetch the locked HTML renderer.
The core and HTTP adapter have separate dependency caches.

1. Copy the root `*.blood` files, including [the manifest](package.blood), into a `pulse/` directory beside your application.
2. Add both members to `workspace.blood`. For an app named `client`, use `Workspace { members: ["pulse", "client"] }`.
3. Add `Dep { name: "pulse", caps: [] }` to the dependencies in `client/package.blood`.

If you use the HTML builder directly, copy the exact `html_dsl` dependency from
the same manifest. Run `blood pkg lock` and keep the workspace lock.

<details>
<summary>Try a standalone client with the reservation test</summary>

After preparation, run this from the checkout root. It creates a separate
workspace and prints its path so you can keep experimenting.

```sh
(
    set -eu
    demo=$(mktemp -d)
    mkdir "$demo/pulse" "$demo/client"
    cp ./*.blood "$demo/pulse/"
    cp package.lock "$demo/"
    cp examples/seat.blood.example "$demo/client/seat_tests.blood"
    cd "$demo"
    echo 'Workspace { members: ["pulse", "client"] }' >workspace.blood
    echo 'Package { name: "client", deps: [Dep { name: "pulse", caps: [] }] }' >client/package.blood
    blood pkg lock --offline
    blood test --frozen --exact -k 'client.seat lifecycle'
    pwd
)
```

Expect one passing test. The [client](examples/seat.blood.example) checks that
the second reservation conflicts and only the owner can release the seat.

</details>

The [installation guide](docs/installation.md) covers a pinned client and
the optional [`pulse_http` adapter](docs/installation.md#use-http-from-the-same-revision).

This checkout pairs Pulse 1.0.0 with Blood 0.0.25 and `html_dsl` 2.0.0.
The published `v1.0.0` tag predates those pins. See [release readiness](docs/readiness.md)
before choosing a revision.

## Your first region

A **region** is a part of a page that Pulse can replace independently.
In the [task board view](examples/tasks-view.blood.example), the count watches
the board. The status message has its own region.

```blood
    batch.region(20, 500) { v =>
        v.watch(.Board { id: route })
        let n = board.rows.len()
        v.render { h => h.p("${n} tasks") }
    }
    batch.region(30, 500) { v => v.status("Ready") }
```

`20` is the region's stable key and `500` is its HTML byte limit.
When an action publishes the matching board [topic](docs/topics.md),
Pulse can render a fresh count for each authorized viewer. The status
message stays in place. The example also tests the reverse by changing
the status to “Saved” and checking that the list keeps its original revision.

Run the core examples from the checkout root in the same prepared shell.
They use temporary workspaces and need no running server.

```sh
sh tests/prepare.sh
sh tests/consumer.sh
sh tests/lifecycle.sh
sh tests/render.sh
```

Only the first command needs network access. The [version client](examples/basic.blood.example)
checks that `pulse.version()` returns `"1.0.0"`.
Look for `picked=1 executed=1 passed=1` for each example, including
`client.seat lifecycle` and `client.tasks markup`.

## Examples

| Try this | What to look for |
| --- | --- |
| [Reserve the last seat](examples/seat.blood.example) | A second claim at the same version conflicts. Only the owner gets the [release form](examples/seat-view.blood.example). |
| [Edit a title](docs/browser.md#run-the-two-pages) | Open `/tasks/1` in two tabs. Submit an empty title in one. Only that tab shows the error. |
| [Run the task board](docs/board.md) | After the HTTP fetch, run `sh tests/board.sh serve`. Filter in one window and rename a task in another. |
| [Inspect a refresh](docs/inspector.md) | Run `sh tools/inspect.sh memory` and use the separate address and one-time code to trace a change. Inspection is off by default. |
| [Persist the board](docs/persistence.md) | Recover committed tasks after a restart with the optional single-host SQLite adapter. |

The [tutorial](docs/tutorial.md) walks through the examples from a checked HTML
fragment to a second process. To start from an existing application, follow
[migrating native forms](docs/migration.md).

## Development

Run `sh tests/verify.sh` after core preparation. See the [development guide](docs/development.md)
for the browser and storage suites. Before deploying, review the
[compatibility matrix](docs/compatibility.md) and [deployment guide](docs/deployment.md).

[All guides](docs/README.md) · [Architecture](docs/architecture.md) · [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [Brand assets](brand/README.md)

[MIT License](LICENSE) © 2026 Christopher Janietz
