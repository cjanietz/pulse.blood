// Pulse protocol 1. The server owns the page model and every region's HTML.
(() => {
  "use strict";
  const page = document.body;
  const root = document.getElementById("pulse");
  const status = document.getElementById("connection");
  if (!root || !status || page.dataset.pulseStarted || !window.EventSource ||
      !window.fetch || !window.BigInt || !window.FormData || !window.SubmitEvent ||
      !window.crypto?.randomUUID || !window.AbortController || !window.TextEncoder) return;
  let {protocol, build, mount, page: path} = page.dataset;
  if (!mount || !build || !path || !/^\/(?!\/)/.test(path) || path.includes("\\")) return;
  page.dataset.pulseStarted = "1";
  const keys = new Set([...root.children].map(node => node.id));
  const pending = new Map();
  let stream, timer, attachment, generation = 0, backoff = 250;
  let retired = false, hidden = false, restoring = false, uncertain = false;

  // Protected values never include hidden fields, destinations or credentials.
  const limits = Object.freeze({editors: 16, draftBytes: 4096, roots: 8, rootBytes: 65536});
  const drafts = new Map(), deferred = new Map(), composing = new Set();
  const editorSelector = "form[data-pulse-editor]";
  const editable = 'input[type=text],textarea,input[type=checkbox]';
  const dismissed = new Map();
  let owner = page.dataset.pulseOwner;
  let sequence = 0;

  function identity(form) {
    const record = form.dataset.pulseEditor;
    const id = form.getAttribute("id");
    const region = form.closest("[data-revision]");
    if (!region || !id?.startsWith(region.id + "-f") || !/^pulse-\d+-f\d+$/.test(id) ||
        (form.elements.namedItem("id")?.value || "0") !== record ||
        form.elements.namedItem("mount")?.value !== mount) return null;
    return id + ":" + record;
  }

  function values(form) {
    return [...form.querySelectorAll(editable)].filter(c => c.id && !c.disabled && !c.readOnly)
      .map(c => ({id: c.id, type: c.type, value: c.type === "checkbox" ? c.checked : c.value}));
  }

  function restore(form, draft) {
    for (const item of draft.values) {
      const field = [...form.querySelectorAll(editable)].find(c => c.id === item.id && c.type === item.type);
      if (!field || field.disabled || field.readOnly) continue;
      if (field.type === "checkbox") field.checked = item.value;
      else field.value = item.value;
    }
    const version = form.elements.namedItem("version");
    if (version && draft.base != null) version.value = draft.base;
  }

  function remember(form) {
    const key = identity(form);
    const previous = drafts.get(key);
    if (!key || (previous && previous.mount !== mount)) return null;
    const fields = values(form);
    const size = new TextEncoder().encode(JSON.stringify(fields)).length;
    if ((!previous && drafts.size >= limits.editors) || size > limits.draftBytes) {
      if (previous) restore(form, previous);
      else form.reset();
      status.textContent = "Draft limit reached. Finish an edit or shorten the text.";
      return null;
    }
    const draft = previous || {mount, key, base: form.elements.namedItem("version")?.value};
    draft.seq = ++sequence;
    draft.values = fields;
    drafts.set(key, draft);
    return draft;
  }

  function control(box, label, action) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    button.addEventListener("click", action);
    box.append(button);
  }

  function latest(form) {
    form.reset();
    if (form.dataset.pulseCurrent) {
      form.elements.namedItem("version").value = form.dataset.pulseCurrent;
      const text = form.querySelector("input[type=text]");
      if (text) text.value = form.dataset.pulseLatest;
    }
    for (const e of form.querySelectorAll("[role=alert]")) e.remove();
    for (const e of form.querySelectorAll("[aria-invalid]")) {
      e.removeAttribute("aria-invalid");
      e.removeAttribute("aria-describedby");
    }
  }

  function reconcile(region) {
    for (const box of region.querySelectorAll("[data-pulse-review]")) box.remove();
    for (const form of region.querySelectorAll(editorSelector)) {
      const key = identity(form);
      if (!key) continue;
      const prior = form.dataset.pulseRequest;
      if (prior && dismissed.get(key) === prior) latest(form);
      const draft = drafts.get(key);
      if (!draft) continue;
      const box = document.createElement("div");
      box.dataset.pulseReview = "";
      box.setAttribute("role", "status");
      form.after(box);
      const current = form.dataset.pulseCurrent;
      const discard = () => {
        drafts.delete(key);
        form.inert = false;
        if (prior) dismissed.set(key, prior);
        latest(form);
        box.remove();
        form.querySelector(editable)?.focus();
      };
      if (draft.mount !== mount) {
        form.inert = true;
        box.textContent = "Unsaved changes from the previous page. ";
        control(box, "Restore draft", () => {
          draft.mount = mount;
          form.inert = false;
          reconcile(region);
          form.querySelector(editable)?.focus();
        });
        control(box, "Discard draft", discard);
        continue;
      }
      restore(form, draft);
      if (prior && (prior !== draft.request || draft.submitted !== draft.seq)) {
        box.textContent = "Feedback applies to an earlier edit. ";
        for (const e of form.querySelectorAll("[aria-invalid]")) {
          e.removeAttribute("aria-invalid");
          e.removeAttribute("aria-describedby");
        }
      }
      if (current && current !== draft.base) {
        box.append("Record changed. Latest value: " + form.dataset.pulseLatest + ". ");
        control(box, "Keep editing", () => form.querySelector(editable)?.focus());
        control(box, "Reload latest", discard);
        control(box, "Review and resubmit", () => {
          draft.base = current;
          draft.seq = ++sequence;
          restore(form, draft);
          box.textContent = "Reviewed. Choose Save to submit against version " + current + ".";
          form.querySelector(editable)?.focus();
        });
      } else if (!box.textContent) box.remove();
    }
    const removed = region.querySelector("[data-pulse-removed]");
    if (!removed) return;
    for (const [key, draft] of drafts) {
      if (!key.startsWith(region.id + "-f") || !key.endsWith(":" + removed.dataset.pulseRemoved)) continue;
      const box = document.createElement("div");
      box.dataset.pulseReview = "";
      removed.after(box);
      const reveal = () => {
        const copy = document.createElement("textarea");
        copy.readOnly = true;
        copy.setAttribute("aria-label", "Copy deleted draft");
        copy.value = draft.values.map(f => f.value).join("\n");
        box.replaceChildren(copy);
        control(box, "Discard draft", () => { drafts.delete(key); box.remove(); });
      };
      if (draft.mount === mount) reveal();
      else control(box, "Restore draft", reveal);
    }
  }

  function busy(region) {
    return [...composing].some(c => region.contains(c)) ||
      [...region.querySelectorAll('input[type=file]')].some(c => c.files.length);
  }

  function release(region) {
    const frame = deferred.get(region?.id);
    if (!frame || busy(region)) return;
    deferred.delete(region.id);
    if (!hidden && !retired && frame.mount === mount && !apply(frame)) recover();
  }

  root.addEventListener("input", event => {
    const c = event.target;
    if (c.matches(editable) && c.form?.matches(editorSelector)) remember(c.form);
  });
  root.addEventListener("compositionstart", e => composing.add(e.target));
  root.addEventListener("compositionend", e => {
    composing.delete(e.target);
    release(e.target.closest("[data-revision]"));
  });
  root.addEventListener("change", e => {
    if (e.target.type === "file") release(e.target.closest("[data-revision]"));
  });

  function replace(current, next) {
    const active = document.activeElement;
    const focused = current.contains(active);
    const form = active.form;
    const key = form?.matches(editorSelector) && identity(form);
    const scroll = [active.scrollLeft, active.scrollTop, window.scrollX, window.scrollY];
    const selection = active.selectionStart == null ? null :
      [active.selectionStart, active.selectionEnd, active.selectionDirection];
    current.replaceWith(next);
    reconcile(next);
    if (!focused) return;
    const same = active.id && document.getElementById(active.id);
    const action = form?.getAttribute("id");
    const button = active.type === "submit" && action &&
      [...next.querySelectorAll("button")].find(b => b.form?.getAttribute("id") === action && b.value === active.value);
    if (same && next.contains(same) && same.type === active.type &&
        (!key || (same.form && identity(same.form) === key))) {
      same.focus({preventScroll: true});
      if (selection) same.setSelectionRange(...selection);
      same.scrollLeft = scroll[0];
      same.scrollTop = scroll[1];
      window.scrollTo(scroll[2], scroll[3]);
    } else if (button) {
      button.focus({preventScroll: true});
    } else {
      const neighbor = next.querySelector("[data-pulse-canonical], button, input:not([type=hidden])");
      (neighbor || status).focus({preventScroll: true});
      if (neighbor) {
        const notice = document.createElement("span");
        notice.setAttribute("role", "status");
        next.append(notice);
        notice.textContent = "List updated. The previous control is no longer available.";
      }
    }
  }

  function report() {
    status.textContent = uncertain ? "Response lost. Check current state before trying again." :
      pending.size ? "Saving…" : attachment ? "Live" : "Reconnecting…";
  }

  function disconnect() {
    ++generation;
    clearTimeout(timer);
    stream?.close();
    attachment = null;
    for (const command of pending.values()) {
      uncertain = true;
      finish(command);
    }
  }

  function retire(denied) {
    cancelNavigation();
    retired = true;
    disconnect();
    if (denied) {
      drafts.clear();
      dismissed.clear();
      deferred.clear();
      composing.clear();
      root.replaceChildren();
    }
    root.inert = true;
    const link = document.createElement("a");
    link.href = managed ? location.href : path;
    link.textContent = "Open a fresh page";
    if (!denied && managed && owner) {
      link.addEventListener("click", event => {
        event.preventDefault();
        retired = false;
        navigate(new URL(location.href), "replace");
      });
    }
    status.replaceChildren(denied ? "Access lost. " : "Page expired. ", link);
  }

  // EventSource does not expose a failed handshake's HTTP status.
  function recover() {
    if (hidden || retired) return;
    disconnect();
    report();
    const epoch = generation;
    timer = setTimeout(async () => {
      const controller = new AbortController();
      const deadline = setTimeout(() => controller.abort(), 5000);
      try {
        const response = await fetch(path + "/status?mount=" + encodeURIComponent(mount),
          {cache: "no-store", redirect: "error", signal: controller.signal});
        if (epoch !== generation) return;
        if (response.status === 403 || response.status === 401) return retire(true);
        if (response.status === 409 || response.status === 404) return retire(false);
        if (response.ok && await response.text() === "resume") {
          if (epoch === generation) connect();
          return;
        }
      } catch { /* Retry only the read. */ }
      finally { clearTimeout(deadline); }
      if (epoch === generation) recover();
    }, Math.ceil(backoff * (0.75 + 0.25 * Math.random())));
    backoff = Math.min(backoff * 2, 5000);
  }

  function counter(value) {
    if (typeof value !== "string" || !/^(0|[1-9][0-9]{0,19})$/.test(value)) return null;
    const n = BigInt(value);
    return n <= BigInt("18446744073709551615") ? n : null;
  }

  function safe(next) {
    if (next.tagName !== "DIV" || next.querySelector("[data-revision],script,iframe,object,embed,base,meta,link,template")) return false;
    for (const node of [next, ...next.querySelectorAll("*")]) {
      if (node !== next && keys.has(node.id)) return false;
      for (const attr of node.attributes) {
        if (/^on/i.test(attr.name) || /^\s*javascript:/i.test(attr.value) && /href|src|action/i.test(attr.name)) return false;
      }
    }
    return true;
  }

  // Only marked same-resource links and GET inputs participate. The
  // destination is always a new, authorized document with its own stream.
  let navigation = 0, searchTimer, loading;
  const managed = !!root.querySelector("[data-pulse-canonical]");

  function cancelNavigation() {
    ++navigation;
    clearTimeout(searchTimer);
    searchTimer = null;
    loading?.abort();
    loading = null;
  }

  function local(url) {
    return url.origin === location.origin && url.pathname === path && !url.hash &&
      !url.username && !url.password;
  }

  function compatible(doc, url) {
    const data = doc.body.dataset;
    const main = doc.getElementById("pulse");
    if (!local(url) || data.page !== path || data.protocol !== protocol || data.build !== build ||
        data.mount === mount || !/^(?:\d{1,20}-)?\d{1,20}-\d{1,20}$/.test(data.mount) ||
        main?.children.length !== keys.size || main.childNodes.length !== keys.size ||
        main.querySelector("[data-pulse-canonical]")?.dataset.pulseCanonical !== url.pathname + url.search) return false;
    const ids = new Set();
    for (const node of main.querySelectorAll("[id]")) {
      if (ids.has(node.id)) return false;
      ids.add(node.id);
    }
    for (const child of main.children) {
      if (!keys.has(child.id) || counter(child.dataset.revision) === null || !safe(child)) return false;
    }
    for (const form of main.querySelectorAll("form[method=post]")) {
      if (form.getAttribute("action") !== path + "/action" ||
          form.elements.namedItem("mount")?.value !== data.mount) return false;
    }
    return true;
  }

  async function navigate(url, mode) {
    if (!managed || !local(url) || hidden || retired) return;
    cancelNavigation();
    const turn = navigation;
    const controller = loading = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 8000);
    try {
      const response = await fetch(url, {cache: "no-store", signal: controller.signal});
      if (turn !== navigation) return;
      if ([401, 403].includes(response.status)) return retire(true);
      if (!response.ok || !response.headers.get("content-type")?.startsWith("text/html")) throw Error();
      const final = new URL(response.url);
      const doc = new DOMParser().parseFromString(await response.text(), "text/html");
      if (turn !== navigation) return;
      if (!compatible(doc, final)) throw Error();
      const focus = document.activeElement;
      const search = focus?.closest("form[data-pulse-search]");
      if (busy(root) && owner === doc.body.dataset.pulseOwner) throw Error();
      disconnect();
      if (!owner || doc.body.dataset.pulseOwner !== owner) drafts.clear();
      owner = page.dataset.pulseOwner = doc.body.dataset.pulseOwner || "";
      dismissed.clear();
      deferred.clear();
      composing.clear();
      mount = page.dataset.mount = doc.body.dataset.mount;
      root.replaceChildren(...doc.getElementById("pulse").children);
      for (const region of root.children) reconcile(region);
      if (mode === "push") history.pushState(null, "", final);
      else if (mode === "replace" || location.href !== final.href) history.replaceState(null, "", final);
      if (search) {
        const input = document.getElementById(focus.id);
        input?.focus({preventScroll: true});
        input?.setSelectionRange(focus.selectionStart, focus.selectionEnd, focus.selectionDirection);
      } else {
        root.querySelector("[data-pulse-canonical]")?.focus({preventScroll: true});
      }
      status.textContent = "Connecting…";
      connect();
    } catch {
      if (turn !== navigation) return;
      if (mode === "pop") return location.reload();
      const link = document.createElement("a");
      link.href = url;
      link.textContent = "Open requested page";
      status.replaceChildren("Navigation failed. ", link);
    } finally {
      clearTimeout(timeout);
      if (turn === navigation) loading = null;
    }
  }

  function clamp() {
    if (!managed || !attachment || loading || pending.size || searchTimer) return;
    const href = root.querySelector("[data-pulse-canonical]")?.dataset.pulseCanonical;
    if (href && href !== location.pathname + location.search) navigate(new URL(href, location.href), "replace");
  }

  function search(event) {
    const form = event.target.form;
    if (!managed || !attachment || !root.contains(form) || !form.matches("form[data-pulse-search][method=get]") ||
        form.target || form.getAttribute("action") !== path || event.target.type !== "text") return;
    cancelNavigation();
    if (event.isComposing || event.type === "compositionstart") return;
    searchTimer = setTimeout(() => {
      searchTimer = null;
      const url = new URL(form.action);
      url.search = new URLSearchParams(new FormData(form));
      navigate(url, "replace");
    }, 300);
  }

  for (const name of ["input", "compositionstart", "compositionend"]) root.addEventListener(name, search);
  root.addEventListener("submit", cancelNavigation);
  root.addEventListener("click", event => {
    const a = event.target.closest("a[data-pulse-nav]");
    if (!managed || !a || !attachment || event.defaultPrevented || event.button || event.metaKey ||
        event.ctrlKey || event.shiftKey || event.altKey || a.target || a.hasAttribute("download")) return;
    const url = new URL(a.href);
    if (!local(url)) return;
    event.preventDefault();
    navigate(url, "push");
  });
  if (managed) window.addEventListener("popstate", () => navigate(new URL(location.href), "pop"));

  function apply(frame) {
    const {target, html, revision} = frame;
    if (!keys.has(target) || !/^pulse-[0-9]+$/.test(target) || typeof html !== "string") return false;
    const matches = document.querySelectorAll("#" + target);
    const current = matches[0];
    if (matches.length !== 1 || current.parentNode !== root) return false;
    const before = counter(current.dataset.revision);
    const after = counter(revision);
    if (before === null || after === null) return false;
    const template = document.createElement("template");
    template.innerHTML = html.trim();
    const next = template.content.firstElementChild;
    if (template.content.childNodes.length !== 1 || next?.tagName !== "DIV" ||
        next.id !== target || next.dataset.revision !== revision ||
        !safe(next)) return false;
    if (after > before) {
      if (busy(current)) {
        if (new TextEncoder().encode(html).length > limits.rootBytes ||
            (!deferred.has(target) && deferred.size >= limits.roots)) {
          retire(false);
          return false;
        }
        const prior = deferred.get(target);
        if (!prior || counter(prior.revision) < after) deferred.set(target, frame);
        return true;
      }
      deferred.delete(target);
      replace(current, next);
    }
    return after >= before;
  }

  function connect() {
    if (retired || hidden) return;
    const epoch = ++generation;
    const seen = new Set();
    stream = new EventSource(path + "/events?mount=" + encodeURIComponent(mount));
    stream.onerror = () => { if (epoch === generation) recover(); };
    for (const kind of ["snapshot", "ready", "ack", "navigate", "access-lost", "resync"]) {
      stream.addEventListener(kind, event => {
        if (epoch !== generation) return;
        let f;
        try { f = JSON.parse(event.data); } catch { return recover(); }
        if (!f || f.mount !== mount) return;
        if (f.protocol !== protocol || f.build !== build) return retire(false);
        if (kind === "snapshot") {
          const prior = document.getElementById(f.target)?.dataset.revision;
          if (counter(prior) !== null && counter(f.revision) !== null && counter(f.revision) < counter(prior)) return;
          if (!apply(f)) return recover();
          seen.add(f.target);
          clamp();
        } else if (kind === "ready") {
          if (!f.attachment || !Array.isArray(f.regions) || seen.size !== keys.size ||
              f.regions.length !== keys.size || new Set(f.regions).size !== keys.size ||
              !f.regions.every(key => seen.has(key))) return recover();
          attachment = f.attachment;
          backoff = 250;
          restoring = false;
          root.inert = false;
          root.hidden = false;
          clamp();
          report();
        } else if (kind === "access-lost") {
          if (!f.html && !f.request && !f.destination) retire(true);
        } else if (kind === "resync") {
          if (f.mode === "fresh") retire(false);
          else if (f.mode === "resume") recover();
        } else {
          const cmd = pending.get(f.request);
          if (!cmd) return;
          if (kind === "navigate") {
            if (typeof f.destination === "string" && /^\/[a-zA-Z0-9_/-]+$/.test(f.destination) &&
                !f.destination.startsWith("//")) location.assign(f.destination);
          } else if (["204", "409", "422"].includes(f.outcome)) {
            cmd.ack = f.outcome;
            settle(cmd);
          }
        }
      });
    }
  }

  function finish(cmd) {
    clearTimeout(cmd.timer);
    pending.delete(cmd.id);
    document.getElementById(cmd.key)?.removeAttribute("aria-busy");
    report();
  }

  function settle(cmd) {
    if (!cmd.ack || !cmd.response) return;
    if (cmd.ack !== cmd.response) return recover();
    const draft = drafts.get(cmd.editor);
    if (cmd.response === "204" && draft?.seq === cmd.seq && draft?.request === cmd.id) {
      drafts.delete(cmd.editor);
      const form = document.getElementById(cmd.key);
      if (form && identity(form) === cmd.editor) {
        const region = form.closest("[data-revision]");
        // A snapshot can precede either signal. Expose its server defaults now.
        if (region.dataset.revision !== cmd.revision) latest(form);
        reconcile(region);
      }
    }
    finish(cmd);
    clamp();
  }

  document.addEventListener("submit", async event => {
    const form = event.target;
    if (event.defaultPrevented || !root.contains(form) || !/^pulse-\d+-f\d+$/.test(form.getAttribute("id"))) return;
    const waiting = deferred.has(form.closest("[data-revision]")?.id);
    if (retired || restoring || form.inert || (waiting && !form.querySelector("input[type=file]")) ||
        [...pending.values()].some(cmd => cmd.key === form.getAttribute("id"))) {
      event.preventDefault();
      return;
    }
    const button = event.submitter;
    const effective = name => button?.hasAttribute("form" + name) ?
      button.getAttribute("form" + name) : form.getAttribute(name);
    if (!attachment || effective("action") !== path + "/action" ||
        effective("method")?.toLowerCase() !== "post" ||
        (effective("enctype") || form.enctype) !== "application/x-www-form-urlencoded" ||
        effective("target") || button?.type === "image" || form.querySelector('input[type="file"]')) return;
    const pairs = new FormData(form, button || undefined);
    if (pairs.get("mount") !== mount || pairs.getAll("event").length !== 1) return;
    const cmd = {id: crypto.randomUUID(), key: form.getAttribute("id")};
    event.preventDefault();
    if (form.matches(editorSelector)) {
      const draft = drafts.get(identity(form)) || remember(form);
      if (!draft || draft.mount !== mount) return;
      cmd.editor = draft.key;
      cmd.seq = draft.seq;
      cmd.base = draft.base;
      cmd.revision = form.closest("[data-revision]").dataset.revision;
      draft.submitted = draft.seq;
      draft.request = cmd.id;
      if (draft.base != null) pairs.set("version", draft.base);
    }
    uncertain = false;
    pending.set(cmd.id, cmd);
    form.setAttribute("aria-busy", "true");
    cmd.timer = setTimeout(recover, 8000);
    report();
    try {
      const res = await fetch(path + "/action", {
        method: "POST", redirect: "error", body: new URLSearchParams(pairs),
        headers: {"Pulse-Live": "1", "Pulse-Request-Id": cmd.id, "Pulse-Attachment": attachment}
      });
      if (!pending.has(cmd.id)) return;
      if (managed && [401,403].includes(res.status)) return retire(true);
      if (res.status === 403 || res.status === 400 || res.status === 413 || res.status === 415) {
        finish(cmd);
        status.textContent = "Action rejected.";
      } else if (res.headers.get("Pulse-Request-Id") !== cmd.id || ![204, 409, 422].includes(res.status)) {
        recover();
      } else {
        cmd.response = String(res.status);
        settle(cmd);
      }
    } catch { if (pending.has(cmd.id)) recover(); }
  });

  window.addEventListener("beforeunload", event => {
    if (!drafts.size) return;
    event.preventDefault();
    event.returnValue = "";
  });
  window.addEventListener("pagehide", () => {
    hidden = true;
    if (managed) root.hidden = true;
    cancelNavigation();
    deferred.clear();
    composing.clear();
    disconnect();
  });
  window.addEventListener("pageshow", event => {
    if (event.persisted && !retired) {
      hidden = false;
      restoring = true;
      root.inert = true;
      recover();
    }
  });
  status.textContent = "Connecting…";
  if (protocol !== "1") retire(false);
  else connect();
})();
