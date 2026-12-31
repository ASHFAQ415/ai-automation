// FALTU Browser Bridge — MV3 background service worker.
// Talks to the companion over ws://127.0.0.1 and exposes allowlisted commands:
// scan, page_text, page_links, navigate, click_element, media, scroll, go_back,
// new_tab, switch_tab, and apply (set_text/select_option/set_checked/upload_file).
// Final submit, password, and reset controls are deterministically blocked in-DOM.

const BRIDGE_URL = "ws://127.0.0.1:8765";
let ws = null;
let cancelled = false;
let pingTimer = null;

function send(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj));
}

function connect() {
  if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return;
  try {
    ws = new WebSocket(BRIDGE_URL);
  } catch (e) {
    return;
  }
  ws.onopen = () => {
    send({ event: "hello", version: chrome.runtime.getManifest().version });
    clearInterval(pingTimer);
    pingTimer = setInterval(() => send({ event: "ping" }), 20000); // keeps the worker alive
  };
  ws.onmessage = async (e) => {
    let msg;
    try { msg = JSON.parse(e.data); } catch { return; }
    const reply = await handle(msg);
    if (msg.id !== undefined) send({ id: msg.id, ...reply });
  };
  ws.onclose = () => {
    clearInterval(pingTimer);
    ws = null;
    setTimeout(connect, 3000);
  };
  ws.onerror = () => { };
}

chrome.alarms.create("faltu-reconnect", { periodInMinutes: 0.5 });
chrome.alarms.onAlarm.addListener(connect);
chrome.runtime.onStartup.addListener(connect);
chrome.runtime.onInstalled.addListener(connect);
connect();

async function activeTab() {
  const tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
  const t = tabs[0];
  if (!t || !t.url || !/^https?:\/\//.test(t.url)) {
    throw new Error("No normal web page is active in Chrome.");
  }
  return t;
}

const tabInfo = (t) => ({ id: t.id, url: t.url, origin: new URL(t.url).origin, title: t.title });

