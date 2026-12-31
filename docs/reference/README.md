# Public API reference

The [core](pulse.md) and [HTTP adapter](pulse_http.md) entries include
the 1.0.0 baseline and additive inspection APIs. Each signature preserves generic bounds, defaults,
ownership, declared effects and failures. Read `mut` as exclusive access,
`move` as transfer, and handle each Result or Option before using its
payload. A field or variant key includes its declaring type. A method
uses the receiver name. The JSON files beside these pages use the same
keys with family, kind and signature in order.

| Family | Verification and failure case |
|---|---|
| [Pages](pulse.md#pages) | [Typed actions](../../tests/lifecycle.sh) reject another message type |
| [Views](pulse.md#views) | [Fragment controls](../../tests/pages.sh) reject reuse after move |
| [Forms](pulse.md#forms) | [Native board](../../tests/http/board.py) rejects stale guards |
| [Watches](pulse.md#watches) | [Topics](../../tests/lifecycle.sh) reject foreign interests |
| [Services](pulse.md#services) | [Settlement](../../examples/service.blood.example) checks failed outcomes |
| [Observation and attribution](pulse.md#observation-and-attribution) | [Capture](../../tests/inspect/checkpoint.blood.example) checks interrupted snapshots |
| [HTTP](pulse_http.md#http) | [Request boundary](../../tests/http/response.blood.example) checks invalid input |
| [Streams](pulse_http.md#streams) | [Transport](../../tests/http/pressure.sh) exercises overflow |
| [Operations](pulse_http.md#operations) | [Policy](../../tests/storage/policy.blood.example) checks admission refusal |
| [HTTP observations](pulse_http.md#http-observations) | [Delivery](../../tests/inspect/delivery.blood.example) distinguishes withheld output from successful transport |

Blood's map can include local helpers with a public visibility label. We
require an explicit public signature or a derived implementation on an
exported type. Private fields and helpers are inaccessible to clients.
Application types, probes and the optional SQLite example have separate
lifecycles and are outside these two package inventories.

After preparation, run `sh tests/reference.sh check core` for the core alone
or `sh tests/reference.sh check` for both. The full command needs the HTTP
cache and builds a temporary workspace. To review an intentional change,
run `sh tests/reference.sh write`, inspect the Markdown and JSON diffs,
then rerun check and the linked clients. Check mode never updates snapshots.
