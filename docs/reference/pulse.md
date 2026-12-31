# pulse API

No host grants. See [installation](../installation.md).

[Reference index](README.md)

## Pages

Check the scope before applying a transition. A page may be absent, expired or owned by another process.

[Guide](../lifecycle.md) · [Client](../../examples/seat.blood.example)

- `pulse.Connection` (struct) — `pub struct Connection`
- `pulse.Decision` (enum) — `pub enum Decision<M,T>`
- `pulse.Decision.variant.Commit` (variant) — `Commit { model: M, topics: Vec<T> }`
- `pulse.Decision.variant.Conflict` (variant) — `Conflict { draft: str }`
- `pulse.Decision.variant.Denied` (variant) — `Denied`
- `pulse.Decision.variant.Failure` (variant) — `Failure`
- `pulse.Decision.variant.Reconcile` (variant) — `Reconcile`
- `pulse.Decision.variant.Redirect` (variant) — `Redirect { destination: str }`
- `pulse.Decision.variant.Unchanged` (variant) — `Unchanged`
- `pulse.Decision.variant.Validation` (variant) — `Validation { draft: str, error: str }`
- `pulse.Editor` (struct) — `pub struct Editor`
- `pulse.Editor.field.form` (field) — `form: u64 = 0`
- `pulse.Editor.field.record` (field) — `record: u64 = 0`
- `pulse.Editor.field.root` (field) — `root: u64 = 0`
- `pulse.Eq_for_Connection` (impl) — `impl Eq for pulse.Connection`
- `pulse.Eq_for_Editor` (impl) — `impl Eq for pulse.Editor`
- `pulse.Eq_for_Mount` (impl) — `impl Eq for pulse.Mount`
- `pulse.Eq_for_Refusal` (impl) — `impl Eq for pulse.Refusal`
- `pulse.Eq_for_Scope` (impl) — `impl Eq for pulse.Scope`
- `pulse.Eq_for_Status` (impl) — `impl Eq for pulse.Status`
- `pulse.Feedback` (struct) — `pub struct Feedback`
- `pulse.Feedback.field.base` (field) — `base: Option<u64> = .None`
- `pulse.Feedback.field.draft` (field) — `draft: str = ""`
- `pulse.Feedback.field.editor` (field) — `editor: Editor`
- `pulse.Feedback.field.error` (field) — `error: str = ""`
- `pulse.Feedback.field.request` (field) — `request: str = ""`
- `pulse.Mount` (struct) — `pub struct Mount`
- `pulse.Mount.id` (fn) — `pub fn Mount.id(m: Mount) -> u64`
- `pulse.Mount.wire` (fn) — `pub fn Mount.wire(m: Mount) -> str`
- `pulse.Outcome` (struct) — `pub struct Outcome<T>`
- `pulse.Outcome.field.destination` (field) — `destination: str = ""`
- `pulse.Outcome.field.status` (field) — `status: Status`
- `pulse.Outcome.field.topics` (field) — `topics: Vec<T> = []`
- `pulse.Pages` (struct) — `pub struct Pages`
- `pulse.Pages.attach` (fn) — `pub fn Pages.attach(mut p: Pages, page: Mount, scope: Scope, now: u64) -> Option<Connection>`
- `pulse.Pages.detach` (fn) — `pub fn Pages.detach(mut p: Pages, token: Connection, now: u64) -> bool`
- `pulse.Pages.expire` (fn) — `pub fn Pages.expire(mut p: Pages, now: u64, cleanup: (Mount) -> ())`
- `pulse.Pages.feedback` (fn) — `pub fn Pages.feedback(p: Pages, page: Mount, scope: Scope, now: u64) -> Option<Vec<Feedback>>`
- `pulse.Pages.field.capacity` (field) — `capacity: u64`
- `pulse.Pages.field.grace` (field) — `grace: u64`
- `pulse.Pages.field.idle` (field) — `idle: u64`
- `pulse.Pages.len` (fn) — `pub fn Pages.len(p: Pages) -> u64`
- `pulse.Pages.live` (fn) — `pub fn Pages.live(p: Pages, page: Mount, scope: Scope, now: u64) -> bool`
- `pulse.Pages.mount` (fn) — `pub fn Pages.mount(mut p: Pages, id: u64, scope: Scope, allowed: bool, now: u64, cleanup: (Mount) -> ()) -> Result<Mount, Refusal>`
- `pulse.Pages.new` (fn) — `pub fn Pages.new(capacity: u64, idle: u64, grace: u64, owner: u64 = 0) -> Pages`
- `pulse.Pages.unmount` (fn) — `pub fn Pages.unmount(mut p: Pages, page: Mount) -> bool`
- `pulse.Pages.update` (fn) — `pub fn Pages.update<M,Msg,T: Copy + Eq>(mut p: Pages, page: Mount, scope: Scope, now: u64, mut model: M, msg: Msg, handler: (M, Msg, Scope) -> Decision<M,T>) -> Outcome<T>`
- `pulse.Pages.update_editor` (fn) — `pub fn Pages.update_editor<M,Msg,T: Copy + Eq>(mut p: Pages, page: Mount, scope: Scope, now: u64, editor: Editor, request: str, base: Option<u64>, mut model: M, msg: Msg, handler: (M, Msg, Scope) -> Decision<M,T>) -> Outcome<T>`
- `pulse.Pages.view` (fn) — `pub fn Pages.view<V>(p: Pages, page: Mount, scope: Scope, now: u64, body: (str, str) -> V) -> Option<V>`
- `pulse.Refusal` (enum) — `pub enum Refusal`
- `pulse.Refusal.variant.Capacity` (variant) — `Capacity`
- `pulse.Refusal.variant.Denied` (variant) — `Denied`
- `pulse.Refusal.variant.Duplicate` (variant) — `Duplicate`
- `pulse.Refusal.variant.Exhausted` (variant) — `Exhausted`
- `pulse.Refusal.variant.Invalid` (variant) — `Invalid`
- `pulse.Scope` (struct) — `pub struct Scope`
- `pulse.Scope.field.build` (field) — `build: u64`
- `pulse.Scope.field.principal` (field) — `principal: u64`
- `pulse.Scope.field.reader` (field) — `reader: bool = false`
- `pulse.Scope.field.route` (field) — `route: u64`
- `pulse.Scope.field.session` (field) — `session: u64`
- `pulse.Scope.field.tenant` (field) — `tenant: u64`
- `pulse.Status` (enum) — `pub enum Status`
- `pulse.Status.variant.Committed` (variant) — `Committed`
- `pulse.Status.variant.Conflict` (variant) — `Conflict`
- `pulse.Status.variant.Denied` (variant) — `Denied`
- `pulse.Status.variant.Failure` (variant) — `Failure`
- `pulse.Status.variant.Inactive` (variant) — `Inactive`
- `pulse.Status.variant.Reconcile` (variant) — `Reconcile`
- `pulse.Status.variant.Redirect` (variant) — `Redirect`
- `pulse.Status.variant.Unchanged` (variant) — `Unchanged`
- `pulse.Status.variant.Validation` (variant) — `Validation`
- `pulse.feedback` (fn) — `pub fn feedback(items: [Feedback], editor: Editor) -> Feedback`
- `pulse.version` (fn) — `pub fn version() -> str`

