(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const NAME = "Ashfaq";
  const DOTS = ["intelligence", "lead", "build", "sales", "ops", "github_dev", "investigator", "tester", "devops",
    "self_improving", "opencode", "planner", "researcher", "reviewer", "cleaner", "leadership", "office_hours",
    "design_critic", "deslop", "cso", "qa", "doc_engineer", "instagram", "web_design", "spatial",
    "reverse_engineer", "search", "growth", "grill", "find_skills", "architect", "unslop", "clip", "frontend", "career"];

  let bridge = null, panelOpen = false, activeDot = localStorage.getItem("dot") || "intelligence";
  let pending = 0, voiceOn = false, backend = { online: false, leads: null };
  let lastCompanion = null, lastBubbleKey = "";
  const waiting = {};

  // ---------------------------------------------------------------- bubble
  let bubbleTimer = 0;
  function say(text, ms) {
    const b = $("bubble"); b.textContent = text; b.hidden = false;
    clearTimeout(bubbleTimer); bubbleTimer = setTimeout(() => (b.hidden = true), ms || 6500);
  }
  $("bubble").onclick = (e) => { e.stopPropagation(); openPanel(); };

  // ---------------------------------------------------------------- panel
  function openPanel() {
    if (panelOpen) return; panelOpen = true;
    $("bubble").hidden = true;
    bridge && bridge.setPanel(true);
    const p = $("panel"); p.hidden = false; p.classList.remove("out"); p.classList.add("in");
    window.chibi.wave(1200);
    refreshToday(); buildChips(); setTimeout(() => $("input").focus(), 350);
    if (!$("log").children.length) {
      const intro = (lastCompanion && lastCompanion.chat_intro)
        ? lastCompanion.chat_intro
        : (greeting() + " What are we working on?");
      botMsg(intro, "faltu");
    }
  }
  function closePanel() {
    if (!panelOpen) return; panelOpen = false;
    const p = $("panel"); p.classList.remove("in"); p.classList.add("out");
    setTimeout(() => { p.hidden = true; bridge && bridge.setPanel(false); }, 230);
  }
  function greeting() {
    const h = new Date().getHours();
    return (h < 5 ? "Still up, " : h < 12 ? "Good morning, " : h < 17 ? "Good afternoon, " : "Good evening, ") + NAME + ".";
  }
  const stage = $("stage");
  let isDragging = false, startScreenX = 0, startScreenY = 0, totalMoved = 0;

  stage.addEventListener("mousedown", (e) => {
    if (e.button !== 0) return;
    isDragging = true;
    startScreenX = e.screenX;
    startScreenY = e.screenY;
    totalMoved = 0;
  });

  window.addEventListener("mousemove", (e) => {
    if (!isDragging) return;
    const dx = e.screenX - startScreenX;
    const dy = e.screenY - startScreenY;
    totalMoved += Math.abs(dx) + Math.abs(dy);
    startScreenX = e.screenX;
    startScreenY = e.screenY;
    if (bridge && bridge.dragWindow) {
      bridge.dragWindow(dx, dy);
    }
  });

  window.addEventListener("mouseup", (e) => {
    if (!isDragging) return;
    isDragging = false;
    if (totalMoved < 6) {
      panelOpen ? closePanel() : openPanel();
      window.chibi && window.chibi.hop();
    }
  });
  $("btnClose").onclick = closePanel;
  $("btnQuit").onclick = () => {
    closePanel(); say("See you at the next login!", 1800);
    window.chibi.onGone = () => bridge && bridge.quit();
    setTimeout(() => window.chibi.hopOut(), 700);
  };
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closePanel(); });

  document.querySelectorAll(".tab").forEach((t) => (t.onclick = () => {
    document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("on", x === t));
    document.querySelectorAll(".view").forEach((v) => v.classList.toggle("on", v.id === "view-" + t.dataset.tab));
    if (t.dataset.tab === "today" || t.dataset.tab === "gate") refreshToday();
    if (t.dataset.tab === "memory") { refreshMemory(); refreshProfile(); }
  }));

  // ---------------------------------------------------------------- chat
  function esc(s) { return s.replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c])); }
  function md(s) {
    const parts = s.split(/```/);
    return parts.map((p, i) => {
      if (i % 2) return "<pre><code>" + esc(p.replace(/^\w*\n/, "")) + "</code></pre>";
      return esc(p).replace(/`([^`]+)`/g, "<code>$1</code>").replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>").replace(/\n/g, "<br>");
    }).join("");
  }
  function addMsg(cls, html) {
    const d = document.createElement("div"); d.className = "msg " + cls; d.innerHTML = html;
    $("log").appendChild(d); $("log").scrollTop = $("log").scrollHeight; return d;
  }
  function botMsg(text, via, err) { return addMsg("bot" + (err ? " err" : ""), (via ? '<span class="via">' + esc(via) + "</span>" : "") + md(text)); }

  function send(text, dot) {
    text = (text || "").trim(); if (!text) return;
    let target = dot || activeDot;
    const m = text.match(/^\/(\w+)\s*(.*)$/s);       // "/qa run the tests" talks to the qa dot
    if (m && DOTS.indexOf(m[1]) >= 0) { target = m[1]; text = m[2] || "Start."; }
    else if (target === "intelligence" && /^(get\s+me\s+news|latest\s+news|news\s+on|search\s+for|search\s+the\s+web|look\s+up|find\s+news|current\s+updates?)\b/i.test(text)) {
      target = "search";
    }
    else if (target === "intelligence" && /^(find\s+(?:me\s+)?jobs?|jobs?\s+(?:on|at|in|for)|search\s+jobs?|tech\s+jobs?|remote\s+jobs?|wellfound|remoteok|job\s*openings?|career)\b/i.test(text)) {
      target = "career";
    }
    addMsg("me", md(text));
    const typing = addMsg("bot", '<span class="typing"><i></i><i></i><i></i></span>');
    const id = "r" + ++pending; waiting[id] = { typing, dot: target };
    $("send").disabled = true; window.chibi.think(true);
    if (bridge) bridge.chat(id, target, text);
    else onEvent({ type: "chat_reply", id, ok: false, text: "Not connected to the desktop host.", dot: target });
  }
  $("send").onclick = () => { const v = $("input").value; $("input").value = ""; autosize(); send(v); };
  $("input").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); $("send").click(); }
  });
  function autosize() { const t = $("input"); t.style.height = "auto"; t.style.height = Math.min(120, t.scrollHeight) + "px"; }
  $("input").addEventListener("input", autosize);

  function speak(text) {
    if (!voiceOn || !window.speechSynthesis) return;
    speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text.replace(/```[\s\S]*?```/g, " code block ").slice(0, 600));
    speechSynthesis.speak(u);
  }
  let eyesOn = false;
  if ($("btnEyes")) {
    $("btnEyes").style.opacity = "0.6";
    $("btnEyes").title = "Screen Eyes OFF — when ON, attaches: window title, clipboard (read-only), screenshot only if you ask";
    $("btnEyes").onclick = () => {
      eyesOn = !eyesOn;
      $("btnEyes").setAttribute("aria-pressed", String(eyesOn));
      $("btnEyes").style.opacity = eyesOn ? "1" : "0.6";
      if (bridge && bridge.setScreenEyes) bridge.setScreenEyes(eyesOn);
      if (eyesOn) {
        say("Eyes ON · Attaches: window title, read-only clipboard, screenshot only on screen questions (private windows blocked).", 5000);
        addMsg("bot", '<span class="via">eyes · what gets attached</span>• Active window title<br>• Read-only clipboard (text/image/files)<br>• Screenshot <em>only</em> when you mention screen/image/error<br>• <strong>Blocked:</strong> passwords, banking, incognito, .env');
      } else {
        say("Screen Eyes OFF (nothing attached).", 3000);
      }
    };
  }
  $("btnVoice").onclick = () => {
    voiceOn = !voiceOn; $("btnVoice").setAttribute("aria-pressed", voiceOn);
    if (!voiceOn && window.speechSynthesis) speechSynthesis.cancel();
  };

  function buildChips() {
    const h = new Date().getHours(), c = [];
    c.push(["📅 What to do now?", "planner"]);
    if (!backend.online) c.push(["How do I start the backend?", "intelligence"]);
    if (h < 12) c.push(["Plan my day", "planner"], ["Any new leads?", "lead"]);
    else if (h < 18) c.push(["What's in the build queue?", "build"], ["Run the tests", "tester"]);
    else c.push(["Summarize today's work", "ops"], ["What's still pending?", "intelligence"]);
    c.push(["/unslop", "unslop"], ["/cso", "cso"], ["🔍 Search", "search"], ["💼 Jobs", "career"], ["🎬 Video", "clip"]);
    $("chips").innerHTML = "";
    c.forEach(([label, dot]) => {
      const b = document.createElement("button"); b.className = "chip"; b.textContent = label;
      b.onclick = () => (label[0] === "/" ? setDot(dot) : send(label, dot)); $("chips").appendChild(b);
    });
  }

  // ---------------------------------------------------------------- dots
  function setDot(d) {
    activeDot = d; localStorage.setItem("dot", d); $("toDot").textContent = d;
    document.querySelectorAll(".dotbtn").forEach((b) => b.classList.toggle("on", b.dataset.d === d));
    document.querySelector('.tab[data-tab="chat"]').click(); $("input").focus();
  }
  DOTS.forEach((d) => {
    const b = document.createElement("button"); b.className = "dotbtn"; b.dataset.d = d; b.textContent = d.replace(/_/g, " ");
    b.onclick = () => setDot(d); $("dotGrid").appendChild(b);
  });
  $("toDot").textContent = activeDot;
  document.querySelector('.dotbtn[data-d="' + activeDot + '"]').classList.add("on");

  // ---------------------------------------------------------------- today
  function tickClock() {
    const n = new Date();
    $("clockTime").textContent = n.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
    $("clockDate").textContent = n.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" });
  }
  setInterval(tickClock, 15000); tickClock();
  function refreshToday() { if (bridge) bridge.today(); }
  setInterval(refreshToday, 60000);
  $("refresh").onclick = refreshToday;

  // ---------------------------------------------------------------- GATE schedule renderer
  function renderGateSchedule(gate) {
    const panel = $("gatePanel");
    const subLabel = $("gateSubLabel");
    const dayBadge = $("gateDayBadge");
    if (!panel || !gate) return;

    // Update header
    if (dayBadge) dayBadge.textContent = `Day ${gate.day_num}/72`;
    if (subLabel) subLabel.textContent = gate.subject || gate.day_type || "";

    const phaseColor = {
      phase1: "#00e5a0", phase2: "#ffb347", phase3: "#ff5e78",
      "pre-start": "#aaa", "post-exam": "#aaa"
    }[gate.phase] || "#00e5a0";

    const progressBar = `
      <div class="gate-progress-row">
        <div class="gate-progress-bar">
          <div class="gate-progress-fill" style="width:${gate.progress_pct}%;background:${phaseColor}"></div>
        </div>
        <span class="gate-progress-label">${gate.progress_pct}% · ${gate.days_left}d left</span>
      </div>`;

    const moodBanner = `<div class="gate-mood">${esc(gate.mood)}</div>`;

    const topicsHtml = gate.topics
      ? `<div class="gate-topics"><span class="gate-label">📚 Topics:</span> ${esc(gate.topics)}</div>`
      : "";

    // Time blocks
    const now = new Date();
    const nowMin = now.getHours() * 60 + now.getMinutes();
    const blocksHtml = (gate.blocks || []).map((b) => {
      let cls = "gate-block";
      if (b.status === "active") cls += " active";
      else if (b.status === "past") cls += " past";
      return `
        <div class="${cls}">
          <div class="gate-block-time">${esc(b.start)} – ${esc(b.end)}</div>
          <div class="gate-block-body">
            <div class="gate-block-label">${esc(b.label)}</div>
            <div class="gate-block-detail">${esc(b.detail)}</div>
          </div>
          ${b.status === "active" ? '<span class="gate-now-badge">NOW</span>' : ""}
        </div>`;
    }).join("");

    panel.innerHTML = `
      ${progressBar}
      ${moodBanner}
      ${topicsHtml}
      <div class="gate-blocks-title">📋 Today's Schedule <span class="gate-day-type">${esc(gate.day_type)}</span></div>
      <div class="gate-blocks">${blocksHtml || '<div class="gate-empty">Schedule not available</div>'}</div>
      <button class="gate-ask-btn" id="gateAskBtn">Ask GATE question →</button>
    `;

    const askBtn = $("gateAskBtn");
    if (askBtn) {
      askBtn.onclick = () => {
        document.querySelector('.tab[data-tab="chat"]').click();
        $("input").value = `/planner What should I study now for GATE 2027? Today is Day ${gate.day_num}, subject: ${gate.subject}`;
        $("input").focus();
      };
    }
  }

  function renderGateWarRoom(wr) {
    const panel = $("gateWarRoom");
    const badge = $("gateWarDayBadge");
    const sub = $("gateWarSubLabel");
    if (!panel || !wr) return;
    const sched = wr.schedule || {};
    const ov = wr.overall || {};
    if (badge) badge.textContent = `Day ${sched.day_num || "—"}/72`;
    if (sub) sub.textContent = `${wr.primary_paper || "CS"} • ${wr.kb_chunks || 0} KB chunks • ${sched.days_left ?? "—"}d left`;

    const acc = ov.accuracy_pct != null ? `${ov.accuracy_pct}%` : "N/A";
    const statsHtml = `
      <div class="gate-stats-grid">
        <div class="gate-stat"><span class="k">Mastered</span><span class="v">${ov.mastered_subjects ?? 0}/${ov.total_subjects ?? 11}</span></div>
        <div class="gate-stat"><span class="k">PYQs Solved</span><span class="v">${ov.pyqs_solved ?? 0}</span></div>
        <div class="gate-stat"><span class="k">Accuracy</span><span class="v">${acc}</span></div>
        <div class="gate-stat"><span class="k">Errors Logged</span><span class="v">${wr.errors_count ?? 0}</span></div>
        <div class="gate-stat"><span class="k">Revisions Due</span><span class="v">${wr.revisions_due ?? 0}</span></div>
        <div class="gate-stat"><span class="k">Mocks Taken</span><span class="v">${ov.mocks_taken ?? 0}</span></div>
      </div>`;

    const milestoneHtml = `<div class="gate-mood">🏁 <b>Next Milestone:</b> ${esc(wr.next_milestone || "GATE 2027 Exam")}</div>`;

    const digestItems = (wr.digest_lines || []).slice(0, 4).map((l) => `<li>${esc(l)}</li>`).join("");
    const digestHtml = `
      <div class="gate-topics">
        <span class="gate-label">📡 Official Digest (gate2027.iitm.ac.in):</span>
        <ul class="gate-digest-list">${digestItems || "<li>No official changes logged yet.</li>"}</ul>
      </div>`;

    const subjectsHtml = (wr.subjects || []).map((s) => {
      const st = s.status || "NOT STARTED";
      const cls = st === "MASTERED" ? "ok" : st === "WEAK" ? "warn" : st === "LEARNING" ? "learn" : "";
      return `
        <div class="gate-subj-row">
          <span class="gate-subj-name">${esc(s.name)}</span>
          <span class="gate-subj-pill ${cls}">${esc(st)}</span>
        </div>`;
    }).join("");

    panel.innerHTML = `
      ${statsHtml}
      ${milestoneHtml}
      ${digestHtml}
      <div class="gate-blocks-title">📚 Subject Mastery</div>
      <div class="gate-subj-list">${subjectsHtml || '<div class="gate-empty">No subjects loaded.</div>'}</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:4px">
        <button class="gate-ask-btn" id="gateDiagBtn">Start Diagnostic Round 1 →</button>
        <button class="gate-ask-btn" id="gateRefreshBtn">Refresh GATE ↻</button>
      </div>
    `;

    const diagBtn = $("gateDiagBtn");
    if (diagBtn) {
      diagBtn.onclick = () => {
        document.querySelector('.tab[data-tab="chat"]').click();
        send("Start GATE 2027 Diagnostic Round 1");
      };
    }
    const refBtn = $("gateRefreshBtn");
    if (refBtn) refBtn.onclick = () => refreshToday();
  }

  function renderToday(d) {
    backend = d.backend || backend;
    $("statusDot").className = "dot " + (backend.online ? "on" : "off");
    $("statusText").textContent = backend.online ? "backend online" : "backend offline";
    $("wx").textContent = d.weather ? d.weather.temp + "\u00b0C, " + d.weather.text + " in " + d.weather.city : "Weather unavailable";
    $("statusCard").innerHTML = backend.online
      ? "<div>Backend is running.</div>" + (backend.leads != null ? "<div>" + backend.leads + " leads on record.</div>" : "")
      : "<div>The backend isn't running. Start it with <code>run_system.bat</code>.</div>";
    $("news").innerHTML = (d.news || []).map((n) => "<li>" + esc(n) + "</li>").join("") || "<li>No headlines right now.</li>";

    // Render GATE schedule & War Room tab
    if (d.gate) renderGateSchedule(d.gate);
    if (d.gate_war_room) renderGateWarRoom(d.gate_war_room);

    // Friendly timestamped companion bubble
    if (d.companion) {
      lastCompanion = d.companion;
      if (!panelOpen && d.companion.active_key !== lastBubbleKey) {
        lastBubbleKey = d.companion.active_key;
        say(d.companion.bubble, 9000);
        if (window.chibi) {
          window.chibi.hop();
          window.chibi.wave(1400);
          window.chibi.talk(2600);
        }
      }
    }

    // Render Daily Job Feed
    const jobsEl = $("jobsList");
    if (jobsEl) {
      const jobs = d.jobs || [];
      if (!jobs.length) {
        jobsEl.innerHTML = '<div class="job-empty">No job openings loaded yet. Click Refresh Feed.</div>';
      } else {
        jobsEl.innerHTML = jobs.map((j) => {
          const tags = (j.tags || []).slice(0, 3).map((t) => '<span class="job-tag">' + esc(t) + '</span>').join("");
          const remoteBadge = j.remote ? '<span class="badge remote">Remote</span>' : '';
          const salary = j.salary ? '<span class="job-salary">' + esc(j.salary) + '</span>' : '';
          const url = j.url || 'https://wellfound.com/jobs';
          return `
            <div class="job-card" data-url="${esc(url)}">
              <div class="job-top">
                <div class="job-title-row">
                  <span class="job-title">${esc(j.title)}</span>
                  ${remoteBadge}
                </div>
                <div class="job-company">${esc(j.company)} <span class="job-src">• ${esc(j.source)}</span></div>
              </div>
              <div class="job-meta">
                ${salary}
                <span class="job-loc">${esc(j.location || 'Remote')}</span>
              </div>
              <div class="job-tags-row">
                <div class="job-tags">${tags}</div>
                <button class="job-apply" data-url="${esc(url)}">View Job ↗</button>
              </div>
            </div>
          `;
        }).join("");

        // Click handler to open job in default browser via python bridge
        jobsEl.querySelectorAll(".job-card, .job-apply").forEach((el) => {
          el.onclick = (e) => {
            e.stopPropagation();
            const targetUrl = el.dataset.url || el.closest(".job-card")?.dataset.url;
            if (targetUrl) {
              if (bridge && bridge.openUrl) {
                bridge.openUrl(targetUrl);
              } else {
                window.open(targetUrl, "_blank");
              }
            }
          };
        });
      }
    }

    const findBtn = $("findJobsBtn");
    if (findBtn) {
      findBtn.onclick = () => {
        document.querySelector('.tab[data-tab="chat"]').click();
        setDot("career");
        send("Find top remote AI, Python, and Fullstack jobs on Wellfound and RemoteOK", "career");
      };
    }

    buildChips();
  }

  // ---------------------------------------------------------------- bridge events
  function onEvent(e) {
    if (e.type === "boot") {
      const go = () => {
        if (window.chibi && !window.chibi.isLoaded()) return setTimeout(go, 150);
        if (window.chibi) {
          window.chibi.onLanded = () => {
            say(greeting() + " Checking your GATE schedule… ✨", 4000);
            bridge && bridge.today();
          };
          window.chibi.hopIn();
        }
      };
      if (window.chibi && window.chibi.isVisible()) { window.chibi.hop(); return; }
      setTimeout(go, e.delay || 0);
    } else if (e.type === "screen_hey") {
      if (!panelOpen) say(e.text, 5000);
    } else if (e.type === "open_panel_hotkey") {
      if (!panelOpen && window.chibi && window.chibi.openPanel) window.chibi.openPanel();
    } else if (e.type === "hotkey_error") {
      botMsg(e.text, "hotkey", true);
    } else if (e.type === "context_badges") {
      if (e.badges && e.badges.length) {
        addMsg("bot", '<span class="via">' + esc(e.badges.join(" · ")) + "</span>");
      }
    } else if (e.type === "gp_approval_request") {
      if (!panelOpen) openPanel();
      const card = document.createElement("div");
      card.className = "msg bot gp-approval-card";

      const hdr = document.createElement("span");
      hdr.className = "via";
      hdr.textContent = "computer_use · approval required (expires in " + (e.timeout_s || 120) + "s)";
      card.appendChild(hdr);

      const meta = document.createElement("div");
      meta.style.cssText = "font-size:12px;margin-top:4px;font-weight:600;word-break:break-word;";
      meta.textContent = "Tool: " + String(e.tool || "") + "  →  Destination: " + String(e.destination || "");
      card.appendChild(meta);

      const pre = document.createElement("pre");
      pre.style.cssText = "margin-top:6px;max-height:180px;overflow:auto;white-space:pre-wrap;word-break:break-word;background:rgba(15,23,42,0.75);border:1px solid #334155;border-radius:6px;padding:6px;font-size:11px;color:#e2e8f0;";
      pre.textContent = String(e.preview || "");
      card.appendChild(pre);

      const row = document.createElement("div");
      row.style.cssText = "display:flex;gap:8px;margin-top:8px;";
      const approveBtn = document.createElement("button");
      approveBtn.type = "button";
      approveBtn.className = "gp-approve";
      approveBtn.style.cssText = "padding:4px 10px;border-radius:6px;border:none;background:#22c55e;color:#08120c;font-weight:600;cursor:pointer;";
      approveBtn.textContent = "Approve";

      const denyBtn = document.createElement("button");
      denyBtn.type = "button";
      denyBtn.className = "gp-deny";
      denyBtn.style.cssText = "padding:4px 10px;border-radius:6px;border:1px solid #475569;background:transparent;color:#cbd5e1;cursor:pointer;";
      denyBtn.textContent = "Deny";

      const decide = (ok) => {
        approveBtn.disabled = true;
        denyBtn.disabled = true;
        if (bridge && bridge.approveGeneralAction) bridge.approveGeneralAction(e.approval_id, ok);
      };
      approveBtn.onclick = () => decide(true);
      denyBtn.onclick = () => decide(false);
      row.appendChild(approveBtn);
      row.appendChild(denyBtn);
      card.appendChild(row);

      $("messages").appendChild(card);
      $("messages").scrollTop = $("messages").scrollHeight;
    } else if (e.type === "cu_approval_request") {
      if (!panelOpen) openPanel();
      const w = waiting[e.id];
      if (w) { w.typing.remove(); delete waiting[e.id]; }
      if (!Object.keys(waiting).length) { $("send").disabled = false; window.chibi.think(false); }

      const card = document.createElement("div");
      card.className = "msg bot cu-approval-card";

      const hdr = document.createElement("span");
      hdr.className = "via";
      hdr.textContent = "computer_use · approval required";
      card.appendChild(hdr);

      const desc = document.createElement("div");
      desc.style.cssText = "font-size:12px;margin-top:4px;white-space:pre-wrap;word-break:break-word;";
      const summaryEl = document.createElement("strong");
      summaryEl.textContent = String(e.summary || "Run action");
      desc.appendChild(summaryEl);
      desc.appendChild(document.createTextNode(" ("));
      const actEl = document.createElement("code");
      actEl.textContent = String(e.action_type || "");
      desc.appendChild(actEl);
      desc.appendChild(document.createTextNode(" → "));
      const appEl = document.createElement("code");
      appEl.textContent = String(e.target_app || "");
      desc.appendChild(appEl);
      desc.appendChild(document.createTextNode(")"));
      card.appendChild(desc);

      const row = document.createElement("div");
      row.className = "cu-actions";
      row.style.cssText = "display:flex;gap:8px;margin-top:8px;";

      const approveBtn = document.createElement("button");
      approveBtn.type = "button";
      approveBtn.className = "cu-approve";
      approveBtn.style.cssText = "padding:4px 10px;border-radius:6px;border:none;background:#22c55e;color:#08120c;font-weight:600;cursor:pointer;";
      approveBtn.textContent = "Approve & Run";

      const cancelBtn = document.createElement("button");
      cancelBtn.type = "button";
      cancelBtn.className = "cu-cancel";
      cancelBtn.style.cssText = "padding:4px 10px;border-radius:6px;border:1px solid #475569;background:transparent;color:#cbd5e1;cursor:pointer;";
      cancelBtn.textContent = "Cancel";

      row.appendChild(approveBtn);
      row.appendChild(cancelBtn);
      card.appendChild(row);

      const handleDecision = (ok) => {
        approveBtn.disabled = true; cancelBtn.disabled = true;
        const typing = document.createElement("div");
        typing.className = "msg bot";
        const dots = document.createElement("span");
        dots.className = "typing";
        for (let i = 0; i < 3; i++) dots.appendChild(document.createElement("i"));
        typing.appendChild(dots);
        $("messages").appendChild(typing);
        $("messages").scrollTop = $("messages").scrollHeight;
        waiting[e.id] = { typing, dot: "computer_use" };
        $("send").disabled = true; window.chibi.think(true);
        if (bridge && bridge.approveCuAction) bridge.approveCuAction(e.id, ok);
      };
      approveBtn.onclick = () => handleDecision(true);
      cancelBtn.onclick = () => handleDecision(false);

      $("messages").appendChild(card);
      $("messages").scrollTop = $("messages").scrollHeight;
    } else if (e.type === "chat_reply") {
      const w = waiting[e.id]; if (!w) return; delete waiting[e.id];
      w.typing.remove();
      botMsg(e.text, e.dot, !e.ok);
      if (!Object.keys(waiting).length) { $("send").disabled = false; window.chibi.think(false); }
      window.chibi.talk(Math.min(6000, 700 + e.text.length * 25));
      if (e.ok) speak(e.text);
      if (bridge && /Diagnostic Round 1 — Graded|GATE 2027 Status/i.test(e.text)) bridge.today();
      if (!panelOpen) say(e.text.slice(0, 90), 4000);
    } else if (e.type === "bridge_status") {
      const bb = $("bridgeBadge");
      if (bb) {
        bb.textContent = e.connected ? "Chrome ✓" : "not linked";
        bb.classList.toggle("on", !!e.connected);
        bb.classList.toggle("off", !e.connected);
      }
    } else if (e.type === "form_status") {
      const fStatus = $("floatCmdStatus"), fDot = $("floatStatusDot");
      if (fStatus) fStatus.textContent = e.text || "";
      if (fDot) fDot.classList.toggle("busy", !!e.busy);
      if (!panelOpen && e.text) say(e.text, 3500);
    } else if (e.type === "form_error") {
      const box = $("errorFloat"), body = $("floatErrBody");
      if (box && body) {
        if (bridge && bridge.setFloatOpen) bridge.setFloatOpen(true);
        body.innerHTML =
          "<strong>" + esc(e.label || "Error") + "</strong><br>"
          + esc(e.explanation || "") + "<br>"
          + '<em style="color:#93c5fd">Fix:</em> ' + esc(e.suggested_fix || "");
        box.hidden = false;
      }
    } else if (e.type === "form_review") {
      renderReviewModal(e.summary || {});
    } else if (e.type === "today") {
      renderToday(e);
    }
  }

  function renderReviewModal(sum) {
    const modal = $("reviewModal"), body = $("reviewBody");
    if (!modal || !body) return;
    if (!panelOpen) openPanel();
    body.innerHTML = "";
    (sum.entries || []).forEach((ent) => {
      const row = document.createElement("div");
      row.className = "review-row";
      row.innerHTML =
        '<span class="lbl"><span class="rdot ' + esc(ent.status || "grey") + '"></span>' + esc(ent.label || "") + "</span>"
        + '<span class="val" title="' + esc(ent.value || ent.note || "") + '">' + esc(ent.value || ent.note || "—") + "</span>";
      body.appendChild(row);
    });
    modal.hidden = false;
  }

  // Hover-triggered Floating AI Command Assistant on existing Chibi #stage
  (function initFloatingAssistant() {
    const stage = $("stage"), fc = $("floatingCmd"), fInput = $("floatCmdInput");
    if (!stage || !fc) return;
    let hideTimer = null;
    const showCmd = () => {
      clearTimeout(hideTimer);
      if (panelOpen) return;
      if (bridge && bridge.setFloatOpen) bridge.setFloatOpen(true);
      fc.hidden = false;
    };
    const hideCmd = () => {
      fc.hidden = true;
      if (!panelOpen && $("errorFloat").hidden && $("reviewModal").hidden && bridge && bridge.setFloatOpen) {
        bridge.setFloatOpen(false);
      }
    };
    const scheduleHide = () => {
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => {
        if (document.activeElement !== fInput) hideCmd();
      }, 280);
    };
    stage.addEventListener("mouseenter", showCmd);
    stage.addEventListener("mouseleave", scheduleHide);
    fc.addEventListener("mouseenter", () => clearTimeout(hideTimer));
    fc.addEventListener("mouseleave", scheduleHide);
    if ($("floatCmdClose")) $("floatCmdClose").onclick = hideCmd;
    document.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        hideCmd();
        if ($("reviewModal")) $("reviewModal").hidden = true;
        if ($("errorFloat")) $("errorFloat").hidden = true;
      }
    });
    document.addEventListener("click", (ev) => {
      if (!fc.hidden && !fc.contains(ev.target) && !stage.contains(ev.target)) {
        hideCmd();
      }
    });
    const runFloatCmd = (raw) => {
      const cmd = (raw || (fInput ? fInput.value : "")).trim();
      if (!cmd) return;
      if (fInput) fInput.value = "";
      if (bridge && bridge.formCommand) bridge.formCommand(cmd);
      else send(cmd, "intelligence");
    };
    if ($("floatCmdRun")) $("floatCmdRun").onclick = () => runFloatCmd();
    if ($("floatCmdStop")) $("floatCmdStop").onclick = () => {
      if (bridge && bridge.stopCuJob) bridge.stopCuJob();
      if ($("floatCmdStatus")) $("floatCmdStatus").textContent = "Stopping current task…";
    };
    if (fInput) fInput.addEventListener("keydown", (ev) => { if (ev.key === "Enter") runFloatCmd(); });
    fc.querySelectorAll(".fc-pill").forEach((b) => {
      b.onclick = () => runFloatCmd(b.getAttribute("data-fc"));
    });
    if ($("errDismiss")) $("errDismiss").onclick = () => { $("errorFloat").hidden = true; };
    if ($("errExplain")) $("errExplain").onclick = () => { $("errorFloat").hidden = true; openPanel(); send("explain why this form cannot be submitted", "intelligence"); };
    if ($("errResolve")) $("errResolve").onclick = () => { $("errorFloat").hidden = true; runFloatCmd("fix validation errors"); };
    if ($("reviewClose")) $("reviewClose").onclick = () => { $("reviewModal").hidden = true; };
    if ($("reviewCloseX")) $("reviewCloseX").onclick = () => { $("reviewModal").hidden = true; };
    if ($("reviewRecheck")) $("reviewRecheck").onclick = () => runFloatCmd("check my form information");
    if ($("reviewEdit")) $("reviewEdit").onclick = () => { $("reviewModal").hidden = true; openPanel(); };
  })();

  // ---------------------------------------------------------------- memory UI (plain text only)
  function renderMemory(entries) {
    const list = $("memList");
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    if (!entries || !entries.length) {
      const empty = document.createElement("div");
      empty.className = "hint";
      empty.textContent = "No memory entries yet.";
      list.appendChild(empty);
      return;
    }
    entries.forEach((item) => {
      const card = document.createElement("div");
      card.style.cssText = "border:1px solid rgba(148,163,184,0.22);border-radius:8px;padding:8px;background:rgba(15,23,42,0.55);";

      const head = document.createElement("div");
      head.style.cssText = "display:flex;justify-content:space-between;gap:8px;font-size:11px;color:#94a3b8;margin-bottom:4px;";
      const keyEl = document.createElement("strong");
      keyEl.style.color = "#e2e8f0";
      keyEl.textContent = "[" + String(item.kind || "") + "] " + String(item.key || "");
      head.appendChild(keyEl);
      card.appendChild(head);

      const row = document.createElement("div");
      row.style.cssText = "display:flex;gap:6px;align-items:center;";
      const valInput = document.createElement("input");
      valInput.type = "text";
      valInput.value = String(item.value || "");
      valInput.style.cssText = "flex:1;min-width:0;font-size:11px;";

      const saveBtn = document.createElement("button");
      saveBtn.type = "button";
      saveBtn.className = "pill-btn";
      saveBtn.textContent = "Update";
      saveBtn.onclick = () => {
        if (!bridge || !bridge.updateMemory) return;
        bridge.updateMemory(String(item.id || ""), valInput.value, (raw) => {
          const res = JSON.parse(raw || "{}");
          if ($("memStatus")) $("memStatus").textContent = res.ok ? "Updated." : String(res.error || "Update failed.");
          if (res.ok) refreshMemory();
        });
      };

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "pill-btn";
      delBtn.textContent = "Delete";
      delBtn.onclick = () => {
        if (!bridge || !bridge.deleteMemory) return;
        bridge.deleteMemory(String(item.id || ""), (raw) => {
          const res = JSON.parse(raw || "{}");
          if ($("memStatus")) $("memStatus").textContent = res.ok ? "Deleted." : "Entry not found.";
          refreshMemory();
        });
      };

      row.appendChild(valInput);
      row.appendChild(saveBtn);
      row.appendChild(delBtn);
      card.appendChild(row);
      list.appendChild(card);
    });
  }

  function refreshMemory() {
    if (!bridge || !bridge.listMemory) return;
    bridge.listMemory("", (raw) => {
      try { renderMemory(JSON.parse(raw || "[]")); }
      catch (_err) { if ($("memStatus")) $("memStatus").textContent = "Failed to load memory."; }
    });
  }

  if ($("memRefresh")) $("memRefresh").onclick = refreshMemory;
  if ($("memSave")) $("memSave").onclick = () => {
    const k = ($("memKey") ? $("memKey").value : "").trim();
    const v = ($("memVal") ? $("memVal").value : "");
    if (!k) { if ($("memStatus")) $("memStatus").textContent = "Enter a preference key."; return; }
    if (!bridge || !bridge.savePreference) return;
    bridge.savePreference(k, v, (raw) => {
      const res = JSON.parse(raw || "{}");
      if ($("memStatus")) $("memStatus").textContent = res.ok ? "Saved." : String(res.error || "Rejected.");
      if (res.ok) {
        if ($("memKey")) $("memKey").value = "";
        if ($("memVal")) $("memVal").value = "";
        refreshMemory();
      }
    });
  };
  // end memory UI

  // ---------------------------------------------------------------- profile UI (plain text only)
  function renderProfile(profile) {
    const list = $("profList");
    if (!list) return;
    while (list.firstChild) list.removeChild(list.firstChild);
    const fields = (profile && profile.fields) || {};
    const keys = Object.keys(fields).sort();
    if (!keys.length) {
      const empty = document.createElement("div");
      empty.className = "hint";
      empty.textContent = "No profile fields saved yet.";
      list.appendChild(empty);
      return;
    }
    keys.forEach((k) => {
      const entry = fields[k] || {};
      const card = document.createElement("div");
      card.style.cssText = "border:1px solid rgba(148,163,184,0.22);border-radius:8px;padding:6px 8px;background:rgba(15,23,42,0.55);";
      const lbl = document.createElement("div");
      lbl.style.cssText = "font-size:11px;color:#94a3b8;margin-bottom:3px;";
      lbl.textContent = String(k) + " · " + String(entry.origin || "missing");
      const val = document.createElement("div");
      val.style.cssText = "font-size:12px;color:#e2e8f0;word-break:break-word;";
      val.textContent = String(entry.value || "(missing)");
      card.appendChild(lbl);
      card.appendChild(val);
      list.appendChild(card);
    });
    if (profile && profile.primary_resume) {
      const resRow = document.createElement("div");
      resRow.className = "hint";
      resRow.textContent = "Primary resume: " + String(profile.primary_resume).split(/[\\/]/).pop();
      list.appendChild(resRow);
    }
  }

  function refreshProfile() {
    if (!bridge || !bridge.getProfile) return;
    bridge.getProfile((raw) => {
      try { renderProfile(JSON.parse(raw || "{}")); }
      catch (_err) { if ($("profStatus")) $("profStatus").textContent = "Failed to load profile."; }
    });
  }

  if ($("profSave")) $("profSave").onclick = () => {
    const k = ($("profKey") ? $("profKey").value : "").trim();
    const v = ($("profVal") ? $("profVal").value : "");
    if (!k) { if ($("profStatus")) $("profStatus").textContent = "Enter a profile field name."; return; }
    if (!bridge || !bridge.updateProfileField) return;
    bridge.updateProfileField(k, v, (raw) => {
      const res = JSON.parse(raw || "{}");
      if ($("profStatus")) $("profStatus").textContent = res.ok ? "Saved." : String(res.error || "Failed.");
      if (res.ok) {
        if ($("profKey")) $("profKey").value = "";
        if ($("profVal")) $("profVal").value = "";
        renderProfile(res.profile);
      }
    });
  };
  // end profile UI

  if (window.chibi) {
    window.chibi.onLanded = () => {
      say(greeting() + " Checking your GATE schedule… ✨", 4000);
      if (bridge) bridge.today();
    };
  }

  function connectWebChannel() {
    if (typeof QWebChannel !== "undefined" && typeof qt !== "undefined" && qt.webChannelTransport) {
      new QWebChannel(qt.webChannelTransport, (ch) => {
        bridge = ch.objects.bridge;
        bridge.event.connect((s) => onEvent(JSON.parse(s)));
        bridge.ready();
      });
    } else {
      setTimeout(connectWebChannel, 150);
    }
  }
  connectWebChannel();
})();