async function handle(msg) {
  try {
    if (msg.cmd === "stop") { cancelled = true; return { ok: true }; }

    if (msg.cmd === "status") {
      const t = await activeTab();
      return { ok: true, data: { tab: tabInfo(t) } };
    }

    if (msg.cmd === "scan") {
      cancelled = false;
      const t = await activeTab();
      const [r] = await chrome.scripting.executeScript({ target: { tabId: t.id }, func: scanPage });
      return { ok: true, data: { tab: tabInfo(t), page: r.result } };
    }

    if (msg.cmd === "page_text") {
      const t = await activeTab();
      const scope = msg.scope ? String(msg.scope) : "";
      const maxChars = Math.min(Math.max(Number(msg.max_chars) || 8000, 200), 20000);
      const [r] = await chrome.scripting.executeScript({
        target: { tabId: t.id },
        func: extractPageText,
        args: [scope, maxChars],
      });
      return { ok: true, data: { tab: tabInfo(t), ...(r.result || { blocks: [], text: "" }) } };
    }

    if (msg.cmd === "page_links") {
      const t = await activeTab();
      const scope = msg.scope ? String(msg.scope) : "";
      const maxItems = Math.min(Math.max(Number(msg.max_items) || 80, 1), 200);
      const [r] = await chrome.scripting.executeScript({
        target: { tabId: t.id },
        func: extractPageLinks,
        args: [scope, maxItems],
      });
      return { ok: true, data: { tab: tabInfo(t), ...(r.result || { links: [] }) } };
    }

    if (msg.cmd === "navigate") {
      cancelled = false;
      const url = String(msg.url || "");
      if (!/^https?:\/\//i.test(url)) {
        throw new Error("Blocked non-http(s) URL navigation.");
      }
      const tabs = await chrome.tabs.query({ active: true, lastFocusedWindow: true });
      const t = tabs[0];
      if (!t || !t.url || !/^https?:\/\//.test(t.url)) {
        const nt = await chrome.tabs.create({ url, active: true });
        return { ok: true, data: { url, tab_id: nt.id } };
      }
      await chrome.tabs.update(t.id, { url });
      return { ok: true, data: { url, tab_id: t.id } };
    }

    if (msg.cmd === "go_back") {
      const t = await activeTab();
      await chrome.scripting.executeScript({ target: { tabId: t.id }, func: () => history.back() });
      return { ok: true, data: { tab_id: t.id } };
    }

    if (msg.cmd === "new_tab") {
      const url = msg.url ? String(msg.url) : "about:blank";
      if (url !== "about:blank" && !/^https?:\/\//i.test(url)) {
        throw new Error("Blocked non-http(s) URL for new tab.");
      }
      const t = await chrome.tabs.create({ url, active: true });
      return { ok: true, data: { tab_id: t.id, url: t.url || url } };
    }

    if (msg.cmd === "switch_tab") {
      const tabs = await chrome.tabs.query({ lastFocusedWindow: true });
      const idx = Number(msg.index);
      if (!Number.isInteger(idx) || idx < 0 || idx >= tabs.length) {
        throw new Error("Tab index out of range.");
      }
      await chrome.tabs.update(tabs[idx].id, { active: true });
      return { ok: true, data: { tab_id: tabs[idx].id, url: tabs[idx].url || "" } };
    }

    if (msg.cmd === "media") {
      const t = await activeTab();
      const [r] = await chrome.scripting.executeScript({
        target: { tabId: t.id }, func: applyMedia, args: [String(msg.op || "")],
      });
      return { ok: true, data: r.result || { ok: false, error: "no media element" } };
    }

    if (msg.cmd === "scroll") {
      const t = await activeTab();
      const dir = String(msg.direction || "down");
      const [r] = await chrome.scripting.executeScript({
        target: { tabId: t.id }, func: applyScroll, args: [dir],
      });
      return { ok: true, data: r.result || { ok: true } };
    }

    if (msg.cmd === "click_element") {
      const t = await activeTab();
      if (msg.tab_id != null && t.id !== msg.tab_id) {
        throw new Error("The active tab changed since the scan. Please scan again.");
      }
      if (msg.origin && (!t.url || new URL(t.url).origin !== msg.origin)) {
        throw new Error("The origin changed since the scan. Please scan again.");
      }
      const [r] = await chrome.scripting.executeScript({
        target: { tabId: t.id }, func: applyClick, args: [String(msg.fid || "")],
      });
      return { ok: true, data: r.result || { ok: false, error: "click failed" } };
    }

    if (msg.cmd === "apply") {
      cancelled = false;
      const t = await chrome.tabs.get(msg.tab_id);
      if (!t.url || new URL(t.url).origin !== msg.origin) {
        throw new Error("The tab changed since the scan. Please scan again.");
      }
      const results = [];
      for (const action of msg.actions || []) {
        if (cancelled) { results.push({ ok: false, error: "stopped by user" }); break; }
        const [r] = await chrome.scripting.executeScript({
          target: { tabId: t.id }, func: applyAction, args: [action],
        });
        results.push({ fid: action.fid, type: action.type, ...(r.result || { ok: false, error: "no result" }) });
      }
      return { ok: true, data: { results, stopped: cancelled } };
    }

    return { ok: false, error: "unknown command" };
  } catch (err) {
    return { ok: false, error: String((err && err.message) || err) };
  }
}

// ---------- injected into the page (must be self-contained) ----------