## Views

Borrow the builder only inside the callback. Consume a finished value once. Discard failed renders.

[Guide](../rendering.md) · [Client](../../examples/seat-view.blood.example)

- `pulse.Batch` (struct) — `pub struct Batch<T: Copy + Eq>`
- `pulse.Batch.executed` (fn) — `pub fn Batch.executed<T: Copy + Eq>(b: Batch<T>, key: u64) -> bool`
- `pulse.Batch.region` (fn) — `pub fn Batch.region<T: Copy + Eq>(mut b: Batch<T>, key: u64, limit: u64, body: (mut View<T>) -> ())`
- `pulse.Batch.render_region` (fn) — `pub fn Batch.render_region<T: Copy + Eq>(mut b: Batch<T>, key: u64, limit: u64, body: (mut View<T>) -> ()) -> bool`
- `pulse.Batch.select` (fn) — `pub fn Batch.select<T: Copy + Eq>(mut b: Batch<T>, keys: [u64])`
- `pulse.Eq_for_RenderFailure` (impl) — `impl Eq for pulse.RenderFailure`
- `pulse.Region` (struct) — `pub struct Region<T: Copy + Eq>`
- `pulse.Region.field.html` (field) — `html: html_dsl.Html`
- `pulse.Region.field.key` (field) — `key: u64`
- `pulse.Region.field.revision` (field) — `revision: u64`
- `pulse.Region.field.watches` (field) — `watches: Vec<T>`
- `pulse.RegionSize` (struct) — `pub struct RegionSize`
- `pulse.RegionSize.field.bytes` (field) — `bytes: u64`
- `pulse.RegionSize.field.revision` (field) — `revision: u64`
- `pulse.RenderFailure` (enum) — `pub enum RenderFailure`
- `pulse.RenderFailure.variant.Duplicate` (variant) — `Duplicate`
- `pulse.RenderFailure.variant.Html` (variant) — `Html(html_dsl.LimitedError)`
- `pulse.RenderFailure.variant.Invalid` (variant) — `Invalid`
- `pulse.RenderFailure.variant.Resync` (variant) — `Resync`
- `pulse.RenderFailure.variant.Stale` (variant) — `Stale`
- `pulse.RenderFailure.variant.WatchLimit` (variant) — `WatchLimit`
- `pulse.Screen` (struct) — `pub struct Screen<T: Copy + Eq>`
- `pulse.Screen.begin` (fn) — `pub fn Screen.begin<T: Copy + Eq>(s: Screen<T>, only: Option<u64> = .None) -> Batch<T>`
- `pulse.Screen.install` (fn) — `pub fn Screen.install<T: Copy + Eq>(mut s: Screen<T>, pages: Pages, scope: Scope, now: u64, move batch: Batch<T>, document: Option<u64> = .None, committed: bool = false, title: str = "Pulse") -> Result<html_dsl.Html, RenderFailure>`
- `pulse.Screen.installed_size` (fn) — `pub fn Screen.installed_size<T: Copy + Eq>(s: Screen<T>, pages: Pages, scope: Scope, now: u64, key: u64) -> Option<RegionSize>`
- `pulse.Screen.snapshot` (fn) — `pub fn Screen.snapshot<T: Copy + Eq>(s: Screen<T>, pages: Pages, scope: Scope, now: u64, key: u64) -> Option<Region<T>>`
- `pulse.View` (struct) — `pub struct View<T: Copy + Eq>`
- `pulse.View.claim` (fn) — `pub fn View.claim<T: Copy + Eq>(mut v: View<T>, id: str)`
- `pulse.View.render` (fn) — `pub fn View.render<T: Copy + Eq>(mut v: View<T>, body: (mut html_dsl.Builder) -> ())`
- `pulse.View.watch` (fn) — `pub fn View.watch<T: Copy + Eq>(mut v: View<T>, topic: T)`
- `pulse.fragment` (fn) — `pub fn fragment(limit: u64, body: (mut html_dsl.Builder) -> ()) -> Result<html_dsl.Html, html_dsl.LimitedError>`
- `pulse.screen` (fn) — `pub fn screen<T: Copy + Eq>(page: Mount) -> Screen<T>`

