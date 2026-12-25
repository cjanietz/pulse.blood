# pulse.blood

Build server-driven pages in Blood with typed actions and checked HTML.
Pulse 0.1.0 is a development package. The core needs no host grants.
It provides page state, typed transitions, named regions and native forms.
The optional HTTP package currently converts completed HTML into responses.
Request handling, event streams and browser synchronization are planned.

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
`pulse.version()` returns `"0.1.0"`. Each named example should report
`picked=1 executed=1 passed=1`. The clients run in disposable workspaces
without a listener. Only preparation needs network access.

| Application | Transitions | Checked views |
|---|---|---|
| Seat reservation | [Owner and conflicting claims](examples/seat.blood.example) | [Personalized controls](examples/seat-view.blood.example) |
| Task board | [Create, rename, complete, reopen and delete](examples/tasks.blood.example) | [List, count and notice](examples/tasks-view.blood.example) |

[Installation](docs/installation.md) · [Architecture](docs/architecture.md) ·
[Page lifecycle](docs/lifecycle.md) · [Rendering](docs/rendering.md) ·
[Forms](docs/forms.md) · [Optional HTTP](docs/http.md)

[Development](docs/development.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