function scanPage() {
  const clip = (s, n = 200) => (s || "").replace(/\s+/g, " ").trim().slice(0, n);
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return cs.visibility !== "hidden" && cs.display !== "none" && (r.width > 0 || r.height > 0);
  };
  const labelOf = (el) => {
    const out = [];
    if (el.labels) for (const l of el.labels) out.push(l.innerText);
    const al = el.getAttribute("aria-label");
    if (al) out.push(al);
    const by = el.getAttribute("aria-labelledby");
    if (by) by.split(/\s+/).forEach((id) => { const n = document.getElementById(id); if (n) out.push(n.innerText); });
    if (!out.length) {
      const p = el.closest("fieldset, .form-group, .field, [class*=field], div");
      if (p) {
        const t = p.querySelector("label, legend, span, p");
        if (t && !t.contains(el)) out.push(t.innerText);
      }
    }
    return clip(out.join(" | "));
  };

  const used = new Set([...document.querySelectorAll("[data-faltu-id]")].map((e) => e.dataset.faltuId));
  let counter = used.size;
  const nextId = () => { let id; do { id = "f" + counter++; } while (used.has(id)); used.add(id); return id; };

  const SKIP = new Set(["hidden", "password", "submit", "button", "image", "reset"]);
  const fields = [];
  document.querySelectorAll("input, select, textarea").forEach((el) => {
    const type = (el.type || el.tagName).toLowerCase();
    if (SKIP.has(type)) return;
    if (!el.dataset.faltuId) el.dataset.faltuId = nextId();
    const f = {
      fid: el.dataset.faltuId,
      tag: el.tagName.toLowerCase(),
      type,
      name: clip(el.name, 80),
      dom_id: clip(el.id, 80),
      label: labelOf(el),
      placeholder: clip(el.placeholder, 80),
      required: el.required || el.getAttribute("aria-required") === "true",
      disabled: !!(el.disabled || el.readOnly),
      hidden: !visible(el),
      validation_message: clip(el.validationMessage, 160),
    };
    if (type === "checkbox" || type === "radio") { f.checked = el.checked; f.group = clip(el.name, 80); }
    else if (type === "file") { f.accept = el.accept || ""; f.multiple = el.multiple; }
    else if (el.tagName === "SELECT") {
      f.value = el.value;
      f.options = [...el.options].slice(0, 100).map((o) => ({ value: o.value, label: clip(o.label, 80), selected: o.selected }));
    } else { f.value = clip(el.value, 200); f.maxlength = el.maxLength > 0 ? el.maxLength : null; }
    fields.push(f);
  });

  const customWidgets = [...document.querySelectorAll('[role=combobox], [aria-haspopup=listbox]')]
    .filter(visible).slice(0, 30).map((el) => ({ label: clip(el.getAttribute("aria-label") || el.innerText, 80), unsupported: true }));

  const submitButtons = [...document.querySelectorAll('button[type=submit], input[type=submit], button:not([type])')]
    .filter(visible).slice(0, 10).map((b) => clip(b.innerText || b.value, 60));

  const errors = [...document.querySelectorAll('[role=alert], .error, .invalid-feedback, [class*=error]')]
    .filter(visible).map((e) => clip(e.innerText, 160)).filter(Boolean).slice(0, 20);

  const captcha = !!document.querySelector(
    'iframe[src*="recaptcha"], iframe[src*="hcaptcha"], iframe[src*="turnstile"], .g-recaptcha, .h-captcha, .cf-turnstile');

  const interactives = [];
  document.querySelectorAll('a[href], button, [role="button"], [role="link"], ytd-video-renderer a#video-title').forEach((el) => {
    if (!visible(el) || interactives.length >= 120) return;
    if (!el.dataset.faltuId) el.dataset.faltuId = nextId();
    const txt = clip(el.getAttribute("title") || el.innerText || el.getAttribute("aria-label") || "", 140);
    if (!txt) return;
    interactives.push({
      fid: el.dataset.faltuId,
      tag: el.tagName.toLowerCase(),
      role: clip(el.getAttribute("role") || el.tagName.toLowerCase(), 30),
      type: clip(el.getAttribute("type") || "", 30),
      text: txt,
      aria_label: clip(el.getAttribute("aria-label") || "", 140),
      href: el.tagName === "A" ? clip(el.getAttribute("href") || "", 200) : "",
    });
  });

  const vid = document.querySelector("video");
  const media = vid
    ? { found: true, paused: !!vid.paused, current_time: Math.round(vid.currentTime || 0), duration: Math.round(vid.duration || 0), title: clip(document.title, 120) }
    : { found: false, paused: true, current_time: 0, duration: 0, title: clip(document.title, 120) };

  return {
    url: location.href, title: clip(document.title, 120), fields, interactives, media, custom_widgets: customWidgets,
    submit_buttons: submitButtons, errors, captcha
  };
}

