# FALTU Frontend Migration Plan (Phase 1 Audit)

**Target Stack:** Vite + React 18 + TypeScript (strict) + React Router + Tailwind CSS v4 (`@tailwindcss/vite`) + Three.js (wrapped via `useRef` + `useEffect`)  
**Status:** Phase 1 Audit Complete — **Awaiting Approval Before Phase 2**

---

## 1. Executive Summary & Scope Inventory

All in-scope files were audited directly:
1. [`index.html`](file:///d:/New%20folder%20(3)/ai%20automation/index.html) (2,685 lines) — Public portfolio + FALTU modal (intake, chat, direct call). *Note: Line 1 contains a stray typo `vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv` before `<!DOCTYPE html>`.*
2. [`frontend/command_center.html`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/command_center.html) (973 lines) — FALTU Operations & Deal Console (currently served at `/brain` by FastAPI).
3. [`frontend/index.html`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/index.html) (375 lines) + [`frontend/app.js`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/app.js) (1,029 lines) + [`frontend/styles.css`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/styles.css) (1,690 lines) — FALTU Simulator, Deal Pipeline, Deliverables, and Design Studio (currently served at `/` by FastAPI `StaticFiles`).
4. [`frontend/brain_hub.html`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/brain_hub.html) (1,638 lines) — FALTU Control Nexus (Executive Command Terminal, 6 HUD subagent cards, Specialist Cluster Registry, Direct Lead Intake, Deliverables, Live WS stream).
5. [`frontend/orbital_3d_graph.html`](file:///d:/New%20folder%20(3)/ai%20automation/frontend/orbital_3d_graph.html) (1,383 lines) — Three.js 3D Cybernetic Orbital Swarm Cockpit (currently served at `/orbital` and `/3d` by FastAPI).
6. [`api/contact.js`](file:///d:/New%20folder%20(3)/ai%20automation/api/contact.js) (284 lines) — Vercel serverless handler (stays untouched at `/api/contact`).
7. [`vercel.json`](file:///d:/New%20folder%20(3)/ai%20automation/vercel.json) (15 lines), [`package.json`](file:///d:/New%20folder%20(3)/ai%20automation/package.json) (10 lines), [`.vercelignore`](file:///d:/New%20folder%20(3)/ai%20automation/.vercelignore) (15 lines).

---

## 2. Per-Page Technical Audit

### Page 1: `/index.html` (Public Portfolio + FALTU Modal)

- **How Currently Served:** Root static page on Vercel (`package.json:7` `npx serve .` / `vercel.json:3` `cleanUrls: true`). Not served by FastAPI (`backend/main.py:303-305` mounts `frontend/`).
- **Sections / Components:**
  - Navbar (`#navbar`) with scroll state (`index.html:2446-2447`) and sticky bottom CTA (`#sticky-cta`).
  - Hero with grid (`#heroGrid`), two glowing orbs (`#heroOrb1`, `#heroOrb2`), typewriter headline (`#typewriter`, `index.html:2439-2443`), and primary CTAs opening the FALTU modal.
  - Interactive SVG Workflow Tabs (`WFS` array, 3 tabs: Lead Qualification Flow, WhatsApp Bot Flow, CV Monitoring Flow, `index.html:2450-2490`).
  - 4-Step How-It-Works, Services Grid, Projects 2-Column Grid, Testimonials, Pricing, CTA Section, Footer (note placeholder links on `index.html:2258, 2263`: `your-github`, `your-linkedin`).
  - FALTU Modal (`#hermes-modal`, `index.html:2493-2681`) with 3 tabs (`intake`, `chat`, `call`), backdrop click close, and `Escape` key handler.
- **Global State, Timers & Event Listeners:**
  - Globals: `TW`, `tl`, `tc`, `td` (typewriter, `index.html:2439-2440`); `activeTab`, `cycleTimer` (workflow auto-cycle, `index.html:2456`); `hermesChatMessages` (chat history array, `index.html:2495`).
  - Timers: `setTimeout(typewrite, ...)` (`index.html:2442`), `setInterval` 3600ms auto-cycle (`index.html:2489`), `setTimeout` 9000ms cycle resume (`index.html:2490`), `setTimeout` status text updates at 1200ms/2600ms (`index.html:2564-2565`).
  - Listeners: `document.mousemove` parallax (`index.html:2445`), `window.scroll` (`index.html:2447`), `IntersectionObserver` `.reveal` (`index.html:2448-2449`), `window.load` (`index.html:2490`), `window.resize` (`index.html:2490`), `document.keydown` Escape (`index.html:2518-2520`).
- **`fetch()` Calls:**
  1. `POST /api/contact` (`index.html:2567-2571`) — Lead intake. Payload: `{ type: 'lead', name, phone, email, requirement, budget, timeline }`. Auth: none. Response: `{ success, message, ai_evaluation: { score, temperature, summary, suggested_stack, recommended_action }, whatsapp_url }` (`api/contact.js:273-278`). Fallback on error: direct WhatsApp + `tel:` links (`index.html:2605-2621`).
  2. `POST /api/contact` (`index.html:2644-2648`) — Interactive chat. Payload: `{ type: 'chat', messages: [{ role, content }] }`. Auth: none. Response: `{ success, reply }` (`api/contact.js:162`). Fallback on error: static architectural summary (`index.html:2655-2658`).
  3. `POST /api/contact` (`index.html:2676-2680`) — Instant call alert. Payload: `{ type: 'instant_call' }`. Auth: none. Fire-and-forget.
- **3D / Animation Systems:**
  - CSS Keyframes: `blink-dot` (`index.html:327`), `cur-blink` (`index.html:366`), `slide-pkt` (`index.html:487`), `h-ring-pulse` (`index.html:1250`), `hFadePane` (`index.html:1458`).
  - SVG `<animateMotion>` + `<mpath>` with `#pkt-glow` filter (`index.html:2472-2475`).
  - Typewriter loop (`index.html:2442`) and mouse parallax on `#heroGrid`, `#heroOrb1`, `#heroOrb2` (`index.html:2445`).
- **External CDNs & Fonts:**
  - Google Fonts `Inter` weights 300–900 (`index.html:11-14`).
- **XSS / `innerHTML` Risks:**
  - `index.html:2586-2603` injects `ai.summary` and `ai.suggested_stack` via `innerHTML`.
  - `index.html:2670` injects user/LLM `content` via `innerHTML`. Must render as React JSX text nodes.

---

### Page 2: `/frontend/command_center.html` (Operations & Deal Console)

- **How Currently Served:** FastAPI route `GET /brain` (`backend/main.py:263-271`) reads `frontend/command_center.html` directly. Also accessible as static `/command_center.html` via `StaticFiles` (`backend/main.py:303-305`).
- **Sections / Components:**
  - Top Header with live health indicator (`#health-dot`, `#health`) and links (`/brain`, `/orbital`, `/`, `command_center.html:546-565`).
  - Sticky Sidebar with 4 view buttons (`overview`, `leads`, `approvals`, `projects`) and badge counters (`command_center.html:568-577`).
  - View 1 (`#overview`): 4 KPI cards (`m-total`, `m-hot`, `m-pending`, `m-built`), Recent Inbound Enquiries queue, Manual Lead Intake form (`#lead-form`).
  - View 2 (`#leads`): Searchable Lead Inbox table (`#lead-search`, `#leads-table`).
  - View 3 (`#approvals`): 6-step DAG flow strip + Approval Queue cards (`#approval-list`) with Approve Scope / Reject / Authorize Build actions.
  - View 4 (`#projects`): Verified Deliverables table (`#projects-table`) with ZIP download.
- **Global State, Timers & Event Listeners:**
  - Globals: `API = window.location.origin` (`command_center.html:740`), `token = sessionStorage.getItem('faltu_api_key') || ''` (`741`), `leads = []`, `projects = []`.
  - Timers: `setInterval(refreshAll, 30000)` (`command_center.html:777`), `setTimeout` toast hide 3600ms (`762`).
  - Listeners: `.nav` click (`951`), `#lead-form` submit (`952`), `#lead-search` oninput (`666`).
- **`fetch()` Calls (all send `X-Api-Key` if `token` is set, `command_center.html:745-756`):**
  1. `GET /api/health/ready` (`786`) → `{ status, checks, version }`.
  2. `GET /api/stats` (`797`) → `{ total_leads, hot_deals, pending_approvals, built_projects }`.
  3. `GET /api/leads` (`810`) → `Lead[]` (`id, name, company, email, requirement, score, temperature, status, budget, payment_status, plan`).
  4. `POST /api/leads` (`959`) → Payload `{ name, company, email, phone, requirement, budget, timeline, source: 'dashboard' }`.
  5. `GET /api/projects` (`884`) → `Project[]` (`id, project_name, project_path, status, progress_percent, created_at`).
  6. `POST /api/approvals/${id}/plan` (`903`) → Payload `{ decision: 'APPROVED'|'REJECTED', feedback }`.
  7. `POST /api/approvals/${id}/build` (`914`) → Payload `{}`.
  8. `GET /api/projects/${id}/download-zip` (`930`) → Binary Blob ZIP download.
- **External CDNs & Fonts:** Google Fonts `Inter` + `JetBrains Mono` (`command_center.html:7-9`).
- **XSS / `innerHTML` Risks:** Uses `esc()` helper (`743`) before `innerHTML` (`816, 822, 837, 879, 886, 896`); React JSX will eliminate `innerHTML` entirely.

---

### Page 3: `/frontend/index.html` + `app.js` + `styles.css` (Simulator & Design Studio)

- **How Currently Served:** FastAPI `StaticFiles(directory="frontend", html=True)` at `/` (`backend/main.py:303-305`).
- **Sections / Components:**
  - Executive Header with 4 tabs (`demo`, `pipeline`, `deliverables`, `design-studio`) + links (`orbital_3d_graph.html`, `/brain`) (`frontend/index.html:19-68`).
  - 5-column KPI Strip (`stat-total`, `stat-hot`, `stat-pending`, `stat-built`, `stat-pipeline`, `frontend/index.html:71-97`).
  - View 1 (`#view-demo`): 4 Industry Preset chips (`real_estate`, `coaching`, `clinic`, `ecommerce`), Smartphone WhatsApp simulator (`#wa-messages`, `#sim-message-input`), Real-Time Qualification Radar (`#radar-live-card`, `frontend/index.html:102-229`).
  - View 2 (`#view-pipeline`): Deal Pipeline & Approvals (`#approvals-list`, `frontend/index.html:234-249`).
  - View 3 (`#view-deliverables`): Deliverables grid (`#deliverables-list`, `frontend/index.html:254-265`) with live build terminal, progress bar, cancel build, ZIP download, file chips.
  - View 4 (`#view-design-studio`): Dots Grid (`#dots-grid`), Generate Frontend form (`#ds-dot-select`, `#ds-task-input`), Unslop 9-Pass textarea (`#ds-unslop-input`), Dot Output Panel (`#dot-output-panel`), Responsive HTML Preview `iframe` (`#ds-preview-frame`, `sandbox="allow-scripts allow-same-origin"`), (`frontend/index.html:271-354`).
  - Code Viewer Modal (`#file-modal`, `frontend/index.html:357-371`).
- **Global State, Timers & WebSocket (`frontend/app.js`):**
  - `API_BASE` (`app.js:2`): `window.location.origin` on localhost, else `http://localhost:8000`.
  - `API_KEY` from `sessionStorage.getItem('faltu_api_key')` (`app.js:9-16`).
  - WebSocket: `ws://${host}/ws/notifications` (`app.js:661`) with 3000ms reconnect (`679`); triggers `loadStats()`, `loadApprovals()`, `loadDeliverables()`, and `fetch('/api/leads/${id}')`.
  - Timers: `pollLeadUntilScored` every 2000ms (`app.js:182`), `loadDeliverables` poll every 2500ms while building (`561`).
- **`fetch()` Calls (`frontend/app.js`, all send `X-Api-Key` via `getAuthHeaders()`):**
  - `POST /api/leads` (`120`), `GET /api/leads/${id}` (`169`, `667`), `POST /api/leads/${id}/generate-plan` (`190`), `GET /api/leads` (`307`, `338`), `POST /api/approvals/${id}/plan` (`414`, `432`), `POST /api/approvals/${id}/build` (`450`), `GET /api/projects` (`471`), `POST /api/projects/${id}/cancel` (`571`), `DELETE /api/projects/${id}` (`590`), `GET /api/projects/${id}/download-zip` (`607`), `GET /api/projects/${id}/file?file_name=...` (`627`), `GET /api/stats` (`643`), `GET /api/dots` (`739`), `POST /api/dots/${dotName}/dispatch` (`834`, SSE stream or JSON).
- **Animations (`frontend/styles.css`):** `dot-pulse` (`1478`), `working-pulse` (`1590`), plus beacon/fade keyframes in lines 1–800.
- **XSS / `innerHTML` Risks:** Extensive unescaped `innerHTML` in `app.js` (`94, 240, 347, 479, 901, 917, 1013`). Especially `app.js:901` (`panel.innerHTML = content`) and `iframe` preview (`renderHtmlPreviewIfPresent`). In React, render text safely and keep `iframe` sandboxed (`srcDoc` without `allow-same-origin` if possible, or strict sandbox).

---

### Page 4: `/frontend/brain_hub.html` (FALTU Control Nexus)

- **How Currently Served:** Static `/brain_hub.html` via FastAPI `StaticFiles` (`backend/main.py:303-305`).
- **Sections / Components:**
  - Top Executive Nav (`brain_hub.html:896-935`) with Voice ON/OFF toggle, links to `orbital_3d_graph.html`, `/`, `/command_center.html`, `/docs`.
  - 4 KPI Telemetry Cards (`kpi-llm-tier`, `kpi-health-pct`, `kpi-projects-count`, `kpi-uptime`, `938-974`).
  - Executive Command Terminal (`977-1109`): command input (`#jarvis-command-input`), Web Speech API mic button (`toggleVoiceInput`), 3 Fast Directive pills (`alpha_sweep`, `deal_strike`, `sentry_diagnostics`), 6 Subagent HUD cards (`market_scout`, `client_liaison`, `hardware_sentry`, `finance_cfo`, `code_engineer`, `executive_scheduler`), Executive Synthesis Briefing panel (`#jarvis-briefing-panel`) + SpeechSynthesis (`speakFaltu`, `replayLastVoice`).
  - Split Dashboard (`1112-1199`): Specialist Cluster Registry (`#tiers-container` with per-agent `Pulse` button) + Sidebar (Direct Lead Intake `#intake-form`, Compiled Deliverables `#projects-container`, Real-Time Event Stream `#neural-console`).
  - Toast Shelf (`#toast-shelf`, `1203`).
- **Timers, Listeners & WebSocket:**
  - Timers: `setInterval(updateClock, 1000)` (`1220`), `setInterval(refreshAgentStatus, 15000)` (`1634`), toast fade `setTimeout` 3500ms/250ms (`1422-1425`), WS reconnect `4000ms` (`1626`).
  - WebSocket: `${protocol}//${window.location.host}/ws/notifications` (`1606`).
  - Browser APIs: `window.speechSynthesis` (`1238-1256`), `window.SpeechRecognition || webkitSpeechRecognition` (`1267`).
- **`fetch()` Calls (all send `X-Api-Key` via `faltuAuthHeaders()`, `1207-1213`):**
  1. `POST /api/faltu/command` (`1332`) — Payload `{ command }`. Response `{ subagents, executive_briefing, voice_script, total_elapsed_seconds }`.
  2. `GET /api/agents/status` (`1442`) — Response `{ llm_tier, summary, uptime, platform, tiers }`.
  3. `POST /api/agents/${agentId}/ping` (`1504`) — Heartbeat pulse.
  4. `GET /api/projects` (`1518`) — Deliverables list (`slug, assigned_port, name`).
  5. `POST /api/leads` (`1574`) — Payload `{ name, contact, source: 'brain_hub', message }`.
- **XSS / `innerHTML` Risks:** `logConsole` (`1434`), `renderTiers` (`1468`), `loadProjects` (`1534`) use `innerHTML`. Replace with React JSX.

---

### Page 5: `/frontend/orbital_3d_graph.html` (3D Cybernetic Orbital Swarm Cockpit)

- **How Currently Served:** FastAPI routes `GET /orbital` and `GET /3d` (`backend/main.py:291-299`).
- **Sections / Components:**
  - Full-viewport `<canvas id="webgl-canvas">` (`orbital_3d_graph.html:347`).
  - HUD Header (`351-377`): spinning solar core icon, system state, active swarm count, spacecraft (`ISS (415 KM)`), UTC clock.
  - Left Tactical Controls (`380-430`): View mode buttons (`swarm`, `dag`, `satellite`), Navigation (`Focus Nexus Core`, `Reset Orbital View`, `Pause/Resume Rotation`, links to `brain_hub.html` and `index.html`).
  - Right Node Inspector (`433-463`): badge, title, description, model cascade, pod archetype, slash command, latency, `DISPATCH PROTOCOL` button (`alert()`).
  - Bottom Telemetry Bar (`466-477`): cockpit controls legend + Orbit Velocity slider (`0`–`300`, `0.0x`–`3.0x`).
- **3D / WebGL System (`orbital_3d_graph.html:484-1380`):**
  - **Scene & Fog:** `THREE.Scene()`, `THREE.FogExp2(0x02050e, 0.0009)` (`902-903`).
  - **Camera:** `PerspectiveCamera(46, w/h, 1, 4000)` at `(0, 380, 720)` (`905-906`).
  - **Renderer:** `WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: "high-performance" })`, `ACESFilmicToneMapping`, `exposure = 1.35` (`909-913`).
  - **Controls:** `OrbitControls` with damping `0.05`, `minDistance: 60`, `maxDistance: 1800` (`916-923`).
  - **Post-Processing:** `EffectComposer` + `RenderPass` + `UnrealBloomPass(vec2, strength=1.4, radius=0.6, threshold=0.22)` (`926-942`).
  - **Lights:** `AmbientLight(0xffffff, 0.7)`, `PointLight(0xffaa00, 5.5, 1200)`, 2 `DirectionalLight`s (`0x00f2fe` @ `1.4`, `0xa855f7` @ `1.1`) (`945-958`).
  - **Procedural Canvas Textures:** `createSunCoronaTexture` (512x512), `createRadarFloorTexture` (2048x2048), `createHologramScreenTexture` (512x320), `createAgentBadgeSprite` (256x64) (`503-700`).
  - **Pod Archetypes:** `data_cylinder`, `hologram_screen`, `server_cluster`, `satellite_station`, `strategy_nexus` (`739-893`).
  - **Core & Particles:** Amber fusion core + 3 rotating LED rings (`1026-1097`), 1,800 starfield points (`1007-1022`), radial laser conduits + photon packets (`1183-1212`).
  - **Animation Loop & Raycasting:** `requestAnimationFrame(animate)` (`1215-1275`), `mousemove`, `click`, `resize` (`979-981`), plus `setInterval` 1000ms UTC clock (`497-500`).
- **`fetch()` Call:**
  - `GET /api/graph/3d-topology` (`1102`) — No auth header. Response: `{ shells, nodes, links, spatial_live }`. Falls back to `generateFallbackTopology()` (`1113-1133`) if offline.
- **External CDNs (`337-344`):**
  - `three.js` r128 (`cdnjs.cloudflare.com`) + `OrbitControls`, `EffectComposer`, `RenderPass`, `ShaderPass`, `CopyShader`, `LuminosityHighPassShader`, `UnrealBloomPass` (`cdn.jsdelivr.net`).
  - **Migration Plan:** Install `three` and `@types/three` via npm, import `OrbitControls`, `EffectComposer`, `RenderPass`, `UnrealBloomPass` from `three/examples/jsm/...`, lazy-load the 3D route via `React.lazy`, and wrap the existing scene logic in `useRef` + `useEffect` with full cleanup (cancel RAF, remove listeners, `controls.dispose()`, traverse scene to dispose geometries/materials/textures, `composer.dispose()`, `renderer.dispose()`, StrictMode double-mount guard).

---

## 3. Architecture & Serving Strategy

### 3.1 Proposed React Router Map
- `/` → `PortfolioPage` (migrated from `/index.html`, with FALTU modal)
- `/command-center` → `CommandCenterPage` (migrated from `/frontend/command_center.html`)
- `/brain` → `BrainHubPage` (migrated from `/frontend/brain_hub.html`) — *or `/command-center` if `/brain` continues to point to `command_center.html`; see Open Decisions below*
- `/orbital` & `/3d` → `OrbitalSwarmPage` (lazy-loaded Three.js wrapper, migrated from `/frontend/orbital_3d_graph.html`)
- `/studio` (or `/legacy-console`) → `DesignStudioPage` (migrated from `/frontend/index.html` + `app.js`)

### 3.2 Design Tokens (`@theme` in Tailwind CSS v4)
- **Light Portfolio tokens (`/`):** `--sky: #0ea5e9`, `--sky-light: #e0f2fe`, `--sky-dark: #0284c7`, `--emerald: #10b981`, `--violet: #8b5cf6`, `--amber: #f59e0b`, `--rose: #f43f5e`, `--bg: #fff`, `--bg-2: #f8fafc`, `--bg-3: #f1f5f9`, `--text: #0f172a`, `--text-2: #475569`, `--text-3: #94a3b8`, `--border: #e2e8f0`, `--r: 16px`, `--r-sm: 10px`, `--shadow`, `--shadow-sky`.
- **Dark Operations tokens (`/command-center`, `/brain`, `/studio`):** `--bg-void: #060912`, `--bg-surface: #0a101f`, `--accent-primary: #6366f1`, `--neon-cyan: #06b6d4`, `--neon-emerald: #10b981`, `--neon-coral: #f43f5e`.
- **Cybernetic 3D HUD tokens (`/orbital`):** `--bg: #02050e`, `--gold: #ffaa00`, `--cyan: #00f2fe`, `--purple: #a855f7`, `--emerald: #00df89`.
- Complex glassmorphism, `backdrop-filter`, perspective transforms, and custom `@keyframes` will live in scoped CSS modules / `src/styles/` alongside `@media (prefers-reduced-motion: reduce)` guards.

### 3.3 Security & API Key Handling
- **Zero secrets in `VITE_*` or source:** Keep `sessionStorage.getItem('faltu_api_key')` pattern, but add a clean runtime **API Key Unlock Modal / Header Control** when a backend call returns `401`/`403` (or when the operator clicks "Auth Key"), storing the key in memory/`sessionStorage` only—never in `.env` or defaults.
- **Sanitization:** Eliminate all `innerHTML` usage from `index.html`, `app.js`, `command_center.html`, and `brain_hub.html`. Render LLM/API strings as React text nodes. For the Design Studio HTML preview `iframe`, use `srcDoc` with `sandbox="allow-scripts"` (dropping `allow-same-origin` so previewed HTML cannot read `sessionStorage`).

### 3.4 Vercel & Dev Serving Configuration
- **Vite Dev (`vite.config.ts`):**
  - Proxy `/api` → `http://localhost:8000`
  - Proxy `/ws` → `ws://localhost:8000` (`ws: true`)
  - Manual chunks (`manualChunks`) splitting `three` into its own chunk.
- **Vercel (`vercel.json`):**
  - `buildCommand: "npm run build"`, `outputDirectory: "dist"`
  - Keep `cleanUrls: true` and `/api/(.*)` CORS headers.
  - Add SPA rewrite excluding `/api/*`:
    ```json
    "rewrites": [
      { "source": "/((?!api/).*)", "destination": "/index.html" }
    ]
    ```
  - Keep `api/contact.js` and `.vercelignore` intact.

### 3.5 FastAPI Serving Strategy (Proposed Diff — NOT Applied)
**Recommendation: Option (a) — Serve `dist/` from FastAPI as a unified SPA.**  
Once the React app is built into `dist/`, FastAPI can serve `dist/` for `/`, `/brain`, `/orbital`, `/3d`, `/command-center`, and `/studio` while keeping all `/api/*` and `/ws/*` routes intact.

Exact proposed diff for `backend/main.py` (lines 262–305):
```diff
-# ── Hermes Brain Hub — Command Center ────────────────────────────────────────
-HERMES_BRAIN_HTML = Path(__file__).resolve().parent.parent / "frontend" / "command_center.html"
-
-@app.get("/brain", tags=["Hermes Brain"])
-async def hermes_brain_hub():
-    """Serve the Hermes Brain Hub Command Center UI."""
-    from fastapi.responses import HTMLResponse
-    if HERMES_BRAIN_HTML.exists():
-        return HTMLResponse(content=HERMES_BRAIN_HTML.read_text(encoding="utf-8"))
-    return HTMLResponse(content="<h1>Hermes Brain Hub UI not found</h1>", status_code=404)
...
-@app.get("/orbital", tags=["Visualization"])
-@app.get("/3d", tags=["Visualization"])
-async def faltu_orbital_3d():
-    """Serve the F.A.L.T.U 3D Cybernetic Orbital Swarm Cockpit."""
-    from fastapi.responses import FileResponse, HTMLResponse
-    orbital_html = STATIC_DIR / "orbital_3d_graph.html"
-    if orbital_html.exists():
-        return FileResponse(orbital_html)
-    return HTMLResponse("<h1>Orbital 3D graph not found</h1>", status_code=404)
-
-
 # ── Static Frontend (served last — after all API routes) ─────────────────────
-STATIC_DIR = Path(__file__).resolve().parent.parent / "frontend"
+DIST_DIR = Path(__file__).resolve().parent.parent / "dist"
+STATIC_DIR = DIST_DIR if DIST_DIR.exists() else Path(__file__).resolve().parent.parent / "frontend"
 if STATIC_DIR.exists():
     app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
+
+    # SPA fallback for client-side React Router routes (/brain, /orbital, /command-center, etc.)
+    @app.exception_handler(404)
+    async def spa_fallback(request, exc):
+        from fastapi.responses import FileResponse, JSONResponse
+        if request.url.path.startswith("/api") or request.url.path.startswith("/ws"):
+            return JSONResponse({"detail": "Not found"}, status_code=404)
+        index_file = STATIC_DIR / "index.html"
+        if index_file.exists():
+            return FileResponse(index_file)
+        return JSONResponse({"detail": "Frontend not built"}, status_code=404)
```

---

## 4. Open Decisions Needed Before Phase 2

1. **Route Mapping (`/brain` vs `/command-center` vs `/studio`):**
   - Currently, FastAPI `/brain` serves `command_center.html`, while `frontend/brain_hub.html` is a separate page, and `frontend/index.html` is the Simulator + Design Studio.
   - Confirm desired routes:
     - `/` → Public Portfolio (`index.html`)
     - `/command-center` → Operations Console (`command_center.html`)
     - `/brain` → Control Nexus (`brain_hub.html`)
     - `/studio` → Simulator & Design Studio (`frontend/index.html`)
     - `/orbital` & `/3d` → 3D Orbital Swarm (`orbital_3d_graph.html`)
2. **Three.js Approach:** Confirm keeping the wrapped imperative Three.js scene (`useRef` + `useEffect` with full disposal) rather than rewriting to React Three Fiber.
3. **Public `/` vs Local FastAPI:** On Vercel, `/` calls `/api/contact` (serverless). When running locally via FastAPI (`http://localhost:8000`), `/api/contact` is not in FastAPI unless routed or mocked—confirm whether `/` should keep calling `/api/contact` (for Vercel) as-is.
4. **Portfolio Footer Links:** `index.html:2258, 2263` currently have placeholder `your-github` and `your-linkedin` URLs—keep as-is or update?

---

**Phase 1 Audit Complete. Stopping here for your approval before scaffolding Phase 2.**
