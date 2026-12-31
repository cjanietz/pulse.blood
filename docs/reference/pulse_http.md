# pulse_http API

Grant Clock, Fs, Net, Process, Random and Scheduler on both HTTP edges. See [installation](../installation.md).

[Reference index](README.md)

## HTTP

Authenticate before mounting. Validate origin and media type before decoding form input.

[Guide](../http.md) · [Client](../../examples/live/server.blood.example)

- `pulse_http.Endpoint` (enum) — `pub enum Endpoint`
- `pulse_http.Endpoint.variant.Action` (variant) — `Action`
- `pulse_http.Endpoint.variant.Asset` (variant) — `Asset`
- `pulse_http.Endpoint.variant.Events` (variant) — `Events`
- `pulse_http.Endpoint.variant.Page` (variant) — `Page`
- `pulse_http.Endpoint.variant.Status` (variant) — `Status`
- `pulse_http.Hub.document` (fn) — `pub fn Hub.document<T: Copy + Eq>(h: Hub<T>, i: u64, now: u64, title: str, continuity: str = "") -> Option<html_dsl.Html>`
- `pulse_http.Policy` (struct) — `pub struct Policy`
- `pulse_http.Policy.cookie` (fn) — `pub fn Policy.cookie(p: Policy, value: str) -> Option<str>`
- `pulse_http.Policy.field.guest` (field) — `guest: bool = false`
- `pulse_http.Policy.field.origin` (field) — `origin: str`
- `pulse_http.Policy.field.production` (field) — `production: bool = true`
- `pulse_http.Policy.permits` (fn) — `pub fn Policy.permits(p: Policy, origin: str, token: str, key: [u8], who: pulse.Scope) -> bool`
- `pulse_http.Policy.valid` (fn) — `pub fn Policy.valid(p: Policy) -> bool`
- `pulse_http.Route` (struct) — `pub struct Route`
- `pulse_http.Route.field.asset` (field) — `asset: bool = false`
- `pulse_http.Route.field.name` (field) — `name: str`
- `pulse_http.Route.field.prefix` (field) — `prefix: str`
- `pulse_http.Submission` (struct) — `pub struct Submission`
- `pulse_http.Submission.field.csrf` (field) — `csrf: str = ""`
- `pulse_http.Submission.field.fields` (field) — `fields: Vec<pulse.Field> = []`
- `pulse_http.Submission.field.mount` (field) — `mount: str = ""`
- `pulse_http.Target` (struct) — `pub struct Target`
- `pulse_http.Target.field.endpoint` (field) — `endpoint: Endpoint`
- `pulse_http.Target.field.name` (field) — `name: str`
- `pulse_http.Target.field.page` (field) — `page: u64`
- `pulse_http.Target.field.resource` (field) — `resource: u64`
- `pulse_http.csrf` (fn) — `pub fn csrf(key: [u8], who: pulse.Scope) -> str`
- `pulse_http.failure` (fn) — `pub fn failure() -> http.Response`
- `pulse_http.fresh` (fn) — `pub fn fresh(path: str) -> http.Response`
- `pulse_http.header` (fn) — `pub fn header(rx: [u8], head: http.RequestHead, name: str) -> Option<str>`
- `pulse_http.location` (fn) — `pub fn location(routes: [Route], destination: str) -> bool`
- `pulse_http.private_stream` (fn) — `pub fn private_stream(mut tx: std.bytes.Bytes,date: [u8])`
- `pulse_http.protect` (fn) — `pub fn protect(move reply: http.Response) -> http.Response`
- `pulse_http.resolve` (fn) — `pub fn resolve(routes: [Route], path: str, query: str) -> Result<Target,u16>`
- `pulse_http.response` (fn) — `pub fn response(status: u16, move page: html_dsl.Html) -> http.Response`
- `pulse_http.routes_valid` (fn) — `pub fn routes_valid(routes: [Route]) -> bool`
- `pulse_http.submission` (fn) — `pub fn submission(media: str, body: str) -> Result<Submission,u16>`
- `pulse_http.version` (fn) — `pub fn version() -> str`

## Streams

Fence each attachment. Replace only complete roots and remount on incompatible builds.

[Guide](../live.md) · [Client](../../examples/board/server.blood.example)