## Forms

Decode with the application's message type. Keep rejected drafts on their originating form.

[Guide](../forms.md) · [Client](../../examples/tasks-view.blood.example)

- `pulse.Actions` (struct) — `pub struct Actions<M: Copy>`
- `pulse.Actions.decode` (fn) — `pub fn Actions.decode<M: Copy>(a: Actions<M>, pairs: [Field]) -> Result<Input<M>, Invalid>`
- `pulse.Actions.find` (fn) — `pub fn Actions.find<M: Copy>(a: Actions<M>, name: str) -> Option<u64>`
- `pulse.Binding` (struct) — `pub struct Binding<M: Copy>`
- `pulse.Binding.field.fields` (field) — `fields: Vec<str> = []`
- `pulse.Binding.field.guarded` (field) — `guarded: bool = false`
- `pulse.Binding.field.message` (field) — `message: M`
- `pulse.Binding.field.name` (field) — `name: str`
- `pulse.Binding.field.record` (field) — `record: bool = false`
- `pulse.Choice` (struct) — `pub struct Choice`
- `pulse.Choice.field.event` (field) — `event: str`
- `pulse.Choice.field.label` (field) — `label: str`
- `pulse.Eq_for_Invalid` (impl) — `impl Eq for pulse.Invalid`
- `pulse.Field` (struct) — `pub struct Field`
- `pulse.Field.field.name` (field) — `name: str`
- `pulse.Field.field.value` (field) — `value: str`
- `pulse.Form` (struct) — `pub struct Form`
- `pulse.Form.field.action` (field) — `action: str`
- `pulse.Form.field.choices` (field) — `choices: Vec<Choice>`
- `pulse.Form.field.csrf` (field) — `csrf: str`
- `pulse.Form.field.current` (field) — `current: Option<u64> = .None`
- `pulse.Form.field.feedback_request` (field) — `feedback_request: str = ""`
- `pulse.Form.field.fields` (field) — `fields: Vec<TextField> = []`
- `pulse.Form.field.id` (field) — `id: Option<u64> = .None`
- `pulse.Form.field.key` (field) — `key: u64`
- `pulse.Form.field.latest` (field) — `latest: str = ""`
- `pulse.Form.field.operation` (field) — `operation: str = ""`
- `pulse.Form.field.protect` (field) — `protect: bool = false`
- `pulse.Form.field.version` (field) — `version: Option<u64> = .None`
- `pulse.Input` (struct) — `pub struct Input<M: Copy>`
- `pulse.Input.field.fields` (field) — `fields: Vec<Field> = []`
- `pulse.Input.field.id` (field) — `id: Option<u64> = .None`
- `pulse.Input.field.message` (field) — `message: M`
- `pulse.Input.field.version` (field) — `version: Option<u64> = .None`
- `pulse.Invalid` (enum) — `pub enum Invalid`
- `pulse.Invalid.variant.Binding` (variant) — `Binding`
- `pulse.Invalid.variant.Duplicate` (variant) — `Duplicate`
- `pulse.Invalid.variant.Event` (variant) — `Event`
- `pulse.Invalid.variant.Field` (variant) — `Field`
- `pulse.Invalid.variant.Number` (variant) — `Number`
- `pulse.TextField` (struct) — `pub struct TextField`
- `pulse.TextField.field.error` (field) — `error: str = ""`
- `pulse.TextField.field.label` (field) — `label: str`
- `pulse.TextField.field.name` (field) — `name: str`
- `pulse.TextField.field.value` (field) — `value: str = ""`
- `pulse.View.form` (fn) — `pub fn View.form<T: Copy + Eq,M: Copy>(mut v: View<T>, a: Actions<M>, f: Form)`
- `pulse.View.status` (fn) — `pub fn View.status<T: Copy + Eq>(mut v: View<T>, message: str)`
- `pulse.bindings` (fn) — `pub fn bindings<M: Copy>(move items: Vec<Binding<M>>) -> Result<Actions<M>, Invalid>`

