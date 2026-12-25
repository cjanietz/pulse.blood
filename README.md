# pulse.blood

Pulse is a Blood library for server-driven web applications, currently in
development. Version `0.1.0` exposes one function, `pulse.version() -> str`.
It returns `"0.1.0"` without dependencies or host capability grants.

Typed actions, HTML rendering, HTTP delivery and live page updates are planned.

## Try the package locally

Use Blood 0.0.20 with its matching `std-store` beside the compiler,
Clang 16 or newer and POSIX sh. The reference environment is macOS on
Apple silicon. From the checkout root, run

```sh
sh tests/consumer.sh
```

The runner compiles the [version example](examples/basic.blood.example)
in a temporary client with `caps: []`. Look for
`picked=1 executed=1 passed=1`. The workspace is removed on exit.

[Development](docs/development.md) · [Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md) · [Changelog](CHANGELOG.md) · [MIT license](LICENSE)