- `pulse_http.Attachment` (struct) — `pub struct Attachment`
- `pulse_http.Attachment.field.controls` (field) — `controls: Vec<Event> = []`
- `pulse_http.Attachment.field.cursor` (field) — `cursor: u64 = 0`
- `pulse_http.Attachment.field.dirty` (field) — `dirty: bool = true`
- `pulse_http.Attachment.field.overflow` (field) — `overflow: bool = false`
- `pulse_http.Attachment.field.ready` (field) — `ready: bool = false`
- `pulse_http.Attachment.field.selected` (field) — `selected: Vec<u64> = []`
- `pulse_http.Attachment.field.socket` (field) — `socket: http.ConnId`
- `pulse_http.Attachment.field.token` (field) — `token: pulse.Connection`
- `pulse_http.Command` (struct) — `pub struct Command`
- `pulse_http.Command.field.fields` (field) — `fields: Vec<pulse.Field>`
- `pulse_http.Command.field.index` (field) — `index: u64`
- `pulse_http.Context` (struct) — `pub struct Context`
- `pulse_http.Context.field.csrf` (field) — `csrf: str`
- `pulse_http.Context.field.draft` (field) — `draft: str`
- `pulse_http.Context.field.error` (field) — `error: str`
- `pulse_http.Context.field.errors` (field) — `errors: Vec<pulse.Feedback> = []`
- `pulse_http.Context.field.mount` (field) — `mount: str = ""`
- `pulse_http.Context.field.path` (field) — `path: str`
- `pulse_http.Context.field.query` (field) — `query: str = ""`
- `pulse_http.Context.field.scope` (field) — `scope: pulse.Scope`
- `pulse_http.Event` (struct) — `pub struct Event`
- `pulse_http.Event.field.data` (field) — `data: str`
- `pulse_http.Event.field.kind` (field) — `kind: str`
- `pulse_http.Frame` (struct) — `pub struct Frame`
- `pulse_http.Frame.encode` (fn) — `pub fn Frame.encode(f: Frame, kind: str, limit: u64 = 49152) -> Option<Event>`
- `pulse_http.Frame.field.attachment` (field) — `attachment: str = ""`
- `pulse_http.Frame.field.build` (field) — `build: str`
- `pulse_http.Frame.field.destination` (field) — `destination: str = ""`
- `pulse_http.Frame.field.html` (field) — `html: str = ""`
- `pulse_http.Frame.field.mode` (field) — `mode: str = ""`
- `pulse_http.Frame.field.mount` (field) — `mount: str`
- `pulse_http.Frame.field.outcome` (field) — `outcome: str = ""`
- `pulse_http.Frame.field.protocol` (field) — `protocol: str = "1"`
- `pulse_http.Frame.field.regions` (field) — `regions: Vec<str> = []`
- `pulse_http.Frame.field.request` (field) — `request: str = ""`
- `pulse_http.Frame.field.revision` (field) — `revision: str = ""`
- `pulse_http.Frame.field.target` (field) — `target: str = ""`
- `pulse_http.Frame.valid` (fn) — `pub fn Frame.valid(f: Frame, kind: str) -> bool`
- `pulse_http.Hub` (struct) — `pub struct Hub<T: Copy + Eq>`
- `pulse_http.Hub.closed` (fn) — `pub fn Hub.closed<T: Copy + Eq>(mut h: Hub<T>, id: http.ConnId, now: u64)`
- `pulse_http.Hub.closed_with` (fn) — `pub fn Hub.closed_with<T: Copy + Eq>(mut h: Hub<T>, id: http.ConnId, now: u64, reason: http.StreamCloseReason)`
- `pulse_http.Hub.command` (fn) — `pub fn Hub.command<T: Copy + Eq>(h: Hub<T>, policy: Policy, key: [u8], who: pulse.Scope, now: u64, req: http.WireRequest, rx: [u8]) -> Result<Command,u16>`
- `pulse_http.Hub.complete` (fn) — `pub fn Hub.complete<T: Copy + Eq>(mut h: Hub<T>, i: u64, result: pulse.Outcome<T>, request: str, dest: str, routes: [Route], feedback: Option<u64> = .None) -> Option<http.Response>`
- `pulse_http.Hub.complete_labeled` (fn) — `pub fn Hub.complete_labeled<T: Copy + Eq>(mut h: Hub<T>, i: u64, result: pulse.Outcome<T>, request: str, dest: str, routes: [Route], feedback: Option<u64>, label: (T) -> u64) -> Option<http.Response>`
- `pulse_http.Hub.delivery` (fn) — `pub fn Hub.delivery<T: Copy + Eq>(mut h: Hub<T>, i: u64, now: u64, allowed: (pulse.Scope) -> bool, version: (pulse.Scope) -> u64, view: (mut pulse.Batch<T>, move Context) -> ()) -> Option<Vec<Event>>`
- `pulse_http.Hub.discard` (fn) — `pub fn Hub.discard<T: Copy + Eq>(mut h: Hub<T>, i: u64)`
- `pulse_http.Hub.dispatch` (fn) — `pub fn Hub.dispatch<T: Copy + Eq>(mut h: Hub<T>, budget: u64) -> u64`
- `pulse_http.Hub.draw` (fn) — `pub fn Hub.draw<T: Copy + Eq>(mut h: Hub<T>, i: u64, now: u64, view: (mut pulse.Batch<T>, move Context) -> (), only: Option<u64> = .None) -> Option<html_dsl.Html>`
- `pulse_http.Hub.expire` (fn) — `pub fn Hub.expire<T: Copy + Eq>(mut h: Hub<T>, now: u64)`
- `pulse_http.Hub.field.index` (field) — `index: pulse.Registry<T>`
- `pulse_http.Hub.field.max_streams` (field) — `max_streams: u64 = 64`
- `pulse_http.Hub.field.pages` (field) — `pages: pulse.Pages`
- `pulse_http.Hub.field.slots` (field) — `slots: Vec<Page<T>> = []`
- `pulse_http.Hub.flush` (fn) — `pub fn Hub.flush<T: Copy + Eq>(mut h: Hub<T>, mut reactor: http.Reactor, transport: http.SocketTransport, now: u64, allowed: (pulse.Scope) -> bool, version: (pulse.Scope) -> u64, view: (mut pulse.Batch<T>, move Context) -> ()) needs { std.sys.Net, std.sys.Poll }`
- `pulse_http.Hub.flush_measured` (fn) — `pub fn Hub.flush_measured<T: Copy + Eq>(mut h: Hub<T>, mut reactor: http.Reactor, transport: http.SocketTransport, now: u64, allowed: (pulse.Scope) -> bool, version: (pulse.Scope) -> u64, label: (T) -> u64, clock: () -> Option<u64>, view: (mut pulse.Batch<T>, move Context) -> RenderTimes) needs { std.sys.Net, std.sys.Poll }`
- `pulse_http.Hub.frames` (fn) — `pub fn Hub.frames<T: Copy + Eq>(mut h: Hub<T>, i: u64, now: u64, allowed: (pulse.Scope) -> bool, version: (pulse.Scope) -> u64, view: (mut pulse.Batch<T>, move Context) -> ()) -> Option<Vec<Event>>`
- `pulse_http.Hub.invalidate` (fn) — `pub fn Hub.invalidate<T: Copy + Eq>(mut h: Hub<T>, who: pulse.Scope)`
- `pulse_http.Hub.join` (fn) — `pub fn Hub.join<T: Copy + Eq>(mut h: Hub<T>, i: u64, id: http.ConnId, now: u64) -> bool`
- `pulse_http.Hub.lookup` (fn) — `pub fn Hub.lookup<T: Copy + Eq>(h: Hub<T>, wire: str, who: pulse.Scope, now: u64) -> Result<u64,u16>`
- `pulse_http.Hub.measured_frames` (fn) — `pub fn Hub.measured_frames<T: Copy + Eq>(mut h: Hub<T>, i: u64, now: u64, allowed: (pulse.Scope) -> bool, version: (pulse.Scope) -> u64, label: (T) -> u64, view: (mut pulse.Batch<T>, move Context) -> RenderTimes) -> Option<Vec<Event>>`
- `pulse_http.Hub.new` (fn) — `pub fn Hub.new(pages: pulse.Pages) -> Hub<u64>`
- `pulse_http.Hub.open` (fn) — `pub fn Hub.open<T: Copy + Eq>(mut h: Hub<T>, who: pulse.Scope, now: u64, path: str, token: str, keys: Vec<u64>, query: str = "") -> Option<u64>`
- `pulse_http.Hub.outcome` (fn) — `pub fn Hub.outcome<T: Copy + Eq>(mut h: Hub<T>, i: u64, status: pulse.Status, request: str, dest: str, routes: [Route], feedback: Option<u64> = .None) -> Option<http.Response>`
- `pulse_http.Hub.position` (fn) — `pub fn Hub.position<T: Copy + Eq>(h: Hub<T>, mount: pulse.Mount) -> Option<u64>`
- `pulse_http.Hub.private_refresh` (fn) — `pub fn Hub.private_refresh<T: Copy + Eq>(mut h: Hub<T>, i: u64, key: u64)`
- `pulse_http.Hub.reap` (fn) — `pub fn Hub.reap<T: Copy + Eq>(mut h: Hub<T>, mut reactor: http.Reactor, transport: http.SocketTransport) needs { std.sys.Net,std.sys.Poll }`
- `pulse_http.Hub.request_id` (fn) — `pub fn Hub.request_id<T: Copy + Eq>(h: Hub<T>, i: u64, req: http.RequestHead, rx: [u8]) -> Result<str,u16>`
- `pulse_http.Hub.resync` (fn) — `pub fn Hub.resync<T: Copy + Eq>(mut h: Hub<T>)`
- `pulse_http.Json_for_Frame` (impl) — `impl std.Json for pulse_http.Frame`
- `pulse_http.Page` (struct) — `pub struct Page<T: Copy + Eq>`
- `pulse_http.Page.field.csrf` (field) — `csrf: str`
- `pulse_http.Page.field.keys` (field) — `keys: Vec<u64>`
- `pulse_http.Page.field.mount` (field) — `mount: pulse.Mount`
- `pulse_http.Page.field.path` (field) — `path: str`
- `pulse_http.Page.field.query` (field) — `query: str = ""`
- `pulse_http.Page.field.scope` (field) — `scope: pulse.Scope`
- `pulse_http.Page.field.screen` (field) — `screen: pulse.Screen<T>`
- `pulse_http.Page.field.stream` (field) — `stream: Option<Attachment> = .None`
- `pulse_http.accepted` (fn) — `pub fn accepted(result: http.SsePush) -> bool`
- `pulse_http.native` (fn) — `pub fn native(status: pulse.Status, destination: str, routes: [Route], render: (u16) -> http.Response) -> http.Response`
- `pulse_http.stream_config` (fn) — `pub fn stream_config() -> http.SseConfig`
- `pulse_http.typed_hub` (fn) — `pub fn typed_hub<T: Copy + Eq>(pages: pulse.Pages) -> Hub<T>`