function extractPageText(scope, maxChars) {
  const clip = (s, n) => (s || "").replace(/\s+/g, " ").trim().slice(0, n);
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return cs.visibility !== "hidden" && cs.display !== "none" && (r.width > 0 || r.height > 0);
  };
  let root = document.body;
  if (scope) {
    try {
      const found = document.querySelector(scope);
      if (found) root = found;
    } catch {
      root = document.body;
    }
  }
  const blocks = [];
  let total = 0;
  const seen = new Set();
  const sel = "h1, h2, h3, h4, li, p, blockquote, article";
  for (const el of root.querySelectorAll(sel)) {
    if (total >= maxChars || blocks.length >= 200) break;
    if (!visible(el)) continue;
    const tag = el.tagName.toLowerCase();
    // Skip container articles if they wrap child headings/paragraphs already captured
    if (tag === "article" && el.querySelector("h1, h2, h3, p, li")) continue;
    const txt = clip(el.innerText || el.textContent || "", 500);
    if (!txt || txt.length < 3 || seen.has(txt)) continue;
    seen.add(txt);
    const kind = /^h[1-4]$/.test(tag) ? "heading" : tag === "li" ? "list_item" : "text";
    const a = el.querySelector("a[href]");
    const href = a && /^https?:\/\//i.test(a.href || "") ? clip(a.href, 300) : "";
    blocks.push(href ? { type: kind, text: txt, href } : { type: kind, text: txt });
    total += txt.length + 1;
  }
  const combined = blocks.map((b) => (b.href ? `${b.text} (${b.href})` : b.text)).join("\n").slice(0, maxChars);
  return {
    url: location.href,
    title: clip(document.title, 160),
    blocks,
    text: combined,
    truncated: total >= maxChars,
  };
}