## Watches

Publish typed interests after a change. Treat overflow as a reason to resynchronize.

[Guide](../topics.md) · [Client](../../examples/topics.blood.example)

- `pulse.Eq_for_Target` (impl) — `impl Eq for pulse.Target`
- `pulse.Interest` (struct) — `pub struct Interest<T: Copy + Eq>`
- `pulse.Interest.field.tenant` (field) — `tenant: u64`
- `pulse.Interest.field.topic` (field) — `topic: T`
- `pulse.Interest.matches` (fn) — `pub fn Interest.matches<T: Copy + Eq>(key: Interest<T>, scope: Scope, topic: T) -> bool`
- `pulse.Publication` (struct) — `pub struct Publication<T: Copy + Eq>`
- `pulse.Publication.field.tenant` (field) — `tenant: u64`
- `pulse.Publication.field.topic` (field) — `topic: T`
- `pulse.Publication.field.version` (field) — `version: u64`
- `pulse.Registry` (struct) — `pub struct Registry<T: Copy + Eq>`
- `pulse.Registry.advance` (fn) — `pub fn Registry.advance<T: Copy + Eq>(mut r: Registry<T>, budget: u64) -> u64`
- `pulse.Registry.begin` (fn) — `pub fn Registry.begin<T: Copy + Eq>(r: Registry<T>, sc: Screen<T>, only: Option<u64> = .None) -> Batch<T>`
- `pulse.Registry.busy` (fn) — `pub fn Registry.busy<T: Copy + Eq>(r: Registry<T>) -> bool`
- `pulse.Registry.committed` (fn) — `pub fn Registry.committed<T: Copy + Eq>(mut r: Registry<T>, scope: Scope, result: Outcome<T>)`
- `pulse.Registry.committed_by` (fn) — `pub fn Registry.committed_by<T: Copy + Eq>(mut r: Registry<T>, scope: Scope, result: Outcome<T>, action: u64, label: (T) -> u64)`
- `pulse.Registry.feed_entry` (fn) — `pub fn Registry.feed_entry<T: Copy + Eq>(mut r: Registry<T>, change: Publication<T>, label: u64)`
- `pulse.Registry.field.trace` (field) — `trace: Trace = .{}`
- `pulse.Registry.install` (fn) — `pub fn Registry.install<T: Copy + Eq>(mut r: Registry<T>, mut sc: Screen<T>, pages: Pages, scope: Scope, now: u64, move batch: Batch<T>, document: Option<u64> = .None) -> Result<html_dsl.Html, RenderFailure>`
- `pulse.Registry.install_labeled` (fn) — `pub fn Registry.install_labeled<T: Copy + Eq>(mut r: Registry<T>, mut sc: Screen<T>, pages: Pages, scope: Scope, now: u64, move batch: Batch<T>, document: Option<u64>, label: (T) -> u64) -> Result<html_dsl.Html, RenderFailure>`
- `pulse.Registry.len` (fn) — `pub fn Registry.len<T: Copy + Eq>(r: Registry<T>) -> u64`
- `pulse.Registry.next_overflow` (fn) — `pub fn Registry.next_overflow<T: Copy + Eq>(mut r: Registry<T>) -> Option<Mount>`
- `pulse.Registry.next_target` (fn) — `pub fn Registry.next_target<T: Copy + Eq>(mut r: Registry<T>) -> Option<Target>`
- `pulse.Registry.publish` (fn) — `pub fn Registry.publish<T: Copy + Eq>(mut r: Registry<T>, change: Publication<T>)`
- `pulse.Registry.retire` (fn) — `pub fn Registry.retire<T: Copy + Eq>(mut r: Registry<T>, page: Mount)`
- `pulse.Registry.sequence` (fn) — `pub fn Registry.sequence<T: Copy + Eq>(r: Registry<T>) -> u64`
- `pulse.Registry.targets` (fn) — `pub fn Registry.targets<T: Copy + Eq>(r: Registry<T>, scope: Scope, topic: T) -> Vec<Target>`
- `pulse.Registry.watches` (fn) — `pub fn Registry.watches<T: Copy + Eq>(r: Registry<T>, target: Target) -> Vec<T>`
- `pulse.Target` (struct) — `pub struct Target`
- `pulse.Target.field.key` (field) — `key: u64`
- `pulse.Target.field.mount` (field) — `mount: Mount`
- `pulse.WatchLimits` (struct) — `pub struct WatchLimits`
- `pulse.WatchLimits.field.history` (field) — `history: u64 = 256`
- `pulse.WatchLimits.field.pending` (field) — `pending: u64 = 512`
- `pulse.WatchLimits.field.per_mount` (field) — `per_mount: u64 = 128`
- `pulse.WatchLimits.field.per_region` (field) — `per_region: u64 = 32`
- `pulse.WatchLimits.field.total` (field) — `total: u64 = 8192`
- `pulse.interest` (fn) — `pub fn interest<T: Copy + Eq>(scope: Scope, topic: T) -> Interest<T>`
- `pulse.registry` (fn) — `pub fn registry<T: Copy + Eq>(limits: WatchLimits = .{}) -> Registry<T>`