## Operations

Reserve capacity before dispatch and release it on completion. Never retry an uncertain command automatically.

[Guide](../limits.md) · [Client](../../examples/durable/server.blood.example)

- `pulse_http.Budget` (struct) — `pub struct Budget`
- `pulse_http.Budget.field.commands` (field) — `commands: u64`
- `pulse_http.Budget.field.mounts` (field) — `mounts: u64`
- `pulse_http.Budget.field.pending` (field) — `pending: u64`
- `pulse_http.Budget.field.reconnects` (field) — `reconnects: u64`
- `pulse_http.Budget.field.streams` (field) — `streams: u64`
- `pulse_http.Budget.field.watches` (field) — `watches: u64`
- `pulse_http.Eq_for_Signal` (impl) — `impl Eq for pulse_http.Signal`
- `pulse_http.Limits` (struct) — `pub struct Limits`
- `pulse_http.Limits.field.actor` (field) — `actor: Budget = .{ mounts: 24,streams: 8,watches: 32,pending: 4,commands: 12,reconnects: 16 }`
- `pulse_http.Limits.field.frame` (field) — `frame: u64 = 49152`
- `pulse_http.Limits.field.process` (field) — `process: Budget = .{ mounts: 128,streams: 64,watches: 256,pending: 16,commands: 96,reconnects: 128 }`
- `pulse_http.Limits.field.queue` (field) — `queue: u64 = 65536`
- `pulse_http.Limits.field.tenant` (field) — `tenant: Budget = .{ mounts: 80,streams: 40,watches: 160,pending: 12,commands: 48,reconnects: 64 }`
- `pulse_http.Limits.status` (fn) — `pub fn Limits.status(l: Limits, actor: Usage, tenant: Usage, total: Usage) -> u16`
- `pulse_http.Limits.valid` (fn) — `pub fn Limits.valid(s: Limits) -> bool`
- `pulse_http.Metrics` (struct) — `pub struct Metrics`
- `pulse_http.Metrics.field.busy` (field) — `busy: u64 = 0`
- `pulse_http.Metrics.field.closed` (field) — `closed: u64 = 0`
- `pulse_http.Metrics.field.coalesced` (field) — `coalesced: u64 = 0`
- `pulse_http.Metrics.field.committed` (field) — `committed: u64 = 0`
- `pulse_http.Metrics.field.denials` (field) — `denials: u64 = 0`
- `pulse_http.Metrics.field.dropped` (field) — `dropped: u64 = 0`
- `pulse_http.Metrics.field.failures` (field) — `failures: u64 = 0`
- `pulse_http.Metrics.field.lag` (field) — `lag: u64 = 0`
- `pulse_http.Metrics.field.mounts` (field) — `mounts: u64 = 0`
- `pulse_http.Metrics.field.peak` (field) — `peak: u64 = 0`
- `pulse_http.Metrics.field.pending` (field) — `pending: u64 = 0`
- `pulse_http.Metrics.field.queued` (field) — `queued: u64 = 0`
- `pulse_http.Metrics.field.render_ms` (field) — `render_ms: u64 = 0`
- `pulse_http.Metrics.field.renders` (field) — `renders: u64 = 0`
- `pulse_http.Metrics.field.resync` (field) — `resync: u64 = 0`
- `pulse_http.Metrics.field.retries` (field) — `retries: u64 = 0`
- `pulse_http.Metrics.field.samples` (field) — `samples: Vec<Sample> = []`
- `pulse_http.Metrics.field.slow` (field) — `slow: u64 = 0`
- `pulse_http.Metrics.field.streams` (field) — `streams: u64 = 0`
- `pulse_http.Metrics.field.throttled` (field) — `throttled: u64 = 0`
- `pulse_http.Metrics.field.watches` (field) — `watches: u64 = 0`
- `pulse_http.Metrics.record` (fn) — `pub fn Metrics.record(mut m: Metrics, kind: Signal, ms: u64 = 0)`
- `pulse_http.Replies` (struct) — `pub struct Replies`
- `pulse_http.Replies.drain` (fn) — `pub fn Replies.drain(mut replies: Replies, mut r: http.Reactor, transport: http.SocketTransport) needs { std.sys.Net, std.sys.Poll }`
- `pulse_http.Replies.new` (fn) — `pub fn Replies.new() -> Replies`
- `pulse_http.Replies.revalidate` (fn) — `pub fn Replies.revalidate(mut replies: Replies, mut r: http.Reactor, transport: http.SocketTransport, allowed: (pulse.Scope) -> bool) needs { std.sys.Net, std.sys.Poll }`
- `pulse_http.Replies.send` (fn) — `pub fn Replies.send(mut replies: Replies, mut r: http.Reactor, transport: http.SocketTransport, id: http.ConnId, now: http.Now, move reply: http.Response, scope: Option<pulse.Scope> = .None) needs { std.sys.Net, std.sys.Poll }`
- `pulse_http.Sample` (struct) — `pub struct Sample`
- `pulse_http.Sample.field.kind` (field) — `kind: Signal`
- `pulse_http.Sample.field.ms` (field) — `ms: u64`
- `pulse_http.Signal` (enum) — `pub enum Signal`
- `pulse_http.Signal.variant.Busy` (variant) — `Busy`
- `pulse_http.Signal.variant.Closed` (variant) — `Closed`
- `pulse_http.Signal.variant.Coalesced` (variant) — `Coalesced`
- `pulse_http.Signal.variant.Committed` (variant) — `Committed`
- `pulse_http.Signal.variant.Denied` (variant) — `Denied`
- `pulse_http.Signal.variant.Failed` (variant) — `Failed`
- `pulse_http.Signal.variant.Render` (variant) — `Render`
- `pulse_http.Signal.variant.Resync` (variant) — `Resync`
- `pulse_http.Signal.variant.Retry` (variant) — `Retry`
- `pulse_http.Signal.variant.Slow` (variant) — `Slow`
- `pulse_http.Signal.variant.Throttle` (variant) — `Throttle`
- `pulse_http.Traffic` (struct) — `pub struct Traffic`
- `pulse_http.Traffic.admit` (fn) — `pub fn Traffic.admit<T: Copy + Eq>(mut t: Traffic, h: Hub<T>, l: Limits, who: pulse.Scope, now: u64, add: Usage) -> u16`
- `pulse_http.Traffic.field.commands` (field) — `commands: Vec<pulse.Scope> = []`
- `pulse_http.Traffic.field.joins` (field) — `joins: Vec<pulse.Scope> = []`
- `pulse_http.Traffic.field.pending` (field) — `pending: Vec<pulse.Scope> = []`
- `pulse_http.Traffic.field.window` (field) — `window: u64 = 0`
- `pulse_http.Traffic.release` (fn) — `pub fn Traffic.release(mut t: Traffic, who: pulse.Scope)`
- `pulse_http.Usage` (struct) — `pub struct Usage`
- `pulse_http.Usage.field.commands` (field) — `commands: u64 = 0`
- `pulse_http.Usage.field.mounts` (field) — `mounts: u64 = 0`
- `pulse_http.Usage.field.pending` (field) — `pending: u64 = 0`
- `pulse_http.Usage.field.reconnects` (field) — `reconnects: u64 = 0`
- `pulse_http.Usage.field.streams` (field) — `streams: u64 = 0`
- `pulse_http.Usage.field.watches` (field) — `watches: u64 = 0`
- `pulse_http.Usage.fits` (fn) — `pub fn Usage.fits(u: Usage, b: Budget) -> bool`
- `pulse_http.deadline` (fn) — `pub fn deadline(key: [u8], who: pulse.Scope, family: u64, record: u64, token: str) -> Option<i64>`
- `pulse_http.defer_reply` (fn) — `pub fn defer_reply(mut tx: std.bytes.Bytes) -> http.StreamAction`
- `pulse_http.issue` (fn) — `pub fn issue(key: [u8], who: pulse.Scope, family: u64, record: u64, nonce: str, expires: i64) -> str`