function extractPageLinks(scope, maxItems) {
  const clip = (s, n) => (s || "").replace(/\s+/g, " ").trim().slice(0, n);
  const visible = (el) => {
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    return cs.visibility !== "hidden" && cs.display !== "none" && (r.width > 0 || r.height > 0);
  };
  let root = document.body;
  if (scope) {
    try {
      const found = document.querySelector(scope);
      if (found) root = found;
    } catch {
      root = document.body;
    }
  }
  const links = [];
  const seen = new Set();
  for (const el of root.querySelectorAll("a[href]")) {
    if (links.length >= maxItems) break;
    if (!visible(el)) continue;
    const href = clip(el.href || "", 350);
    if (!/^https?:\/\//i.test(href) || seen.has(href)) continue;
    const text = clip(el.innerText || el.getAttribute("aria-label") || el.getAttribute("title") || "", 160);
    if (!text) continue;
    seen.add(href);
    links.push({ text, href });
  }
  return { url: location.href, title: clip(document.title, 160), links };
}

function applyClick(fid) {
  const el = document.querySelector(`[data-faltu-id="${CSS.escape(String(fid))}"]`);
  if (!el) return { ok: false, error: "element not found" };
  if (el.disabled) return { ok: false, error: "element is disabled" };
  const tag = (el.tagName || "").toUpperCase();
  const type = (el.type || "").toLowerCase();
  if (["submit", "password", "reset", "hidden"].includes(type)) {
    return { ok: false, error: `blocked control type: ${type}` };
  }
  if (tag === "BUTTON" && !type && el.closest && el.closest("form")) {
    return { ok: false, error: "blocked implicit form submit button" };
  }
  const label = String(el.innerText || el.getAttribute("aria-label") || el.value || "").trim().toLowerCase();
  if (/\b(submit\s+application|submit\s+form|submit|finish\s+application|send\s+application|place\s+order|pay\s+now|confirm\s+order)\b/.test(label)) {
    return { ok: false, error: "blocked final submit/order action — must be clicked manually" };
  }
  const prev = el.style.outline;
  el.style.outline = "2px solid #22d3ee";
  el.scrollIntoView({ behavior: "smooth", block: "center" });
  setTimeout(() => { el.style.outline = prev; }, 700);
  el.click();
  return { ok: true, clicked: (el.innerText || el.getAttribute("aria-label") || "").slice(0, 80) };
}

function applyMedia(op) {
  const vid = document.querySelector("video");
  if (op === "next") {
    const nxt = document.querySelector(".ytp-next-button, [aria-label*='Next' i]");
    if (nxt) { nxt.click(); return { ok: true, op: "next" }; }
    return { ok: false, error: "No next button found." };
  }
  if (!vid) return { ok: false, error: "No video element found on this page." };
  if (op === "play") { vid.play().catch(() => { }); return { ok: !vid.paused, paused: !!vid.paused, op: "play" }; }
  if (op === "pause") { vid.pause(); return { ok: !!vid.paused, paused: !!vid.paused, op: "pause" }; }
  if (op === "fullscreen") { if (vid.requestFullscreen) vid.requestFullscreen().catch(() => { }); return { ok: true, op: "fullscreen" }; }
  return { ok: false, error: "Unknown media op: " + op };
}

function applyScroll(direction) {
  if (direction === "top") window.scrollTo({ top: 0, behavior: "smooth" });
  else if (direction === "bottom") window.scrollTo({ top: document.body.scrollHeight, behavior: "smooth" });
  else if (direction === "up") window.scrollBy({ top: -Math.round(window.innerHeight * 0.75), behavior: "smooth" });
  else window.scrollBy({ top: Math.round(window.innerHeight * 0.75), behavior: "smooth" });
  return { ok: true, scrollY: Math.round(window.scrollY) };
}

function applyAction(a) {
  const fire = (el, t) => el.dispatchEvent(new Event(t, { bubbles: true }));
  const el = document.querySelector(`[data-faltu-id="${CSS.escape(String(a.fid))}"]`);
  if (!el) return { ok: false, error: "field not found" };
  if (el.disabled || el.readOnly) return { ok: false, error: "field is disabled or read-only" };
  const type = (el.type || "").toLowerCase();
  if (["password", "hidden", "submit", "button", "image", "reset"].includes(type)) {
    return { ok: false, error: "blocked field type" };
  }
  const prev = el.style.outline;
  el.style.outline = "2px solid #22d3ee";
  setTimeout(() => { el.style.outline = prev; }, 700);

  switch (a.type) {
    case "set_text": {
      const isText = el instanceof HTMLInputElement || el instanceof HTMLTextAreaElement;
      if (!isText || ["checkbox", "radio", "file"].includes(type)) return { ok: false, error: "not a text field" };
      if (el.value && !a.overwrite) return { ok: false, skipped: true, error: "field already has a value" };
      const proto = el instanceof HTMLTextAreaElement ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
      el.focus();
      Object.getOwnPropertyDescriptor(proto, "value").set.call(el, String(a.value));
      fire(el, "input"); fire(el, "change"); el.blur();
      return { ok: el.value === String(a.value), error: el.value === String(a.value) ? undefined : "site changed or rejected the value" };
    }
    case "select_option": {
      if (!(el instanceof HTMLSelectElement)) return { ok: false, error: "not a dropdown" };
      const want = (a.label || "").trim().toLowerCase();
      const opt = [...el.options].find((o) => (a.value != null && o.value === a.value) || (want && o.label.trim().toLowerCase() === want));
      if (!opt) return { ok: false, error: "no matching option" };
      Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, "value").set.call(el, opt.value);
      fire(el, "input"); fire(el, "change");
      return { ok: el.value === opt.value };
    }
    case "set_checked": {
      if (type !== "checkbox" && type !== "radio") return { ok: false, error: "not a checkbox/radio" };
      if (type === "radio" && !a.checked) return { ok: false, error: "radios cannot be unchecked" };
      if (el.checked !== !!a.checked) el.click();
      return { ok: el.checked === !!a.checked };
    }
    case "upload_file": {
      if (type !== "file") return { ok: false, error: "not a file input" };
      const ext = "." + String(a.filename).split(".").pop().toLowerCase();
      if (el.accept) {
        const ok = el.accept.toLowerCase().split(",").map((s) => s.trim())
          .some((r) => r === ext || r === (a.mime || "").toLowerCase() || (r.endsWith("/*") && (a.mime || "").startsWith(r.slice(0, -1))));
        if (!ok) return { ok: false, error: "file type not accepted by this field (" + el.accept + ")" };
      }
      const bin = atob(a.b64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const dt = new DataTransfer();
      dt.items.add(new File([bytes], a.filename, { type: a.mime || "application/octet-stream" }));
      el.files = dt.files;
      fire(el, "input"); fire(el, "change");
      return { ok: el.files.length === 1 && el.files[0].name === a.filename };
    }
    default:
      return { ok: false, error: "action not allowed" };
  }
}
