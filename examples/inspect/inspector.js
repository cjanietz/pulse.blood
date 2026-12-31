(() => {
  "use strict";
  const { Mirror, schedule, kinds, measurements } = PulseInspection;
  const $ = id => document.getElementById(id);
  const el = (name, value, cls) => {
    const node = document.createElement(name);
    if (cls) node.className = cls;
    if (value != null) node.textContent = value;
    return node;
  };
  const names = {
    region: ["Region", "Search", "List", "Count", "Create", "Editor", "Notice", "Seat"],
    topic: ["Topic", "Board", "Task", "Seat"],
    action: ["Action", "Create", "Rename", "Complete", "Reopen", "Delete", "Reserve", "Release"],
    status: ["Unknown", "Committed", "Unchanged", "Validation", "Conflict", "Denied", "Redirect", "Failure", "Uncertain", "Inactive", "Pre-dispatch refusal"],
    push: ["Unavailable", "Sent", "Queued", "Overflow", "Closed", "Stale", "Withheld", "Abandoned"],
    cause: ["Unknown cause", "Initial draw", "Synchronization", "Private feedback", "Publication", "Route invalidation", "Feed gap recovery", "Explicit refresh"],
    failure: ["Unknown", "Stale read", "Invalid render", "Duplicate id", "Watch limit", "HTML error", "Resync", "Access changed", "Page unavailable"],
    close: ["Unknown", "Peer closed", "Overflow", "Write timeout", "I/O error", "Closed", "Shutdown", "Replaced", "Retired"],
    producer: ["Unknown producer", "Board commit", "Durable feed", "External producer"],
  };
  const views = { page: "Pages", region: "Regions", topic: "Topics", action: "Actions", event: "Timeline", finding: "Diagnostics" };
  const missing = "Unavailable";
  const count = (n, noun) => `${n} ${noun}${n === 1 ? "" : noun.endsWith("watch") ? "es" : "s"}`;
  const ms = ns => {
    if (ns == null) return missing;
    const value = BigInt(ns);
    const tail = String(value % 1000000n).padStart(6, "0").replace(/0+$/, "");
    return `${value / 1000000n}${tail ? "." + tail : ""} ms`;
  };
  const bytes = n => n == null ? missing : `${n} B`;
  const unique = (items, key) => [...new Map(items.map(item => [item[key], item])).values()];
  const index = (items, key) => {
    const groups = new Map();
    for (const e of items) {
      if (!groups.has(e[key])) groups.set(e[key], []);
      groups.get(e[key]).push(e);
    }
    return value => value === "0" ? [] : groups.get(value) ?? [];
  };
  const first = (list, kind) => list.find(e => e.kind === kind);
  const all = (list, kind) => list.filter(e => e.kind === kind);
  let mirror = new Mirror();
  let view = "Overview", selected = null, offset = 0, filters = {};
  let catalog = [], token = "", paused = false, fault = "", lastOK = 0;
  let generation = 0, flight, expiryTimer, extraFindings = [];
  const size = 20;
  const toolbar = $("toolbar"), login = $("login"), status = $("source");

  // Index only the current tab's retained interval. Aliases are unique
  // inside one run. A page, connection, region and action are distinct.
  function context() {
    const { data, events, rows } = mirror;
    const state = index(rows, "kind"), byRoot = index(rows, "root"), byPage = index(rows, "page");
    const byAction = index(events, "action"), byRefresh = index(events, "refresh");
    const byPublication = index(events, "publication"), byTopic = index(events, "topic");
    const watches = state("Watch"), pages = state("Page"), streams = state("Attached");
    const regions = unique([...state("Installed"), ...state("Failed")], "root");
    const topics = unique(watches, "topic");
    const bySeq = new Map(events.map(e => [e.seq, e]));
    const actions = all(events, "Action");
    const findings = unique([...(data.findings?.items || []), ...extraFindings], "id").slice(0, data.findings?.count || 0);
    const regionName = id => {
      const row = first(byRoot(id), "Installed") || first(byRoot(id), "Failed");
      return `${names.region[row?.detail] || "Region"} R${id}`;
    };
    const topicName = id => {
      const label = topics.find(e => e.topic === id)?.code || first(byTopic(id), "Publication")?.detail;
      return `${names.topic[label] || "Topic"} T${id}`;
    };
    return { data, events, rows, pages, topics, streams, regions, watches, actions, state, findings,
      byRoot, byPage, byAction, byRefresh, byPublication, byTopic, bySeq, regionName, topicName };
  }

  function go(type, id, label) {
    if (!id || id === "0") return "—";
    const button = el("button", label || id, "link");
    button.type = "button";
    button.dataset.go = type + ":" + id;
    return button;
  }
  const pageLink = id => go("page", id, "Page P" + id);
  const regionLink = (c, id) => go("region", id, c.regionName(id));
  const topicLink = (c, id) => go("topic", id, c.topicName(id));
  const eventLink = (e, label) => go("event", e.seq, label || "Event " + e.seq);
  const actionLink = (c, id) => {
    const action = first(c.byAction(id), "Action");
    return action ? go("action", id, `${names.action[action.detail]} A${id}`) : "Action evidence expired";
  };
  function describe(e) {
    switch (e.kind) {
      case "Page": return "Page mounted";
      case "Attached": return (e.code === "1" ? "Reattached" : "First join") + " · C" + e.connection;
      case "Detached": return names.close[e.code] + " · C" + e.connection;
      case "Retired": return e.code === "1" ? "Page expired" : "Page retired";
      case "Action": return names.action[e.detail] + " · " + (e.code === "2" ? "Live" : "Native");
      case "Decision": return names.status[e.code];
      case "Response": return "HTTP " + e.code;
      case "Publication": return `${names.producer[e.code]} · ${e.value} eligible · ${e.limit === "1" ? "merged" : "new"}`;
      case "Visit": return `${e.value} publications · ${e.code === "1" ? "merged" : "visited"}`;
      case "Selected": return names.cause[e.code] + (e.limit !== "0" ? " · incomplete" : "");
      case "Private": return "Sender only";
      case "Attempt": return e.value === "0" ? "First attempt" : "Retry " + e.value;
      case "Rendered": return e.code === "1" ? ms(e.value) : "Duration unavailable";
      case "Installed": return `Revision ${e.value} · ${bytes(e.limit)} HTML`;
      case "Encoded": return e.code === "3" ? "Invalid frame" : bytes(e.value) + (e.code === "2" ? " · refused" : " JSON");
      case "Push": return `${["Frame", "Snapshot", "Ready", "Ack", "Control"][e.detail]} · ${names.push[e.code]}`;
      case "Queue": return bytes(e.value) + " / " + bytes(e.limit);
      case "Sync": return e.code === "1" ? "Ready handed off" : "Failed before ready";
      case "Feed": return e.code === "2" ? "Poll failed · stale" : (e.code === "3" ? "Gap recovery" : "Covered") + " · lag " + e.value;
      case "Batch": return ["Batch", "Frames", "Dispatch", "View"][e.code] + " · " + ms(e.value);
      case "Failed": return names.failure[e.code];
      case "Ack": return ["Unknown", "Prepared", "Overflow", "No live attachment"][e.code];
      case "Discarded": return e.value + " pending causes retired";
      case "Overflow": return "Attachment closed under pressure";
      default: return e.kind;
    }
  }

  function metric(label, value, note, target) {
    const card = el(target ? "button" : "div", null, "metric");
    if (target) { card.type = "button"; card.dataset.view = target; }
    card.append(el("span", label), el("strong", value), el("small", note));
    return card;
  }

  function overview(c) {
    const queues = c.state("Queue"), feed = c.state("Feed")[0];
    const total = queues.reduce((n, e) => n + BigInt(e.value), 0n);
    const known = queues.length && queues.length === c.streams.length && queues.every(e => e.limit !== "0");
    const pressure = known && queues.reduce((n, e) => Math.max(n, Number(e.value) * 100 / Number(e.limit)), 0);
    const second = BigInt(c.data.ns) - 1000000000n;
    const recent = c.actions.filter(e => BigInt(e.ns) > second);
    const incomplete = (BigInt(c.data.floor) > 1n || mirror.start > 0n) && (!c.events.length || BigInt(c.events[0].ns) > second);
    const lag = feed?.limit === "1" ? feed.value : missing;
    return [
      metric("Connected pages", c.streams.length, count(c.pages.length - c.streams.length, "retained page"), "Pages"),
      metric("Live watches", c.watches.length, count(c.topics.length, "topic"), "Topics"),
      metric("Actions / s", incomplete ? "Incomplete" : recent.length, "Last second of source time", "Actions"),
      metric("Queue pressure", known ? pressure.toFixed(1) + "%" : missing, known ? bytes(total) + " unsent" : "No complete sample", "Performance"),
      metric("Connections", c.streams.length, count(c.pages.length, "mounted page"), "Pages"),
      metric("Installed regions", c.state("Installed").length, count(c.state("Failed").length, "latest failure"), "Regions"),
      metric("Feed lag", lag, feed?.code === "2" ? "Stale · last known positions" : feed ? "Uncovered positions" : "No feed measurement"),
      metric("Capture loss", c.data.lost, c.data.omitted + " omitted causes", "Diagnostics"),
    ];
  }

  function applyFilters(c, events) {
    return events.filter(e => {
      if (filters.page && e.page !== filters.page) return false;
      if (filters.topic && e.topic !== filters.topic) return false;
      if (filters.kind && e.kind !== filters.kind) return false;
      if (filters.outcome && first(c.byAction(e.action), "Decision")?.code !== filters.outcome) return false;
      return true;
    });
  }

  function controls(c) {
    const target = $("controls");
    if (target.dataset.for !== view) {
      target.replaceChildren();
      target.dataset.for = view;
    }
    const select = (name, label, entries) => {
      const id = "filter-" + name;
      let menu = $(id);
      if (!menu) {
        const field = el("label", label);
        menu = el("select");
        menu.id = id;
        menu.addEventListener("change", () => { filters[name] = menu.value; offset = 0; paint(); });
        field.append(menu);
        target.append(field);
      }
      if (filters[name] && !entries.some(([k]) => k === filters[name])) entries.push([filters[name], "Expired selection"]);
      const options = [["", "All"], ...entries].map(([value, text]) => new Option(text, value));
      if (document.activeElement !== menu && (menu.length !== options.length ||
        options.some((o, i) => o.value !== menu.options[i].value || o.text !== menu.options[i].text))) {
        menu.replaceChildren(...options);
      }
      menu.value = filters[name] || "";
    };
    if (["Timeline", "Performance", "Actions"].includes(view)) {
      const values = key => [...new Set([...c.rows, ...c.events].map(e => e[key]))].filter(v => v !== "0");
      select("page", "Page", values("page").map(id => [id, "P" + id]));
      if (view === "Timeline") {
        select("topic", "Topic", values("topic").map(id => [id, c.topicName(id)]));
        select("kind", "Event kind", kinds.slice(1).filter(k => k !== "Health").map(k => [k, k]));
      }
      if (view !== "Performance") select("outcome", "Outcome", names.status.map((s, i) => [String(i), s]).slice(1));
      if (!$("reset")) {
        const reset = el("button", "Reset filters");
        reset.id = "reset";
        reset.onclick = () => { filters = {}; offset = 0; paint(); };
        target.append(reset);
      }
    }
    if (view === "Diagnostics" && !$("settings")) {
      const form = el("form");
      form.id = "settings";
      form.autocomplete = "off";
      const field = (label, node) => {
        const box = el("label", label);
        box.append(node);
        form.append(box);
        return node;
      };
      const rule = field("Rule", el("select"));
      for (const r of catalog) rule.append(new Option(r.code + " · " + r.title, r.id));
      const threshold = field("Threshold", el("input"));
      const windowMs = field("Window (ms)", el("input"));
      for (const input of [threshold, windowMs]) {
        input.inputMode = "numeric";
        input.maxLength = 20;
        input.required = true;
      }
      const update = () => {
        const r = catalog[Number(rule.value) - 1];
        threshold.value = r.threshold;
        threshold.parentNode.firstChild.nodeValue = "Threshold (" + r.unit + ")";
        windowMs.value = r.window;
        windowMs.disabled = r.window === "0";
      };
      rule.onchange = update;
      update();
      const apply = el("button", "Apply rule", "primary");
      const notice = el("span");
      notice.setAttribute("role", "status");
      form.append(apply, notice);
      form.onsubmit = async e => {
        e.preventDefault();
        if (apply.disabled) return;
        apply.disabled = true;
        const reader = token;
        try {
          const result = await post("/rules", [rule.value, threshold.value, windowMs.value].join(" "));
          if (reader !== token) return;
          catalog = JSON.parse(result);
          extraFindings = [];
          notice.textContent = "Rule saved for this viewer";
        } catch (error) { notice.textContent = error.message; }
        finally { apply.disabled = false; }
      };
      target.append(form);
    }
    target.hidden = !target.childElementCount;
  }

  function actionInfo(c, a) {
    const related = c.byAction(a.action);
    const outcome = first(related, "Decision");
    const response = first(related, "Response");
    const batch = related.find(e => e.kind === "Batch" && e.code === "2" && e.detail === "1");
    return { outcome: outcome ? describe(outcome) : "Pending or unavailable", response: response ? describe(response) : missing,
      time: outcome?.limit === "1" ? ms(outcome.value) + " worker" : batch ? ms(batch.value) + " dispatch" : missing };
  }

  function table(c) {
    switch (view) {
      case "Pages": return ["Page lifetimes", ["Page", "State", "Connection", "Regions", "Watches"], c.pages, "page",
        e => {
          const state = c.byPage(e.page), connection = first(state, "Attached");
          return [pageLink(e.page), connection ? "Attached" : "Retained", connection ? "C" + connection.connection : "—",
            all(state, "Installed").length, all(state, "Watch").length];
        }];
      case "Regions": return ["Region installations", ["Region", "Page", "Revision", "Render", "HTML"], c.regions, "root",
        e => {
          const rows = c.byRoot(e.root), last = first(rows, "Installed"), body = first(rows, "Rendered");
          return [regionLink(c, e.root), pageLink(e.page), last?.value ?? missing, body ? describe(body) : missing, bytes(last?.limit)];
        }];
      case "Topics": return ["Active topics", ["Topic", "Watching regions", "Pages", "Publications in history"], c.topics, "topic",
        e => {
          const watching = c.watches.filter(w => w.topic === e.topic);
          return [topicLink(c, e.topic), watching.length, unique(watching, "page").length, all(c.byTopic(e.topic), "Publication").length];
        }];
      case "Actions": return ["Action history", ["Action", "Page", "Mode", "Outcome", "Response", "Duration"], applyFilters(c, c.actions).reverse(), "action",
        e => {
          const info = actionInfo(c, e);
          return [actionLink(c, e.action), pageLink(e.page), e.code === "2" ? "Live" : "Native", info.outcome, info.response, info.time];
        }];
      case "Performance": {
        const events = applyFilters(c, c.events);
        const unit = (row, key) => !row.count ? missing : row.unit === "ns" ? ms(row[key]) : String(row[key]);
        const window = events.length ? ms(BigInt(events.at(-1).ns) - BigInt(events[0].ns)) : missing;
        return [`${filters.page ? "P" + filters.page : "All pages"} · retained samples over ${window}`,
          ["Measurement", "Samples", "p50", "p95", "p99", "Peak"], measurements(events), "name", row => [
            row.name + (row.unit === "ns" ? " (ms)" : " (" + row.unit + ")"), row.count,
            unit(row, "p50"), unit(row, "p95"), unit(row, "p99"), row.peakEvent ? eventLink(row.peakEvent, unit(row, "peak")) : missing]];
      }
      case "Diagnostics": return ["Findings", ["Rule", "Condition", "Scope", "Value", "Threshold"], c.findings, "id",
        f => {
          const r = catalog[f.rule - 1];
          return [go("finding", f.id, r.code + " · " + r.title), f.status, r.scope + (f.scope !== "0" ? " " + f.scope : ""),
            findingValue(f, r), f.threshold + " " + r.unit];
        }];
      default: {
        const recent = view === "Overview";
        const events = applyFilters(c, c.events).reverse();
        return [recent ? "Recent activity" : "Observation timeline", ["Sequence", "Event", "Page", "Region", "Details"],
          recent ? events.slice(0, 8) : events, "seq", e => [eventLink(e, "#" + e.seq), e.kind, pageLink(e.page), regionLink(c, e.root), describe(e)]];
      }
    }
  }

  function findingValue(f, r) {
    return r.id === 6 ? bytes(f.value) + " / " + bytes(f.budget) : f.value + " " + r.unit;
  }

  function fillTable(c) {
    const [caption, columns, items, key, cells] = table(c);
    $("caption").textContent = caption;
    if ($("columns").dataset.for !== view) {
      $("columns").dataset.for = view;
      $("columns").replaceChildren(...columns.map(name => { const th = el("th", name); th.scope = "col"; return th; }));
    }
    const count = view === "Diagnostics" ? c.data.findings.count : items.length;
    const active = document.activeElement.closest("#records tr");
    if (active) {
      const index = items.findIndex(e => e[key] === active.dataset.id);
      if (index >= 0) offset = Math.floor(index / size) * size;
    }
    offset = Math.min(offset, Math.max(0, Math.floor((count - 1) / size) * size));
    const nodes = items.slice(offset, offset + size).map(e => {
      const tr = el("tr");
      tr.dataset.id = e[key];
      tr.dataset.run = c.data.run;
      for (const cell of cells(e)) {
        const td = el("td");
        td.append(cell);
        tr.append(td);
      }
      if (selected && tr.querySelector(`[data-go="${selected.type}:${selected.id}"]`)) tr.className = "selected";
      return tr;
    });
    sync($("records"), nodes);
    $("range").textContent = count ? `${offset + 1}–${Math.min(offset + nodes.length, count)} of ${count}` : "0 results";
    $("empty").hidden = !!nodes.length;
    $("empty").textContent = view === "Diagnostics" ? "No findings for these thresholds." : "No matching observations.";
    $("pager").hidden = view === "Overview" || !count;
    $("previous").disabled = offset === 0;
    $("next").disabled = offset + nodes.length >= count;
  }

  // Reuse unchanged nodes, particularly keyboard targets during insertion.
  function sync(parent, nodes) {
    for (let i = 0; i < nodes.length; i++) {
      const next = nodes[i], old = parent.children[i];
      if (old?.isEqualNode(next)) continue;
      const match = [...parent.children].slice(i + 1).find(n => n.isEqualNode(next));
      if (match) parent.insertBefore(match, old);
      else if (old && next.dataset.id && old.dataset.id !== next.dataset.id) parent.insertBefore(next, old);
      else if (old) old.replaceWith(next);
      else parent.append(next);
    }
    while (parent.childElementCount > nodes.length) parent.lastElementChild.remove();
  }

  function detail(c) {
    const panel = $("detail");
    panel.hidden = !selected;
    if (!selected) { panel.replaceChildren(); return; }
    const { type, id } = selected;
    const nodes = [];
    const line = (...parts) => {
      const row = el("p");
      for (const part of parts) row.append(part);
      nodes.push(row);
    };
    const heading = title => nodes.push(el("h4", title));
    const close = el("button", "Close", "close");
    close.id = "close";
    const title = el("h3", "", "subject");
    title.id = "subject";
    title.tabIndex = -1;
    nodes.push(close, title);
    const expired = () => {
      title.textContent = "Selection expired";
      line("This lifetime or observation is no longer available. Choose another entry.");
    };
    const refresh = (ref, root) => {
      const evidence = c.byRefresh(ref).filter(e => e.root === root);
      const causes = all(evidence, "Selected");
      heading("Why refresh F" + ref + "?");
      if (!causes.length || causes[0].value === "0") line("Incomplete · cause unavailable or expired.");
      if (causes.length && (causes[0].limit !== "0" || BigInt(causes[0].value) > BigInt(causes.length))) {
        line("Incomplete · " + causes[0].limit + " omitted causes. Earlier links may have expired.");
      }
      if (causes.length > 1) line(count(causes.length, "known cause") + " merged into one refresh.");
      for (const e of causes) {
        if (e.code === "4") {
          const publication = first(c.byPublication(e.publication), "Publication");
          if (!publication || publication.topic !== e.topic) {
            line("Incomplete · publication " + e.publication + " expired.");
            continue;
          }
          line(topicLink(c, e.topic), " from ", eventLink(publication, "publication " + e.publication),
            " · ", publication.action !== "0" ? actionLink(c, publication.action) : names.producer[publication.code]);
          const siblings = all(c.byPublication(e.publication), "Selected").filter(other => other.root !== root && other.topic === e.topic);
          for (const other of siblings.slice(0, 8)) line("Also refreshed ", regionLink(c, other.root), " on ", pageLink(other.page),
            " · ", eventLink(other, "F" + other.refresh));
          if (siblings.length > 8) line(count(siblings.length - 8, "more target") + " in the timeline.");
        } else {
          line(eventLink(e, names.cause[e.code] || "Unknown cause"), e.action !== "0" ? " from " : "",
            e.action !== "0" ? actionLink(c, e.action) : "");
        }
      }
      heading("Attempts and delivery");
      for (const event of evidence.filter(e => ["Attempt", "Rendered", "Failed", "Installed", "Encoded", "Push"].includes(e.kind)).slice(-20)) {
        line(eventLink(event, event.kind), " · ", describe(event));
      }
      if (!first(evidence, "Installed")) line("No installation in this interval.");
      if (!first(evidence, "Push")) line("No observed snapshot handoff.");
    };

    if (selected.run !== c.data.run) expired();
    else if (type === "page") {
      const state = c.byPage(id);
      if (!first(state, "Page")) expired();
      else {
        title.textContent = "Page P" + id;
        const connection = first(state, "Attached");
        line(connection ? "Active connection C" + connection.connection : "Retained without an active connection");
        heading("Regions");
        for (const e of c.regions.filter(e => e.page === id)) line(regionLink(c, e.root));
        heading("Recent lifecycle");
        const lifecycle = c.events.filter(e => e.page === id && ["Page", "Attached", "Detached", "Sync"].includes(e.kind));
        if (!lifecycle.length) line("Earlier evidence expired.");
        for (const e of lifecycle.slice(-10)) line(eventLink(e, describe(e)));
      }
    } else if (type === "topic") {
      const subscribers = c.watches.filter(e => e.topic === id);
      if (!subscribers.length) expired();
      else {
        title.textContent = c.topicName(id);
        line(count(subscribers.length, "active watch"));
        const start = selected.start || 0;
        for (const w of subscribers.slice(start, start + size)) line(regionLink(c, w.root), " on ", pageLink(w.page), " · C" + w.connection);
        if (subscribers.length > size) {
          const more = el("button", start + size >= subscribers.length ? "First subscribers" : "Next subscribers");
          more.id = "more-subscribers";
          more.dataset.start = start + size >= subscribers.length ? "0" : String(start + size);
          nodes.push(more);
        }
        heading("Recent publications");
        for (const pub of all(c.byTopic(id), "Publication").slice(-8)) line(eventLink(pub), " · ", describe(pub));
      }
    } else if (type === "region") {
      const state = c.byRoot(id), last = first(state, "Installed"), failure = first(state, "Failed");
      const body = first(state, "Rendered"), encoded = first(state, "Encoded"), sent = first(state, "Push");
      if (!last && !failure) expired();
      else {
        title.textContent = c.regionName(id);
        line("Owned by ", pageLink((last || failure).page));
        heading("Last installation");
        line(last ? describe(last) : missing);
        line("Last measured body · ", body ? describe(body) : missing);
        if (encoded) line("Encoded F" + encoded.refresh + " · ", describe(encoded));
        if (sent) line("Handoff F" + sent.refresh + " · ", describe(sent));
        if (failure) { heading("Latest attempt failed"); line(describe(failure), " · F" + failure.refresh); }
        heading("Active watches");
        const watches = all(state, "Watch");
        if (!watches.length) line("No active watches.");
        for (const w of watches) line(topicLink(c, w.topic));
        refresh((failure || last).refresh, id);
      }
    } else if (type === "action") {
      const trace = c.byAction(id), e = first(trace, "Action");
      if (!e) expired();
      else {
        const info = actionInfo(c, e);
        title.textContent = names.action[e.detail] + " A" + id;
        line(eventLink(e, e.code === "2" ? "Live" : "Native"), " · ", e.page === "0" ? "No verified page" : pageLink(e.page));
        line(info.outcome, " · ", info.response, " · ", info.time);
        heading("Shared publications");
        const pubs = all(trace, "Publication");
        if (!pubs.length) line("No linked publication.");
        for (const p of pubs.slice(0, 16)) {
          line(eventLink(p, "Publication " + p.publication), " · ", topicLink(c, p.topic), " · ", p.value + " eligible");
          const targets = all(c.byPublication(p.publication), "Selected").filter(t => t.topic === p.topic);
          for (const t of targets.slice(0, 12)) line("Refreshed ", regionLink(c, t.root), " on ", pageLink(t.page), " · ", eventLink(t, "F" + t.refresh));
          if (!targets.length && p.value !== "0") line("Targets unavailable or pending.");
          if (targets.length > 12) line(count(targets.length - 12, "more target") + " in the timeline.");
        }
        heading("Private feedback");
        const privateRows = trace.filter(e => ["Private", "Ack", "Push"].includes(e.kind) && e.page === first(trace, "Action").page);
        if (!privateRows.length) line("No private handoff in this interval.");
        for (const row of privateRows.slice(0, 16)) line(eventLink(row, row.kind), " · ", describe(row), " ",
          row.root !== "0" ? regionLink(c, row.root) : pageLink(row.page));
      }
    } else if (type === "event") {
      const e = c.bySeq.get(id);
      if (!e) expired();
      else {
        title.textContent = e.kind + " #" + e.seq;
        line(describe(e));
        line(e.ns + " ns · source time");
        if (e.page !== "0") line(pageLink(e.page), e.connection === "0" ? "" : " · C" + e.connection);
        if (e.action !== "0") line("Action · ", actionLink(c, e.action));
        if (e.topic !== "0") line("Topic · ", topicLink(c, e.topic));
        if (e.root !== "0") line("Region · ", regionLink(c, e.root));
        if (e.refresh !== "0") refresh(e.refresh, e.root);
        else if (e.publication !== "0") {
          heading("Linked refreshes");
          for (const target of all(c.byPublication(e.publication), "Selected").slice(0, 20)) {
            line(eventLink(target, "F" + target.refresh), " · ", regionLink(c, target.root), " on ", pageLink(target.page));
          }
        }
      }
    } else if (type === "finding") {
      const f = c.findings.find(row => row.id === id);
      if (!f) expired();
      else {
        const rule = catalog[f.rule - 1], event = c.bySeq.get(f.evidence);
        title.textContent = rule.code + " · " + rule.title;
        line(f.status, " · ", rule.scope, f.scope === "0" ? "" : " " + f.scope);
        line(findingValue(f, rule), " · threshold ", f.threshold, " ", rule.unit);
        if (f.window !== "0") line("Rolling window · " + f.window + " ms");
        if (f.status === "Resolved") line("Recovery measurement · " + f.current);
        heading("Evidence");
        if (f.rule === 10) line("Reserved loss counters · ", f.updated, " ns");
        else if (!event) line("Evidence expired · event " + f.evidence);
        else line(eventLink(event), " · ", describe(event));
        heading("Next check");
        line(rule.suggestion);
      }
    }
    sync(panel, nodes);
  }

  function summary(c) {
    if (view === "Overview") return overview(c);
    if (view === "Performance") {
      const current = applyFilters(c, c.events);
      const visits = all(current, "Visit");
      const merged = measurements(current).at(-1);
      return [
        metric("Publications", all(current, "Publication").length, "Observed producers"),
        metric("Subscriber visits", visits.length, "Before target deduplication"),
        metric("Merged causes", merged.total, count(merged.count, "selection")),
        metric("Installations", all(current, "Installed").length, "Successful replacements"),
        metric("Trace payload", bytes(c.data.retained), bytes(c.data.reserved) + " capture budget"),
      ];
    }
    if (view === "Diagnostics") {
      const report = c.data.findings;
      const notices = [];
      if (report.limited) notices.push("Finding capacity reached");
      if (report.incomplete.length) notices.push("Incomplete intervals · " + report.incomplete.map(id => catalog[id-1].code).join(", "));
      return notices.map(text => el("p", text, "notice"));
    }
    return [];
  }

  function paint() {
    if (!mirror.data) return;
    const c = context();
    const focus = document.activeElement;
    const scope = focus.closest("#records, #detail, #summary");
    const focusRow = focus.closest("#records tr")?.dataset.id;
    $("run").textContent = "Run " + c.data.run;
    $("title").textContent = view;
    $("sequence").textContent = "Through #" + c.data.through + " · floor " + c.data.floor;
    status.textContent = fault || (c.data.stale ? "Stale · source delayed" : paused ? "Paused" : c.data.caught ? "Live" : "Catching up");
    status.dataset.live = String(status.textContent === "Live");
    $("pause").textContent = paused ? "Resume" : "Pause";
    for (const button of document.querySelectorAll("nav button")) {
      if (button.dataset.view === view) button.setAttribute("aria-current", "page");
      else button.removeAttribute("aria-current");
    }
    const warnings = [mirror.boundary, c.data.truncated && "Incomplete state",
      (fault || c.data.stale) && "Stale · showing the last observation"].filter(Boolean);
    $("boundary").hidden = !warnings.length;
    $("boundary").textContent = warnings.join(" · ");
    sync($("summary"), summary(c));
    controls(c);
    fillTable(c);
    detail(c);
    if (scope && !focus.isConnected && !scope.hidden) {
      const replacement = [...scope.querySelectorAll("button")].find(button =>
        (focus.id && button.id === focus.id) ||
        (focus.dataset.go && button.dataset.go === focus.dataset.go && button.closest("tr")?.dataset.id === focusRow) ||
        (focus.dataset.view && button.dataset.view === focus.dataset.view));
      (replacement || $("subject") || $("title")).focus({ preventScroll: true });
    }
  }

  function navigate(target, selection = null) {
    if (target !== view || !selection) { filters = {}; offset = 0; }
    view = target;
    selected = selection;
    if (selection?.type === "event") {
      const pos = mirror.events.findLastIndex(e => e.seq === selection.id);
      if (pos >= 0) offset = Math.floor((mirror.events.length - 1 - pos) / size) * size;
    }
    paint();
    (selection ? $("subject") : $("title")).focus();
  }

  document.addEventListener("click", event => {
    const button = event.target.closest("button");
    if (!button || !mirror.data) return;
    const { view: target, go } = button.dataset;
    if (target) { navigate(target); return; }
    if (go) {
      const [type, id] = go.split(":");
      navigate(views[type], { type, id, run: mirror.data.run });
      return;
    }
    if (button.id === "more-subscribers") { selected.start = Number(button.dataset.start); paint(); }
    if (button.id === "close") { selected = null; paint(); $("title").focus(); }
    if (button.id === "previous" || button.id === "next") {
      offset += button.id === "next" ? size : -size;
      paint();
      $("scroll").focus();
    }
  });

  async function post(url, body, signal, credential = token) {
    const headers = { "Content-Type": "text/plain" };
    if (credential) headers.Authorization = "Bearer " + credential;
    const response = await fetch(url, { method: "POST", cache: "no-store", mode: "same-origin", credentials: "omit",
      redirect: "error", referrerPolicy: "same-origin", headers, body, signal });
    if (response.status === 401 && credential === token && token) end("Session expired. Use a new code.", false);
    if (response.status === 422 && url === "/rules") throw new Error(await response.text());
    if (!response.ok) throw new Error(response.status === 429 ? "Reader or attempt limit reached. Try again shortly." :
      url === "/access" ? "Code invalid or expired. Use a fresh code." : "Request refused");
    // Paused tabs stop polling. Expire their private projection locally
    // even if the user never resumes or the service has since exited.
    if (credential && token === credential && url !== "/leave") {
      clearTimeout(expiryTimer);
      expiryTimer = setTimeout(() => end("Session expired. Use a new code.", false), 60000);
    }
    return response.text();
  }

  async function poll() {
    const serial = generation;
    const controller = new AbortController();
    flight = controller;
    const timeout = setTimeout(() => controller.abort(), 8000);
    const read = body => post("/read", body, controller.signal).then(JSON.parse);
    try {
      const draft = Object.assign(new Mirror(), mirror);
      await draft.update(read);
      if (serial !== generation || paused) return;
      const more = [], report = draft.data.findings;
      if (view === "Diagnostics" && report.count > report.items.length) {
        let before = report.items.at(-1)?.id;
        while (before && report.items.length + more.length < report.count && more.length < 112) {
          const page = JSON.parse(await post("/findings", before, controller.signal));
          if (!page.items.length) break;
          more.push(...page.items);
          before = page.items.at(-1).id;
        }
      }
      if (serial !== generation || paused) return;
      if (mirror.data && draft.data.run !== mirror.data.run) {
        selected = null;
        filters = {};
        offset = 0;
      }
      mirror = draft;
      extraFindings = more;
      fault = "";
      lastOK = performance.now();
      paint();
    } catch (error) {
      if (serial !== generation || paused) return;
      fault = error.message === "Incompatible inspection data" ? "Incompatible format" : "Stale · disconnected";
      if (performance.now() - lastOK >= 60000) { end("Run unavailable. Use a new code.", false); return; }
      status.textContent = fault;
      status.dataset.live = "false";
      paint();
    } finally {
      clearTimeout(timeout);
      if (flight === controller) flight = null;
    }
  }

  const scheduler = schedule(poll);
  $("pause").onclick = () => {
    paused = !paused;
    generation++;
    if (paused) { scheduler.stop(); flight?.abort(); }
    else scheduler.start();
    paint();
  };
  $("clear").onclick = () => {
    generation++;
    flight?.abort();
    mirror.clear();
    offset = 0;
    paint();
  };

  function end(message = "Signed out.", notify = true) {
    scheduler.stop();
    clearTimeout(expiryTimer);
    generation++;
    flight?.abort();
    if (notify && token) post("/leave", "").catch(() => {});
    token = "";
    catalog = [];
    extraFindings = [];
    mirror = new Mirror();
    selected = null;
    filters = {};
    offset = 0;
    view = "Overview";
    fault = "";
    paused = false;
    status.textContent = "Connecting";
    status.dataset.live = "false";
    $("workspace").hidden = toolbar.hidden = true;
    $("welcome").hidden = false;
    for (const id of ["summary", "records", "detail", "controls", "boundary", "sequence", "range", "run", "caption"]) $(id).replaceChildren();
    $("access-status").textContent = message;
    $("code").value = "";
    $("code").focus();
  }

  window.addEventListener("pagehide", () => end("Use a new code to reconnect."));
  $("leave").onclick = () => end();
  $("code").spellcheck = false;
  login.onsubmit = async event => {
    event.preventDefault();
    const submit = login.querySelector("button");
    if (submit.disabled) return;
    submit.disabled = true;
    const code = $("code").value.trim();
    $("code").value = "";
    $("access-status").textContent = "Connecting…";
    const serial = ++generation;
    try {
      const secret = await post("/access", code);
      if (serial !== generation || !/^[0-9a-f]{64}$/.test(secret)) return;
      token = secret;
      const rules = await post("/rules", "list");
      if (serial !== generation) return;
      catalog = JSON.parse(rules);
      lastOK = performance.now();
      $("welcome").hidden = true;
      $("workspace").hidden = toolbar.hidden = false;
      $("title").focus();
      scheduler.start();
    } catch (error) {
      if (serial === generation) end(error.message);
    } finally { submit.disabled = false; }
  };
})();
