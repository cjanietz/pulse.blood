// Pulse protocol 1. The server owns the page model and every region's HTML.
(() => {
  "use strict";
  const page = document.body;
  const root = document.getElementById("pulse");
  const status = document.getElementById("connection");
  if (!root || !status || page.dataset.pulseStarted || !window.EventSource ||
      !window.fetch || !window.BigInt || !window.FormData || !window.SubmitEvent ||
      !window.crypto?.randomUUID || !window.AbortController) return;
  const {protocol, build, mount, page: path} = page.dataset;
  if (!mount || !build || !path || !/^\/(?!\/)/.test(path) || path.includes("\\")) return;
  page.dataset.pulseStarted = "1";
  const keys = new Set([...root.children].map(node => node.id));
  const pending = new Map();
  let stream, timer, attachment, generation = 0, backoff = 250;
  let retired = false, hidden = false, restoring = false, uncertain = false;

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
    retired = true;
    disconnect();
    if (denied) root.replaceChildren();
    root.inert = true;
    const link = document.createElement("a");
    link.href = path;
    link.textContent = "Open a fresh page";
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
    }, backoff);
    backoff = Math.min(backoff * 2, 5000);
  }

  function counter(value) {
    if (typeof value !== "string" || !/^(0|[1-9][0-9]{0,19})$/.test(value)) return null;
    const n = BigInt(value);
    return n <= BigInt("18446744073709551615") ? n : null;
  }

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
        next.querySelector("[data-revision],script,iframe,object,embed,base,meta,link,template")) return false;
    for (const node of [next, ...next.querySelectorAll("*")]) {
      if (node !== next && keys.has(node.id)) return false;
      for (const attr of node.attributes) {
        if (/^on/i.test(attr.name) || /^\s*javascript:/i.test(attr.value) && /href|src|action/i.test(attr.name)) return false;
      }
    }
    if (after > before) {
      const focused = current.contains(document.activeElement);
      const id = document.activeElement?.id;
      current.replaceWith(next);
      if (focused) {
        const same = id && document.getElementById(id);
        (same && next.contains(same) ? same : next.querySelector("button,input:not([type=hidden])") || status)
          .focus({preventScroll: true});
      }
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
        } else if (kind === "ready") {
          if (!f.attachment || !Array.isArray(f.regions) || seen.size !== keys.size ||
              f.regions.length !== keys.size || new Set(f.regions).size !== keys.size ||
              !f.regions.every(key => seen.has(key))) return recover();
          attachment = f.attachment;
          backoff = 250;
          restoring = false;
          root.inert = false;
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
    finish(cmd);
  }

  document.addEventListener("submit", async event => {
    const form = event.target;
    if (event.defaultPrevented || !root.contains(form) || !/^pulse-\d+-f\d+$/.test(form.id)) return;
    if (retired || restoring || [...pending.values()].some(cmd => cmd.key === form.id)) {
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
    const cmd = {id: crypto.randomUUID(), key: form.id};
    event.preventDefault();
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

  window.addEventListener("pagehide", () => { hidden = true; disconnect(); });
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