## Services

Settle results against the current owner. Read from durable state after a feed gap.

[Guide](../reconciliation.md) · [Client](../../examples/service.blood.example)

- `pulse.Change` (struct) — `pub struct Change<T: Copy + Eq>`
- `pulse.Change.field.position` (field) — `position: u64`
- `pulse.Change.field.publication` (field) — `publication: Publication<T>`
- `pulse.Completion` (struct) — `pub struct Completion<T: Copy + Eq>`
- `pulse.Completion.field.duplicate` (field) — `duplicate: bool = false`
- `pulse.Completion.field.result` (field) — `result: Result<Receipt,StoreError>`
- `pulse.Completion.field.topics` (field) — `topics: Vec<T> = []`
- `pulse.Completion.outcome` (fn) — `pub fn Completion.outcome<T: Copy + Eq>(c: Completion<T>) -> Outcome<T>`
- `pulse.Eq_for_StoreError` (impl) — `impl Eq for pulse.StoreError`
- `pulse.Feed` (struct) — `pub struct Feed<T: Copy + Eq>`
- `pulse.Feed.field.changes` (field) — `changes: Vec<Change<T>> = []`
- `pulse.Feed.field.floor` (field) — `floor: u64`
- `pulse.Feed.field.high` (field) — `high: u64`
- `pulse.Operation` (struct) — `pub struct Operation<A>`
- `pulse.Operation.field.action` (field) — `action: A`
- `pulse.Operation.field.expected` (field) — `expected: Option<u64>`
- `pulse.Operation.field.record` (field) — `record: u64`
- `pulse.Operation.field.token` (field) — `token: str`
- `pulse.Pages.settle` (fn) — `pub fn Pages.settle<T: Copy + Eq>(mut p: Pages, page: Mount, scope: Scope, now: u64, editor: Editor, request: str, base: Option<u64>, draft: str, error: str, completion: Completion<T>) -> Outcome<T>`
- `pulse.Projection` (struct) — `pub struct Projection<M>`
- `pulse.Projection.field.model` (field) — `model: M`
- `pulse.Projection.field.version` (field) — `version: u64`
- `pulse.Reader` (struct) — `pub struct Reader`
- `pulse.Reader.covered` (fn) — `pub fn Reader.covered(mut r: Reader, now: u64, through: u64, high: u64)`
- `pulse.Reader.failed` (fn) — `pub fn Reader.failed(mut r: Reader, now: u64)`
- `pulse.Reader.field.batch` (field) — `batch: u64 = 64`
- `pulse.Reader.field.interval` (field) — `interval: u64 = 1000`
- `pulse.Reader.field.position` (field) — `position: u64 = 0`
- `pulse.Reader.hint` (fn) — `pub fn Reader.hint(mut r: Reader, high: u64)`
- `pulse.Reader.new` (fn) — `pub fn Reader.new(interval: u64 = 1000, batch: u64 = 64) -> Reader`
- `pulse.Reader.resync` (fn) — `pub fn Reader.resync<T: Copy + Eq>(r: Reader, feed: Feed<T>, known: (T) -> bool) -> bool`
- `pulse.Reader.valid` (fn) — `pub fn Reader.valid(r: Reader) -> bool`
- `pulse.Reader.wait_ms` (fn) — `pub fn Reader.wait_ms(r: Reader, now: u64) -> u64`
- `pulse.Receipt` (struct) — `pub struct Receipt`
- `pulse.Receipt.field.changed` (field) — `changed: bool`
- `pulse.Receipt.field.record` (field) — `record: u64`
- `pulse.Receipt.field.version` (field) — `version: u64`
- `pulse.StoreError` (enum) — `pub enum StoreError`
- `pulse.StoreError.variant.Busy` (variant) — `Busy`
- `pulse.StoreError.variant.Conflict` (variant) — `Conflict`
- `pulse.StoreError.variant.Denied` (variant) — `Denied`
- `pulse.StoreError.variant.Expired` (variant) — `Expired`
- `pulse.StoreError.variant.Failure` (variant) — `Failure`
- `pulse.StoreError.variant.Invalid` (variant) — `Invalid`
- `pulse.StoreError.variant.Uncertain` (variant) — `Uncertain`