## HTTP observations

Associate an action only after admission. Keep response and transport decisions independent.

[Guide](../inspector.md) · [Client](../../examples/board/server.blood.example)

- `pulse_http.Hub.batch_cost` (fn) — `pub fn Hub.batch_cost<T: Copy + Eq>(mut h: Hub<T>, i: u64, code: u64, ns: u64)`
- `pulse_http.Hub.begin_action` (fn) — `pub fn Hub.begin_action<T: Copy + Eq>(mut h: Hub<T>, live: bool)`
- `pulse_http.Hub.bind_action` (fn) — `pub fn Hub.bind_action<T: Copy + Eq>(mut h: Hub<T>, i: u64, label: u64)`
- `pulse_http.Hub.command_turn` (fn) — `pub fn Hub.command_turn<T: Copy + Eq>(mut h: Hub<T>, start: u64, end: u64)`
- `pulse_http.Hub.decision` (fn) — `pub fn Hub.decision<T: Copy + Eq>(mut h: Hub<T>, status: pulse.Status, elapsed_ns: Option<u64> = .None)`
- `pulse_http.Hub.handoff` (fn) — `pub fn Hub.handoff<T: Copy + Eq>(mut h: Hub<T>, i: u64, id: http.ConnId, cursor: u64, result: Option<http.SsePush>, queued: Option<u64>)`
- `pulse_http.Hub.pause_action` (fn) — `pub fn Hub.pause_action<T: Copy + Eq>(mut h: Hub<T>) -> ObservedAction`
- `pulse_http.Hub.queue_sample` (fn) — `pub fn Hub.queue_sample<T: Copy + Eq>(mut h: Hub<T>, i: u64, queued: Option<u64>)`
- `pulse_http.Hub.response_code` (fn) — `pub fn Hub.response_code<T: Copy + Eq>(mut h: Hub<T>, status: u16)`
- `pulse_http.Hub.resume_action` (fn) — `pub fn Hub.resume_action<T: Copy + Eq>(mut h: Hub<T>, a: ObservedAction)`
- `pulse_http.Hub.stop_observing` (fn) — `pub fn Hub.stop_observing<T: Copy + Eq>(mut h: Hub<T>)`
- `pulse_http.ObservedAction` (struct) — `pub struct ObservedAction`
- `pulse_http.RegionDuration` (struct) — `pub struct RegionDuration`
- `pulse_http.RegionDuration.field.key` (field) — `key: u64`
- `pulse_http.RegionDuration.field.ns` (field) — `ns: u64`
- `pulse_http.RenderTimes` (struct) — `pub struct RenderTimes`
- `pulse_http.RenderTimes.field.bodies` (field) — `bodies: Vec<RegionDuration> = []`
- `pulse_http.RenderTimes.field.end_ns` (field) — `end_ns: Option<u64> = .None`
- `pulse_http.RenderTimes.field.view_ns` (field) — `view_ns: Option<u64> = .None`
