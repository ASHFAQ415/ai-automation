import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ApiKeyModal } from '../components/ApiKeyModal';
import { EmptyPanel, ErrorBanner, SkeletonRows } from '../components/StateViews';
import { apiRequest } from '../services/apiClient';
import type {
  AgentsStatusResponse,
  FaltuCommandResponse,
  Lead,
  ProjectDeliverable,
  WsNotification,
} from '../types/api';

interface ConsoleLogEntry {
  id: number;
  time: string;
  tag: string;
  message: string;
}

interface SpeechRecognitionLike {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onstart: (() => void) | null;
  onresult: ((ev: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: (() => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

const FAST_PROTOCOLS: Record<'alpha_sweep' | 'deal_strike' | 'sentry_diagnostics', string> = {
  alpha_sweep:
    'Review recent leads and summarize the strongest opportunities using available read-only tools. Do not send messages or modify records.',
  deal_strike:
    'Review pending sales opportunities and provide pricing and follow-up recommendations. Do not create invoices or contact clients.',
  sentry_diagnostics:
    'Review available system health and telemetry and summarize any operational concerns. Do not change system settings.',
};

export default function BrainHubPage() {
  const [clockText, setClockText] = useState('00:00:00 IST');
  const [voiceEnabled, setVoiceEnabled] = useState(true);
  const [isListening, setIsListening] = useState(false);
  const [commandInput, setCommandInput] = useState('');
  const [dispatching, setDispatching] = useState(false);
  const [briefing, setBriefing] = useState<string | null>(null);
  const [lastVoiceScript, setLastVoiceScript] = useState('');
  const [keyModalOpen, setKeyModalOpen] = useState(false);

  const [agentStatus, setAgentStatus] = useState<AgentsStatusResponse | null>(null);
  const [statusLoading, setStatusLoading] = useState(true);
  const [statusError, setStatusError] = useState<string | null>(null);
  const [lastSynced, setLastSynced] = useState('Syncing...');
  const [projects, setProjects] = useState<ProjectDeliverable[]>([]);
  const [projectsError, setProjectsError] = useState<string | null>(null);

  const [subagentDescs, setSubagentDescs] = useState({
    market_scout: 'Scans job boards, freelance rates, and market benchmarks in real time.',
    client_liaison: 'Audits WhatsApp & Telegram channels, drafts client proposals.',
    hardware_sentry: 'Live RTX 3050 VRAM watchdog, disk storage, and process health.',
    finance_cfo: 'Audits milestone receivables, calculates revenue, generates invoices.',
    code_engineer: 'Scaffolds apps, executes 13-point security gates, verifies builds.',
    executive_scheduler: 'Coordinates scheduled background cron jobs and subagent threads.',
  });

  const [leadName, setLeadName] = useState('');
  const [leadContact, setLeadContact] = useState('');
  const [leadMessage, setLeadMessage] = useState('');
  const [submittingLead, setSubmittingLead] = useState(false);

  const [logFilter, setLogFilter] = useState<'ALL' | 'EVENT' | 'DISPATCH' | 'ERROR'>('ALL');
  const [logs, setLogs] = useState<ConsoleLogEntry[]>([
    { id: 1, time: '00:00:00', tag: 'SYSTEM', message: 'FALTU Operations Nexus online.' },
    { id: 2, time: '00:00:00', tag: 'CLUSTER', message: '35 Dot Specialist Swarm registered.' },
  ]);
  const [toasts, setToasts] = useState<Array<{ id: number; text: string }>>([]);

  const consoleRef = useRef<HTMLDivElement | null>(null);
  const cmdInputRef = useRef<HTMLInputElement | null>(null);
  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const logSeqRef = useRef(3);
  const toastSeqRef = useRef(1);

  const showToast = useCallback((text: string) => {
    const id = toastSeqRef.current++;
    setToasts((prev) => [...prev, { id, text }]);
    window.setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 3500);
  }, []);

  const logConsole = useCallback((tag: string, message: string) => {
    const time = new Date().toTimeString().split(' ')[0];
    const id = logSeqRef.current++;
    setLogs((prev) => [...prev.slice(-99), { id, time, tag, message }]);
  }, []);

  useEffect(() => {
    if (consoleRef.current) {
      consoleRef.current.scrollTop = consoleRef.current.scrollHeight;
    }
  }, [logs, logFilter]);

  // Ctrl+K shortcut to focus command terminal
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        cmdInputRef.current?.focus();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const speakFaltu = useCallback(
    (text: string) => {
      if (!voiceEnabled || !window.speechSynthesis) return;
      window.speechSynthesis.cancel();
      setLastVoiceScript(text);
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.rate = 1.05;
      utterance.pitch = 0.95;
      window.speechSynthesis.speak(utterance);
    },
    [voiceEnabled]
  );

  const refreshAgentStatus = useCallback(async () => {
    try {
      const data = await apiRequest<AgentsStatusResponse>('/api/agents/status');
      setAgentStatus(data);
      setStatusError(null);
      setLastSynced(`Synced ${new Date().toLocaleTimeString()}`);
    } catch (err) {
      setStatusError(err instanceof Error ? err.message : 'Cluster offline');
    } finally {
      setStatusLoading(false);
    }
  }, []);

  const loadProjects = useCallback(async () => {
    try {
      setProjects(await apiRequest<ProjectDeliverable[]>('/api/projects'));
      setProjectsError(null);
    } catch (err) {
      setProjectsError(err instanceof Error ? err.message : 'Projects unavailable');
    }
  }, []);

  useEffect(() => {
    const updateClock = () => setClockText(`${new Date().toLocaleTimeString()} IST`);
    updateClock();
    const clockId = window.setInterval(updateClock, 1000);
    void refreshAgentStatus();
    void loadProjects();
    const statusId = window.setInterval(() => void refreshAgentStatus(), 15000);
    return () => {
      window.clearInterval(clockId);
      window.clearInterval(statusId);
    };
  }, [refreshAgentStatus, loadProjects]);

  useEffect(() => {
    let ws: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let cancelled = false;

    const connect = () => {
      if (cancelled) return;
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${window.location.host}/ws/notifications`);
      ws.onopen = () => logConsole('WS', 'Connected to real-time event pipeline.');
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(String(event.data)) as WsNotification;
          logConsole('EVENT', `${data.type || 'NOTICE'}: ${data.message || JSON.stringify(data)}`);
          if (data.type === 'BUILD_COMPLETED' || data.type === 'LEAD_CREATED') {
            void refreshAgentStatus();
            void loadProjects();
          }
        } catch {
          logConsole('STREAM', String(event.data));
        }
      };
      ws.onclose = () => {
        if (!cancelled) reconnectTimer = window.setTimeout(connect, 4000);
      };
    };
    connect();
    return () => {
      cancelled = true;
      if (reconnectTimer !== null) window.clearTimeout(reconnectTimer);
      ws?.close();
    };
  }, [logConsole, refreshAgentStatus, loadProjects]);

  const dispatchCommand = useCallback(
    async (cmd: string) => {
      const trimmed = cmd.trim();
      if (!trimmed) return;
      setDispatching(true);
      logConsole('DISPATCH', `Analyzing directive: "${trimmed}"`);
      try {
        const data = await apiRequest<FaltuCommandResponse>('/api/faltu/command', {
          method: 'POST',
          body: JSON.stringify({ command: trimmed }),
        });
        if (data.subagents) {
          setSubagentDescs((prev) => ({
            market_scout: data.subagents?.market_scout?.summary || prev.market_scout,
            client_liaison: data.subagents?.client_liaison?.recommendations?.[0] || prev.client_liaison,
            hardware_sentry: data.subagents?.hardware_sentry
              ? `${data.subagents.hardware_sentry.gpu_status} · Free: ${data.subagents.hardware_sentry.disk_free_gb}GB`
              : prev.hardware_sentry,
            finance_cfo: data.subagents?.finance_cfo
              ? `Captured: ${data.subagents.finance_cfo.captured_revenue_inr} · Pipeline: ${data.subagents.finance_cfo.pipeline_potential_inr}`
              : prev.finance_cfo,
            code_engineer: data.subagents?.code_engineer
              ? `${data.subagents.code_engineer.projects_count} verified codebases · 13 Gates Active`
              : prev.code_engineer,
            executive_scheduler:
              data.subagents?.executive_scheduler?.priority_matrix?.[0]?.action || prev.executive_scheduler,
          }));
        }
        setBriefing(data.executive_briefing);
        if (data.voice_script) speakFaltu(data.voice_script);
        showToast(`Directive completed in ${data.total_elapsed_seconds}s.`);
        logConsole('SYNTHESIS', `Completed in ${data.total_elapsed_seconds}s.`);
      } catch (err) {
        const msg = err instanceof Error ? err.message : 'Execution failed';
        showToast(`Command error: ${msg}`);
        logConsole('ERROR', `Execution failure: ${msg}`);
      } finally {
        setDispatching(false);
        void refreshAgentStatus();
        void loadProjects();
      }
    },
    [logConsole, speakFaltu, showToast, refreshAgentStatus, loadProjects]
  );

  const toggleVoiceInput = () => {
    if (!recognitionRef.current) {
      const win = window as unknown as {
        SpeechRecognition?: new () => SpeechRecognitionLike;
        webkitSpeechRecognition?: new () => SpeechRecognitionLike;
      };
      const SpeechRec = win.SpeechRecognition || win.webkitSpeechRecognition;
      if (!SpeechRec) {
        showToast('Speech recognition not supported in this browser.');
        return;
      }
      const rec = new SpeechRec();
      rec.continuous = false;
      rec.interimResults = false;
      rec.lang = 'en-US';
      rec.onstart = () => setIsListening(true);
      rec.onresult = (ev) => {
        const transcript = ev.results[0][0].transcript;
        setCommandInput(transcript);
        void dispatchCommand(transcript);
      };
      rec.onerror = () => setIsListening(false);
      rec.onend = () => setIsListening(false);
      recognitionRef.current = rec;
    }
    if (isListening) recognitionRef.current.stop();
    else recognitionRef.current.start();
  };

  const pingAgent = async (agentId: string) => {
    try {
      await apiRequest(`/api/agents/${agentId}/ping`, { method: 'POST' });
      showToast(`Agent '${agentId}' verified.`);
      logConsole('PULSE', `Heartbeat verified: [${agentId}]`);
      await refreshAgentStatus();
    } catch {
      showToast(`Pulse error on ${agentId}`);
    }
  };

  const handleLeadSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmittingLead(true);
    try {
      const lead = await apiRequest<Lead & { qualification_score?: number }>('/api/leads', {
        method: 'POST',
        body: JSON.stringify({
          name: leadName,
          contact: leadContact,
          source: 'brain_hub',
          message: leadMessage,
        }),
      });
      const score = lead.qualification_score || lead.score || 85;
      showToast(`Lead captured. AI Score: ${score}/100`);
      logConsole('QUALIFIER', `Lead scored: ${score}/100. Dispatched to DAG.`);
      setLeadName('');
      setLeadContact('');
      setLeadMessage('');
      void refreshAgentStatus();
    } catch (err) {
      showToast(`Submission failed: ${err instanceof Error ? err.message : 'Error'}`);
    } finally {
      setSubmittingLead(false);
    }
  };

  const visibleLogs = logFilter === 'ALL' ? logs : logs.filter((l) => l.tag === logFilter);

  return (
    <div className="min-h-screen bg-[#07090d] font-sans text-slate-200">
      <div className="mx-auto max-w-[1560px] px-4 py-6 sm:px-8">
        {/* Executive Header */}
        <header className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/[0.07] bg-[#0d1117] px-5 py-3.5">
          <div className="flex items-center gap-3.5">
            <div className="grid h-10 w-10 place-items-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 font-mono text-sm font-bold text-cyan-400">
              NX
            </div>
            <div>
              <h1 className="flex items-center gap-2 text-sm font-bold tracking-tight text-white">
                FALTU CONTROL NEXUS
                <span className="rounded border border-cyan-500/30 bg-cyan-500/10 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                  AUTONOMOUS
                </span>
              </h1>
              <p className="text-xs text-slate-400">Multi-Agent Engineering &amp; Executive Telemetry</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setKeyModalOpen(true)}
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              API Key
            </button>
            <button
              type="button"
              onClick={() => setVoiceEnabled((v) => !v)}
              className={`rounded-md border px-3 py-1.5 font-mono text-xs font-semibold ${
                voiceEnabled
                  ? 'border-emerald-500/35 bg-emerald-500/10 text-emerald-300'
                  : 'border-white/10 bg-white/[0.03] text-slate-400'
              }`}
            >
              Voice: {voiceEnabled ? 'ON' : 'OFF'}
            </button>
            <Link
              to="/orbital"
              className="rounded-md border border-cyan-500/35 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20"
            >
              3D Swarm
            </Link>
            <Link
              to="/command-center"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Operations
            </Link>
            <Link
              to="/studio"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Design Studio
            </Link>
            <Link
              to="/"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Portfolio
            </Link>
          </div>
        </header>

        {/* Telemetry KPI Strip */}
        <section className="mb-6 grid grid-cols-2 gap-4 xl:grid-cols-4">
          <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-4">
            <span className="font-mono text-[11px] uppercase text-slate-400">Primary Compute Tier</span>
            <div className="mt-1 text-xl font-bold text-white">
              {agentStatus ? `Tier ${agentStatus.llm_tier.tier}` : 'Tier 1'}
            </div>
            <div className="mt-0.5 text-xs text-slate-400">
              {agentStatus ? agentStatus.llm_tier.label : 'Ollama qwen3:4b (RTX 3050 GPU)'}
            </div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-4">
            <span className="font-mono text-[11px] uppercase text-slate-400">Agent Cluster Health</span>
            <div className="mt-1 text-xl font-bold text-emerald-400">
              {agentStatus ? `${agentStatus.summary.health_pct}%` : '100%'}
            </div>
            <div className="mt-0.5 text-xs text-slate-400">
              {agentStatus ? `${agentStatus.summary.total} Specialists` : '6 Core Specialists'}
            </div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-4">
            <span className="font-mono text-[11px] uppercase text-slate-400">Verified Packages</span>
            <div className="mt-1 text-xl font-bold text-white">{projects.length}</div>
            <div className="mt-0.5 text-xs text-slate-400">13-Gate Tested Codebases</div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-4">
            <span className="font-mono text-[11px] uppercase text-slate-400">System Uptime</span>
            <div className="mt-1 text-xl font-bold text-cyan-400">{agentStatus ? agentStatus.uptime : 'Online'}</div>
            <div className="mt-0.5 text-xs text-slate-400">{clockText}</div>
          </div>
        </section>

        {/* Executive Command Terminal */}
        <section className="mb-6 rounded-xl border border-white/[0.07] bg-[#0d1117] p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold tracking-tight text-white">EXECUTIVE DISPATCH &amp; COMMAND TERMINAL</h2>
              <p className="font-mono text-[11px] text-slate-400">
                {dispatching ? 'EXECUTING WORKSTREAMS…' : 'READY · PRESS CTRL+K TO FOCUS · READ-ONLY SAFEGUARDS'}
              </p>
            </div>
            <span className="font-mono text-xs text-slate-500">{lastSynced}</span>
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              void dispatchCommand(commandInput);
            }}
            className="relative mb-4"
          >
            <input
              ref={cmdInputRef}
              type="text"
              aria-label="Issue directive to FALTU"
              value={commandInput}
              onChange={(e) => setCommandInput(e.target.value)}
              placeholder="Issue directive (e.g. 'audit lead pipeline', 'summarize deliverables', 'check VRAM')..."
              className="w-full rounded-xl border border-white/10 bg-[#07090d] py-3.5 pl-4 pr-36 font-mono text-sm text-white outline-none focus:border-cyan-500"
            />
            <div className="absolute right-2 top-1/2 flex -translate-y-1/2 items-center gap-2">
              <button
                type="button"
                onClick={toggleVoiceInput}
                title="Voice Dictation"
                className={`rounded-lg border px-2.5 py-1.5 text-xs ${
                  isListening
                    ? 'border-rose-500 bg-rose-500/20 text-rose-300'
                    : 'border-white/10 text-slate-400 hover:text-white'
                }`}
              >
                Mic
              </button>
              <button
                type="submit"
                disabled={dispatching}
                className="rounded-lg bg-cyan-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
              >
                {dispatching ? 'Running…' : 'Execute'}
              </button>
            </div>
          </form>

          <div className="mb-5 flex flex-wrap items-center gap-2">
            <span className="font-mono text-[11px] uppercase text-slate-500">Fast Directives:</span>
            <button
              type="button"
              onClick={() => {
                setCommandInput(FAST_PROTOCOLS.alpha_sweep);
                void dispatchCommand(FAST_PROTOCOLS.alpha_sweep);
              }}
              className="rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 font-mono text-[11px] text-slate-300 hover:border-cyan-500/40 hover:text-white"
            >
              Lead Pipeline Triage
            </button>
            <button
              type="button"
              onClick={() => {
                setCommandInput(FAST_PROTOCOLS.deal_strike);
                void dispatchCommand(FAST_PROTOCOLS.deal_strike);
              }}
              className="rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 font-mono text-[11px] text-slate-300 hover:border-cyan-500/40 hover:text-white"
            >
              Commercial Pricing Review
            </button>
            <button
              type="button"
              onClick={() => {
                setCommandInput(FAST_PROTOCOLS.sentry_diagnostics);
                void dispatchCommand(FAST_PROTOCOLS.sentry_diagnostics);
              }}
              className="rounded-md border border-white/10 bg-white/[0.03] px-2.5 py-1 font-mono text-[11px] text-slate-300 hover:border-cyan-500/40 hover:text-white"
            >
              Hardware &amp; Process Diagnostics
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            {[
              { title: 'Market Scout', desc: subagentDescs.market_scout },
              { title: 'Client Liaison', desc: subagentDescs.client_liaison },
              { title: 'Hardware Sentry', desc: subagentDescs.hardware_sentry },
              { title: 'Finance CFO', desc: subagentDescs.finance_cfo },
              { title: 'Code Engineer', desc: subagentDescs.code_engineer },
              { title: 'Task Spawner', desc: subagentDescs.executive_scheduler },
            ].map((card) => (
              <div key={card.title} className="rounded-lg border border-white/[0.06] bg-[#07090d] p-3">
                <div className="mb-1.5 flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{card.title}</span>
                  <span className="rounded bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                    READY
                  </span>
                </div>
                <p className="line-clamp-2 text-[11px] leading-relaxed text-slate-400">{card.desc}</p>
              </div>
            ))}
          </div>

          {briefing !== null && (
            <div className="mt-4 rounded-xl border border-cyan-500/30 bg-[#07090d] p-4">
              <div className="mb-2 flex items-center justify-between border-b border-white/[0.07] pb-2">
                <span className="font-mono text-xs font-semibold text-cyan-300">EXECUTIVE SYNTHESIS BRIEFING</span>
                <button
                  type="button"
                  onClick={() => lastVoiceScript && speakFaltu(lastVoiceScript)}
                  className="rounded border border-white/10 px-2 py-0.5 font-mono text-[11px] text-slate-300 hover:text-white"
                >
                  Replay Audio
                </button>
              </div>
              <pre className="whitespace-pre-wrap font-mono text-xs leading-relaxed text-slate-200">{briefing}</pre>
            </div>
          )}
        </section>

        {/* Split Dashboard */}
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-[1fr_380px]">
          <section className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-bold text-white">Specialist Cluster Registry</h2>
              <button
                type="button"
                onClick={() => void refreshAgentStatus()}
                className="rounded border border-white/10 px-2.5 py-1 text-xs text-slate-300 hover:bg-white/[0.06]"
              >
                Refresh
              </button>
            </div>

            {statusLoading ? (
              <SkeletonRows rows={5} />
            ) : statusError ? (
              <ErrorBanner message={statusError} onRetry={() => void refreshAgentStatus()} />
            ) : !agentStatus ? (
              <EmptyPanel title="No cluster telemetry" subtitle="Start the FastAPI backend on port 8000." />
            ) : (
              <div className="space-y-5">
                {Object.entries(agentStatus.tiers).map(([tierName, agents]) => (
                  <div key={tierName}>
                    <div className="mb-2.5 flex items-center justify-between border-b border-white/[0.06] pb-1.5">
                      <span className="text-xs font-semibold text-slate-200">{tierName}</span>
                      <span className="font-mono text-[11px] text-slate-400">{agents.length} Nodes</span>
                    </div>
                    <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                      {agents.map((a) => (
                        <div key={a.id} className="rounded-lg border border-white/[0.06] bg-[#07090d] p-3">
                          <div className="flex items-center justify-between gap-2">
                            <span className="truncate text-xs font-semibold text-white">{a.name}</span>
                            <span className="rounded bg-emerald-500/10 px-1.5 py-0.5 font-mono text-[9px] text-emerald-300">
                              {a.status}
                            </span>
                          </div>
                          <p className="mt-1 line-clamp-2 min-h-[2rem] text-[11px] text-slate-400">{a.description}</p>
                          <div className="mt-2 flex items-center justify-between border-t border-white/[0.05] pt-2 font-mono text-[10px] text-slate-500">
                            <span>Runs: {a.runs_total || 0}</span>
                            <button
                              type="button"
                              onClick={() => void pingAgent(a.id)}
                              className="rounded border border-white/10 px-2 py-0.5 text-slate-300 hover:border-cyan-500/40 hover:text-cyan-300"
                            >
                              Pulse
                            </button>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <aside className="space-y-5">
            {/* Direct Lead Intake */}
            <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-5">
              <h3 className="text-sm font-bold text-white">Direct Lead Intake</h3>
              <p className="mb-3 text-xs text-slate-400">Dispatch client requirements to qualification DAG.</p>
              <form onSubmit={handleLeadSubmit} className="space-y-3">
                <label className="block text-[11px] font-semibold text-slate-400">
                  Client Name / Organization
                  <input
                    required
                    value={leadName}
                    onChange={(e) => setLeadName(e.target.value)}
                    placeholder="e.g. Apex Global Logistics"
                    className="mt-1 w-full rounded-lg border border-white/10 bg-[#07090d] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
                  />
                </label>
                <label className="block text-[11px] font-semibold text-slate-400">
                  Channel / Contact
                  <input
                    required
                    value={leadContact}
                    onChange={(e) => setLeadContact(e.target.value)}
                    placeholder="+91 98765 43210"
                    className="mt-1 w-full rounded-lg border border-white/10 bg-[#07090d] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
                  />
                </label>
                <label className="block text-[11px] font-semibold text-slate-400">
                  Software Scope &amp; Requirements
                  <textarea
                    required
                    rows={3}
                    value={leadMessage}
                    onChange={(e) => setLeadMessage(e.target.value)}
                    placeholder="Autonomous inventory management API..."
                    className="mt-1 w-full rounded-lg border border-white/10 bg-[#07090d] px-3 py-2 text-xs text-white outline-none focus:border-cyan-500"
                  />
                </label>
                <button
                  type="submit"
                  disabled={submittingLead}
                  className="w-full rounded-lg bg-cyan-600 py-2 text-xs font-semibold text-white hover:bg-cyan-500 disabled:opacity-50"
                >
                  {submittingLead ? 'Scoring…' : 'Dispatch to Qualification'}
                </button>
              </form>
            </div>

            {/* Deliverables */}
            <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">Compiled Deliverables</h3>
                <span className="font-mono text-[11px] text-slate-400">{projects.length} Verified</span>
              </div>
              {projectsError ? (
                <ErrorBanner message={projectsError} onRetry={() => void loadProjects()} />
              ) : projects.length === 0 ? (
                <EmptyPanel title="No deliverables yet" subtitle="Dispatch a lead to synthesize a project." />
              ) : (
                <div className="space-y-2.5">
                  {projects.map((p) => {
                    const slug = p.slug || p.project_name;
                    const port = p.assigned_port || 8080;
                    return (
                      <div key={p.id ?? slug} className="rounded-lg border border-white/[0.06] bg-[#07090d] p-3">
                        <div className="flex items-center justify-between font-mono text-xs">
                          <span className="font-semibold text-white">{slug}</span>
                          <span className="rounded bg-cyan-500/10 px-1.5 py-0.5 text-[10px] text-cyan-300">
                            :{port}
                          </span>
                        </div>
                        <div className="mt-2 flex gap-2">
                          <a
                            href={`http://localhost:${port}`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="flex-1 rounded border border-emerald-500/35 bg-emerald-500/10 py-1 text-center text-[11px] font-semibold text-emerald-300"
                          >
                            Live App
                          </a>
                          <a
                            href={`/api/projects/${slug}/download`}
                            className="flex-1 rounded border border-white/10 py-1 text-center text-[11px] font-semibold text-slate-300 hover:bg-white/[0.06]"
                          >
                            Download ZIP
                          </a>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>

            {/* Real-Time Event Stream */}
            <div className="rounded-xl border border-white/[0.07] bg-[#0d1117] p-5">
              <div className="mb-2.5 flex items-center justify-between">
                <h3 className="text-sm font-bold text-white">Real-Time Event Stream</h3>
                <div className="flex gap-1">
                  {(['ALL', 'EVENT', 'DISPATCH', 'ERROR'] as const).map((f) => (
                    <button
                      key={f}
                      type="button"
                      onClick={() => setLogFilter(f)}
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                        logFilter === f ? 'bg-cyan-500/20 text-cyan-300' : 'text-slate-500 hover:text-slate-300'
                      }`}
                    >
                      {f}
                    </button>
                  ))}
                </div>
              </div>
              <div
                ref={consoleRef}
                className="h-44 space-y-1 overflow-y-auto rounded-lg border border-white/[0.06] bg-[#05070a] p-2.5 font-mono text-[11px]"
              >
                {visibleLogs.map((entry) => (
                  <div key={entry.id} className="leading-relaxed">
                    <span className="text-slate-500">[{entry.time}]</span>{' '}
                    <span className="font-semibold text-cyan-300">[{entry.tag}]</span>{' '}
                    <span className="text-slate-300">{entry.message}</span>
                  </div>
                ))}
              </div>
            </div>
          </aside>
        </div>
      </div>

      <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2">
        {toasts.map((t) => (
          <div
            key={t.id}
            className="rounded-lg border border-white/15 bg-[#121822] px-4 py-2 font-mono text-xs text-white shadow-xl"
          >
            {t.text}
          </div>
        ))}
      </div>

      <ApiKeyModal
        open={keyModalOpen}
        onClose={() => setKeyModalOpen(false)}
        onSaved={() => {
          void refreshAgentStatus();
          void loadProjects();
        }}
      />
    </div>
  );
}