## Observation and attribution

Opt in on a fresh registry. Use temporary references only and treat a gap as incomplete evidence.

[Guide](../inspector.md) · [Client](../../tests/inspect/membership.blood.example)

- `pulse.Checkpoint` (struct) — `pub struct Checkpoint`
- `pulse.Checkpoint.accept` (fn) — `pub fn Checkpoint.accept(mut c: Checkpoint, e: Observation) -> bool`
- `pulse.Checkpoint.begin` (fn) — `pub fn Checkpoint.begin(mut c: Checkpoint, header: Observation) -> bool`
- `pulse.Checkpoint.cut` (fn) — `pub fn Checkpoint.cut(mut c: Checkpoint, t: Trace, lost: u64 = 0)`
- `pulse.Checkpoint.header` (fn) — `pub fn Checkpoint.header(c: Checkpoint) -> Observation`
- `pulse.Checkpoint.new` (fn) — `pub fn Checkpoint.new() -> Checkpoint`
- `pulse.Checkpoint.row` (fn) — `pub fn Checkpoint.row(c: Checkpoint, i: u64) -> Option<Observation>`
- `pulse.Eq_for_Observation` (impl) — `impl Eq for pulse.Observation`
- `pulse.Eq_for_ObservationKind` (impl) — `impl Eq for pulse.ObservationKind`
- `pulse.Eq_for_References` (impl) — `impl Eq for pulse.References`
- `pulse.Eq_for_RefreshReason` (impl) — `impl Eq for pulse.RefreshReason`
- `pulse.Observation` (struct) — `pub struct Observation`
- `pulse.Observation.field.action` (field) — `action: u64 = 0`
- `pulse.Observation.field.code` (field) — `code: u64 = 0`
- `pulse.Observation.field.connection` (field) — `connection: u64 = 0`
- `pulse.Observation.field.detail` (field) — `detail: u64 = 0`
- `pulse.Observation.field.kind` (field) — `kind: ObservationKind`
- `pulse.Observation.field.limit` (field) — `limit: u64 = 0`
- `pulse.Observation.field.ns` (field) — `ns: u64 = 0`
- `pulse.Observation.field.page` (field) — `page: u64 = 0`
- `pulse.Observation.field.publication` (field) — `publication: u64 = 0`
- `pulse.Observation.field.refresh` (field) — `refresh: u64 = 0`
- `pulse.Observation.field.root` (field) — `root: u64 = 0`
- `pulse.Observation.field.run` (field) — `run: u64 = 0`
- `pulse.Observation.field.seq` (field) — `seq: u64 = 0`
- `pulse.Observation.field.topic` (field) — `topic: u64 = 0`
- `pulse.Observation.field.value` (field) — `value: u64 = 0`
- `pulse.ObservationKind` (enum) — `pub enum ObservationKind`
- `pulse.ObservationKind.variant.Ack` (variant) — `Ack`
- `pulse.ObservationKind.variant.Action` (variant) — `Action`
- `pulse.ObservationKind.variant.Attached` (variant) — `Attached`
- `pulse.ObservationKind.variant.Attempt` (variant) — `Attempt`
- `pulse.ObservationKind.variant.Batch` (variant) — `Batch`
- `pulse.ObservationKind.variant.Decision` (variant) — `Decision`
- `pulse.ObservationKind.variant.Detached` (variant) — `Detached`
- `pulse.ObservationKind.variant.Discarded` (variant) — `Discarded`
- `pulse.ObservationKind.variant.Encoded` (variant) — `Encoded`
- `pulse.ObservationKind.variant.Failed` (variant) — `Failed`
- `pulse.ObservationKind.variant.Feed` (variant) — `Feed`
- `pulse.ObservationKind.variant.Health` (variant) — `Health`
- `pulse.ObservationKind.variant.Installed` (variant) — `Installed`
- `pulse.ObservationKind.variant.Invalidated` (variant) — `Invalidated`
- `pulse.ObservationKind.variant.Loss` (variant) — `Loss`
- `pulse.ObservationKind.variant.Overflow` (variant) — `Overflow`
- `pulse.ObservationKind.variant.Page` (variant) — `Page`
- `pulse.ObservationKind.variant.Private` (variant) — `Private`
- `pulse.ObservationKind.variant.Publication` (variant) — `Publication`
- `pulse.ObservationKind.variant.Push` (variant) — `Push`
- `pulse.ObservationKind.variant.Queue` (variant) — `Queue`
- `pulse.ObservationKind.variant.Rendered` (variant) — `Rendered`
- `pulse.ObservationKind.variant.Response` (variant) — `Response`
- `pulse.ObservationKind.variant.Retired` (variant) — `Retired`
- `pulse.ObservationKind.variant.Selected` (variant) — `Selected`
- `pulse.ObservationKind.variant.Sync` (variant) — `Sync`
- `pulse.ObservationKind.variant.Unwatch` (variant) — `Unwatch`
- `pulse.ObservationKind.variant.Visit` (variant) — `Visit`
- `pulse.ObservationKind.variant.Watch` (variant) — `Watch`
- `pulse.References` (struct) — `pub struct References`
- `pulse.References.field.connection` (field) — `connection: u64 = 0`
- `pulse.References.field.label` (field) — `label: u64 = 0`
- `pulse.References.field.page` (field) — `page: u64 = 0`
- `pulse.References.field.root` (field) — `root: u64 = 0`
- `pulse.RefreshReason` (enum) — `pub enum RefreshReason`
- `pulse.RefreshReason.variant.Explicit` (variant) — `Explicit`
- `pulse.RefreshReason.variant.Initial` (variant) — `Initial`
- `pulse.RefreshReason.variant.Private` (variant) — `Private`
- `pulse.RefreshReason.variant.Recovery` (variant) — `Recovery`
- `pulse.RefreshReason.variant.Route` (variant) — `Route`
- `pulse.RefreshReason.variant.Synchronize` (variant) — `Synchronize`
- `pulse.Registry.connect_trace` (fn) — `pub fn Registry.connect_trace<T: Copy + Eq>(mut r: Registry<T>, page: Mount) -> References`
- `pulse.Registry.forget` (fn) — `pub fn Registry.forget<T: Copy + Eq>(mut r: Registry<T>, page: Mount)`
- `pulse.Registry.label_root` (fn) — `pub fn Registry.label_root<T: Copy + Eq>(mut r: Registry<T>, page: Mount, key: u64, label: u64)`
- `pulse.Registry.observe` (fn) — `pub fn Registry.observe<T: Copy + Eq>(mut r: Registry<T>, run: u64, limits: TraceLimits = .{}) -> bool`
- `pulse.Registry.reason` (fn) — `pub fn Registry.reason<T: Copy + Eq>(mut r: Registry<T>, page: Mount, key: Option<u64>, reason: RefreshReason, action: u64 = 0)`
- `pulse.Registry.references` (fn) — `pub fn Registry.references<T: Copy + Eq>(r: Registry<T>, page: Mount, key: Option<u64> = .None) -> References`
- `pulse.Registry.refresh_id` (fn) — `pub fn Registry.refresh_id<T: Copy + Eq>(r: Registry<T>, page: Mount, key: u64) -> u64`
- `pulse.Registry.select_refresh` (fn) — `pub fn Registry.select_refresh<T: Copy + Eq>(mut r: Registry<T>, page: Mount, key: u64)`
- `pulse.Registry.stop_observing` (fn) — `pub fn Registry.stop_observing<T: Copy + Eq>(mut r: Registry<T>)`
- `pulse.Registry.synchronized` (fn) — `pub fn Registry.synchronized<T: Copy + Eq>(mut r: Registry<T>, page: Mount)`
- `pulse.Registry.trace_close` (fn) — `pub fn Registry.trace_close<T: Copy + Eq>(mut r: Registry<T>, page: Mount, reason: u64)`
- `pulse.Registry.trace_join` (fn) — `pub fn Registry.trace_join<T: Copy + Eq>(mut r: Registry<T>, page: Mount)`
- `pulse.Registry.track` (fn) — `pub fn Registry.track<T: Copy + Eq>(mut r: Registry<T>, page: Mount, keys: [u64]) -> u64`
- `pulse.Trace` (struct) — `pub struct Trace`
- `pulse.Trace.active` (fn) — `pub fn Trace.active(t: Trace) -> bool`
- `pulse.Trace.allocate` (fn) — `pub fn Trace.allocate(mut t: Trace) -> u64`
- `pulse.Trace.begin_turn` (fn) — `pub fn Trace.begin_turn(mut t: Trace, ns: u64)`
- `pulse.Trace.contiguous` (fn) — `pub fn Trace.contiguous(t: Trace, run: u64, after: u64) -> bool`
- `pulse.Trace.event` (fn) — `pub fn Trace.event(t: Trace, seq: u64) -> Option<Observation>`
- `pulse.Trace.floor` (fn) — `pub fn Trace.floor(t: Trace) -> u64`
- `pulse.Trace.health` (fn) — `pub fn Trace.health(t: Trace) -> Observation`
- `pulse.Trace.heartbeat` (fn) — `pub fn Trace.heartbeat(mut t: Trace, h: Observation) -> bool`
- `pulse.Trace.identity` (fn) — `pub fn Trace.identity(t: Trace) -> u64`
- `pulse.Trace.lost` (fn) — `pub fn Trace.lost(mut t: Trace)`
- `pulse.Trace.omit` (fn) — `pub fn Trace.omit(mut t: Trace, count: u64)`
- `pulse.Trace.open` (fn) — `pub fn Trace.open(run: u64, limits: TraceLimits = .{}) -> Option<Trace>`
- `pulse.Trace.record` (fn) — `pub fn Trace.record(mut t: Trace, fact: Observation)`
- `pulse.Trace.replay` (fn) — `pub fn Trace.replay(mut t: Trace, e: Observation) -> bool`
- `pulse.Trace.reserved` (fn) — `pub fn Trace.reserved(t: Trace) -> u64`
- `pulse.Trace.restore` (fn) — `pub fn Trace.restore(mut t: Trace, mut c: Checkpoint, end: Observation) -> bool`
- `pulse.Trace.state` (fn) — `pub fn Trace.state(t: Trace, i: u64) -> Option<Observation>`
- `pulse.Trace.timestamp` (fn) — `pub fn Trace.timestamp(mut t: Trace, ns: u64)`
- `pulse.TraceLimits` (struct) — `pub struct TraceLimits`
- `pulse.TraceLimits.field.bytes` (field) — `bytes: u64 = 4194304`
- `pulse.TraceLimits.field.causes` (field) — `causes: u64 = 8`
- `pulse.TraceLimits.field.history` (field) — `history: u64 = 4096`
- `pulse.TraceLimits.field.live` (field) — `live: u64 = 4096`
- `pulse.TraceLimits.field.per_turn` (field) — `per_turn: u64 = 4096`
