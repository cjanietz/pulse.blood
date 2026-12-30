# pulse.blood

[![BloodPkg](https://bloodpkg.org/badge/cjanietz/pulse.blood.svg)](https://bloodpkg.org/pkg/cjanietz/pulse.blood/)

Build server-driven pages in Blood with typed actions and checked HTML.
Pulse targets 1.0.0. See [release readiness](docs/readiness.md). The core needs no host grants.
It provides page state, typed transitions, named regions and native forms.
The optional HTTP adapter handles requests and delivers personalized HTML
over one event stream per page. The bundled script enhances ordinary forms.

## Try it locally

Use Blood 0.0.20 with its matching `std-store` beside the compiler,
Clang 16+, Git and POSIX sh. The reference host is macOS arm64.
From the checkout root, fetch the locked renderer and try the examples.

```sh
sh tests/prepare.sh
sh tests/consumer.sh
sh tests/lifecycle.sh
sh tests/render.sh
```

The [version client](examples/basic.blood.example) checks that
`pulse.version()` returns `"1.0.0"`. Each named example should report
`picked=1 executed=1 passed=1`. The clients run in disposable workspaces
without a listener. Only preparation needs network access.

For a retained client, follow [installation](docs/installation.md).
The [guide index](docs/README.md) includes the [tutorial](docs/tutorial.md),
[API reference](docs/reference/README.md) and [compatibility matrix](docs/compatibility.md).

## Start with a native page

Prepare the adapter and run the [reservation example](examples/live/app.blood.example).

```sh
sh tests/http.sh fetch
sh tests/http.sh serve
```

Open the printed URL with JavaScript disabled. Reserve a seat and follow
the 303 back to Release. At /tasks/1 an empty title returns a field error.
Stop with Ctrl-C to reset the demo. This guest server is for loopback use.

## Try a live reservation

Start the same server again with `sh tests/http.sh serve`. Enable scripting
and open the URL in separate profiles. Wait for Live, then reserve. Only
the owner sees Release. The other profile updates without a refresh.
See the [wire contract](docs/live.md) and [browser guide](docs/browser.md).
Stop with Ctrl-C to discard the in-memory state.

## Try the task board

After preparing the HTTP packages, run `sh tests/board.sh serve`.
The [board walkthrough](docs/board.md) covers native forms, live filters,
pagination and simultaneous viewers. Try [concurrent editing](docs/editing.md)
and the Blood-only Archive extension with the same browser runtime.

| Application | Transitions | Checked views |
|---|---|---|
| Seat reservation | [Owner and conflicting claims](examples/seat.blood.example) | [Personalized controls](examples/seat-view.blood.example) |
| Task board | [Create, rename, complete, reopen and delete](examples/tasks.blood.example) | [List, count and notice](examples/tasks-view.blood.example) |

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) ·
[Page lifecycle](docs/lifecycle.md) · [Rendering](docs/rendering.md) ·
[Topics](docs/topics.md) · [Forms](docs/forms.md) · [Optional HTTP](docs/http.md)

[Development](docs/development.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)

## Optional persistence

Use the [SQLite workspace and durable examples](docs/persistence.md) to
try guarded writes, operation receipts and restart recovery on one host.
The core and the original in-memory examples require no database.

For two processes on one host, see [reconciliation and failover](docs/reconciliation.md).

For the verified deployment boundary and operational checks, start with
[deployment](docs/deployment.md), [session lifecycle](docs/sessions.md),
[request security](docs/security.md), [limits](docs/limits.md) and
[observability](docs/observability.md).
