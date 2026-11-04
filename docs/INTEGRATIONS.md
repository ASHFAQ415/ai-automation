# Open-Source Integrations & Architecture

> **Platform:** Hermes Autonomous AI Lead-to-Sales & Project Builder Engine  
> **Covers:** OSS tool manifest, architecture connection map, commercial benefits, deliberate exclusions

---

## 1. Integrated Open-Source Tooling

### 1. `aquasecurity/trivy` — CVE & Secret Scanner
- **Repo:** [github.com/aquasecurity/trivy](https://github.com/aquasecurity/trivy) ⭐ 23k+ | Apache-2.0
- **Role:** Scans filesystem, `requirements.txt`, container images for known CVEs, secrets, and misconfigurations. Integrated in `trivy.yaml` and `.github/workflows/ci.yml`.
- **Commercial Benefit:** Packages a **"Verified Zero-CVE Security Audit Certificate"** with every delivery — justifies ₹50k–₹1.5L enterprise proposals.

### 2. `semgrep/semgrep` — Lightweight SAST
- **Repo:** [github.com/semgrep/semgrep](https://github.com/semgrep/semgrep) ⭐ 11k+ | LGPL-2.1 (CLI only)
- **Role:** Evaluates Python AST using `.semgrep.yml` rules for SQL injection, unsafe deserialization (`pickle.loads`, `yaml.unsafe_load`), arbitrary code execution (`eval`, `exec`), and `subprocess(shell=True)`. Integrated in Gate 4 of `build_verifier.py` and CI.
- **Commercial Benefit:** Eliminates expensive manual code audits and legal liability in client deliverables.

### 3. `Colin-b/pytest_httpx` — Non-Intrusive HTTPX Mocking
- **Repo:** [github.com/Colin-b/pytest_httpx](https://github.com/Colin-b/pytest_httpx) ⭐ 500+ | MIT
- **Role:** `httpx_mock` fixture for deterministic HTTP mocking of WhatsApp Cloud API, Groq, Razorpay, llama.cpp, and Ollama without monkeypatching socket layers.
- **Commercial Benefit:** Prevents network flake in CI — ensures sales webhooks and build triggers are verified against silent failures.

### 4. `ggerganov/llama.cpp` — Local C++ LLM Inference
- **Repo:** [github.com/ggerganov/llama.cpp](https://github.com/ggerganov/llama.cpp) ⭐ 74k+ | MIT
- **Role:** Runs quantized GGUF models on CPU and NVIDIA RTX GPU via OpenAI-compatible `llama-server` REST API. Configured in `config.py` (`LLAMA_CPP_BASE_URL`) as Tier 1.5 fallback in `llm_service.py`.
- **Commercial Benefit:** Reduces API token expenses to **$0.00** — enabling 24/7 continuous autonomous code generation on local hardware.

### 5. `open-telemetry/opentelemetry-python` & `prometheus/client_python` — Tracing & Metrics
- **Repos:** opentelemetry-python ⭐ 10k+ | client_python (Prometheus ecosystem) ⭐ 60k+ | Apache-2.0
- **Role:** Emits W3C `traceparent`, `X-Trace-ID`, `X-Span-ID` distributed trace context. Exposes Prometheus text metrics at `GET /api/metrics/prometheus`. Implemented in `observability.py`.
- **Commercial Benefit:** Foundation for **"Managed SLA & Performance Monitoring"** monthly retainers (₹15k–₹30k/month per client).

### 6. `winsw/winsw` & NSSM — Windows Process Supervision
- **Repos:** [winsw](https://github.com/winsw/winsw) ⭐ 14k+ | MIT | [nssm.cc](https://nssm.cc) | Public Domain
- **Role:** Wraps Python as a native Windows Service with automatic crash restart, boot-time auto-start, log rotation. Implemented in `install_windows_service.bat` and `supervise_hermes.ps1`.
- **Commercial Benefit:** High-availability hosting on Windows workstations without needing specialized Linux sysadmins.

### 7. `astral-sh/ruff` & `PyCQA/bandit` — Python Quality & Security
- **Repos:** ruff ⭐ 38k+ | MIT | bandit ⭐ 6k+ | Apache-2.0
- **Role:** Ruff enforces PEP 8 in milliseconds (Gate 2); Bandit detects Python security anti-patterns in AST (Gate 5) in `build_verifier.py`.

### 8. Design Skills (WebDesignDot)
The `WebDesignDot` integrates three premier design craft repositories:

| Skill | Repository | Key Contribution |
|---|---|---|
| **Emil Kowalski Motion** | [emilkowalski/skills](https://github.com/emilkowalski/skills) | Strict `transition: all` ban; 60fps composite-only animation; spring/snappy cubic-bezier physics |
| **Impeccable Design** | [pbakaus/impeccable](https://github.com/pbakaus/impeccable) | Optical letter-spacing hierarchy; ≥32px card breathing room; acrylic contrast rules |
| **Leon's Taste-Skill** | [Leonxlnx/taste-skill](https://github.com/Leonxlnx/taste-skill) | Anti-slop copy cleaning; archetype inference; asymmetric Bento grids |

---

## 2. Architecture Connection Map

```
[Inbound Client Lead]
       │
       ▼
[Hermes FastAPI Core] ──► [OpenTelemetry Middleware] → W3C traceparent + Prometheus
       │
       ├──► [LLM Inference Engine]
       │       ├── Tier 1:   Ollama qwen3:4b (RTX 3050 GPU VRAM)
       │       ├── Tier 1.5: llama.cpp (GGUF quantized, llama-server)
       │       └── Tier 2:   Groq Cloud cascade
       │
       ├──► [Autonomous Project Builder]
       │       │
       │       ▼
       │   [13-Point Verification Pipeline]
       │       ├── Gate 2:  Ruff Syntax & Format
       │       ├── Gate 4:  Semgrep SAST & AST Security
       │       ├── Gate 5:  Bandit Vulnerability Inspection
       │       ├── Gate 10: Trivy Dependency & Secret Scanner
       │       └── Gate 11: CycloneDX SBOM Generator (sbom_inspector.py)
       │
       └──► [Windows Process Supervision]
               └── NSSM / PowerShell Watchdog (auto-crash recovery)
```

---

## 3. Commercial Benefits Summary

| Tool | Purpose | Client Revenue Model |
|---|---|---|
| **Trivy** | CVE + secret scan | Enterprise Security Certificate add-on (+₹25,000) |
| **Semgrep** | AST injection gating | Premium Code Quality Assurance badge |
| **pytest-httpx** | Deterministic mocking | Turnkey CI/CD automated demos |
| **llama.cpp** | Local GGUF inference | Zero cloud API cost ($0 overhead) |
| **Prometheus/OTel** | Distributed tracing | Monthly SLA retainers (₹15,000/mo) |
| **NSSM/WinSW** | Service supervision | Managed workstation HA deployment |
| **Design Skills** | Motion/typography craft | Premium web design deliverables |

---

## 4. Deliberately Excluded Tools (Anti-Bloat)

| Excluded | Why Excluded | Lean Replacement |
|---|---|---|
| **Kubernetes/Helm** | 4GB+ RAM overhead, complex control planes | NSSM + `supervise_hermes.ps1` (sub-second health checks, zero overhead) |
| **Kafka/RabbitMQ** | JVM/Erlang deps, partition rebalancing latency | SQLite WAL + in-memory queues + `DeadLetterQueue` |
| **Redis** | Extra daemon, Windows port conflicts, memory leaks | Thread-safe ring buffers (`ErrorTracker`, `MetricsCollector`) + SQLite WAL |
| **SaaS APM (Datadog/New Relic)** | $65+/host/month — leaks client telemetry to cloud | Native Prometheus `/api/metrics/prometheus` + on-premises data isolation |
| **Istio/Service Mesh** | Proxy sidecar latency + complex mTLS | FastAPI monolith with sub-ms internal function calls |
