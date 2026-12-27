import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ApiKeyModal } from '../components/ApiKeyModal';
import { EmptyPanel, ErrorBanner } from '../components/StateViews';
import { apiDownloadBlob, apiRequest, getApiBase, getAuthHeaders } from '../services/apiClient';
import type { DotSpec, Lead, ProjectDeliverable, SystemStats, WsNotification } from '../types/api';

type StudioTab = 'demo' | 'pipeline' | 'deliverables' | 'design-studio';

interface PresetSpec {
  key: string;
  title: string;
  subtitle: string;
  botName: string;
  clientName: string;
  company: string;
  budget: string;
  timeline: string;
  customerInquiry: string;
}

const PRESETS: PresetSpec[] = [
  {
    key: 'real_estate',
    title: 'Commercial Real Estate',
    subtitle: 'Inbound Lead',
    botName: 'Real Estate Concierge',
    clientName: 'Commercial Realty Prospect',
    company: 'Metropolitan Properties',
    budget: '₹75,000',
    timeline: 'Within 7 days',
    customerInquiry:
      'We receive dozens of inquiries daily for 3BHK and 4BHK apartments. We need an automated bot to qualify buyer budgets, share brochures, and schedule site visits. Budget is around 75k.',
  },
  {
    key: 'coaching',
    title: 'EdTech Academy',
    subtitle: 'Scheduling Platform',
    botName: 'Admissions Concierge',
    clientName: 'EdTech Admissions Lead',
    company: 'Apex Education Group',
    budget: '₹45,000',
    timeline: 'Immediate',
    customerInquiry:
      'Admissions for our entrance exam crash courses are starting. We need an automated lead intake to score student marks, calculate scholarship discounts, and send fee proposals. Budget is around 45k.',
  },
  {
    key: 'clinic',
    title: 'Healthcare Clinic',
    subtitle: 'Patient Appointments',
    botName: 'Healthcare Booking Concierge',
    clientName: 'Healthcare Lead',
    company: 'CityCare Medical Centre',
    budget: '₹35,000',
    timeline: 'Immediate',
    customerInquiry:
      'We are missing patient calls after 8 PM. We need an automated WhatsApp system to book dental and medical consults, send appointment reminders, and sync with doctor calendars. Budget is around 35k.',
  },
  {
    key: 'ecommerce',
    title: 'D2C Brand',
    subtitle: 'Order Reconciliation',
    botName: 'E-Commerce Concierge',
    clientName: 'Retail Brand Manager',
    company: 'UrbanCraft Direct',
    budget: '₹60,000',
    timeline: 'Immediate',
    customerInquiry:
      'We have high abandoned cart rates on Shopify. We want an automated WhatsApp recovery workflow that sends personalized discount vouchers to buyers who drop off at checkout. Budget around 60k.',
  },
];

const DESIGN_DOTS_META: Record<string, { label: string; subtitle: string; tags: string[] }> = {
  frontend: {
    label: 'FrontendDot',
    subtitle: 'Master UI Orchestrator — 8-Phase Build Protocol',
    tags: ['React', 'Tailwind', '6 States', 'Contrast Audit'],
  },
  web_design: {
    label: 'WebDesignDot',
    subtitle: 'Design Systems & Domain-Authentic Palettes',
    tags: ['OKLCH', 'Typography', 'Tokens'],
  },
  unslop: {
    label: 'UnslopDot',
    subtitle: '9-Pass AST & CSS Anti-AI-Slop Cleaner',
    tags: ['Spacing', 'Color', 'Layout', 'Motion'],
  },
  design_critic: {
    label: 'DesignCriticDot',
    subtitle: 'UX/UI Critic & 100-Point Visual Audit',
    tags: ['Contrast', 'Hierarchy', 'Audit'],
  },
  qa: {
    label: 'QALeadDot',
    subtitle: 'Playwright Headless Browser QA',
    tags: ['E2E', 'Multi-Viewport', 'Console Zero'],
  },
};

function extractHtmlDocument(text: string): string | null {
  const docMatch = text.match(/<!DOCTYPE html[\s\S]*<\/html>/i);
  if (docMatch) return docMatch[0];
  const fenceMatch = text.match(/```html\n([\s\S]*?)\n```/i);
  if (fenceMatch) return fenceMatch[1];
  return null;
}

export default function DesignStudioPage() {
  const [activeTab, setActiveTab] = useState<StudioTab>('demo');
  const [keyModalOpen, setKeyModalOpen] = useState(false);

  const [stats, setStats] = useState<SystemStats | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [projects, setProjects] = useState<ProjectDeliverable[]>([]);

  const [activePreset, setActivePreset] = useState<string | null>(null);
  const [simBotName, setSimBotName] = useState('FALTU Concierge');
  const [simMessages, setSimMessages] = useState<Array<{ dir: 'incoming' | 'outgoing'; text: string; time: string }>>([
    {
      dir: 'incoming',
      text: 'Hello. Welcome to the automated service concierge. Send your business requirement or select an industry preset above to initiate qualification.',
      time: '14:15',
    },
  ]);
  const [simInput, setSimInput] = useState('');
  const [radarLead, setRadarLead] = useState<Lead | null>(null);
  const [radarLoading, setRadarLoading] = useState(false);
  const [radarInfo, setRadarInfo] = useState({ name: '—', company: '—', budget: '—', timeline: '—' });

  const [dots, setDots] = useState<DotSpec[]>([]);
  const [dotsError, setDotsError] = useState<string | null>(null);
  const [selectedDot, setSelectedDot] = useState('frontend');
  const [taskInput, setTaskInput] = useState('');
  const [unslopInput, setUnslopInput] = useState('');
  const [workingDot, setWorkingDot] = useState<string | null>(null);
  const [dotOutput, setDotOutput] = useState<string | null>(null);
  const [dotOutputError, setDotOutputError] = useState(false);
  const [previewHtml, setPreviewHtml] = useState<string | null>(null);
  const [previewWidth, setPreviewWidth] = useState<string>('100%');
  const [fileModal, setFileModal] = useState<{ name: string; content: string; size: number } | null>(null);

  const pollTimerRef = useRef<number | null>(null);
  const delivTimerRef = useRef<number | null>(null);

  const loadStats = useCallback(async () => {
    try {
      setStats(await apiRequest<SystemStats>('/api/stats'));
    } catch {
      // non-fatal
    }
  }, []);

  const loadLeads = useCallback(async () => {
    try {
      setLeads(await apiRequest<Lead[]>('/api/leads'));
    } catch {
      // non-fatal
    }
  }, []);

  const loadDeliverables = useCallback(async () => {
    try {
      const data = await apiRequest<ProjectDeliverable[]>('/api/projects');
      setProjects(data);
      if (data.some((p) => p.status === 'BUILDING')) {
        if (delivTimerRef.current !== null) window.clearTimeout(delivTimerRef.current);
        delivTimerRef.current = window.setTimeout(() => void loadDeliverables(), 2500);
      }
    } catch {
      // non-fatal
    }
  }, []);

  const loadDotsList = useCallback(async () => {
    setDotsError(null);
    try {
      const data = await apiRequest<DotSpec[] | { dots?: DotSpec[] }>('/api/dots');
      const list: DotSpec[] = Array.isArray(data) ? data : Array.isArray(data.dots) ? data.dots : [];
      const designNames = new Set(Object.keys(DESIGN_DOTS_META));
      setDots(list.filter((d) => designNames.has(d.name)));
    } catch (err) {
      setDotsError(
        `Could not load Dots: ${err instanceof Error ? err.message : 'Error'}. Is the backend running on port 8000?`
      );
    }
  }, []);

  useEffect(() => {
    void loadStats();
    void loadLeads();
    void loadDeliverables();

    let ws: WebSocket | null = null;
    let reconnectId: number | null = null;
    let cancelled = false;
    const connect = () => {
      if (cancelled) return;
      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      ws = new WebSocket(`${proto}//${window.location.host}/ws/notifications`);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(String(ev.data)) as WsNotification;
          if (msg.type === 'LEAD_SCORED' || msg.type === 'BUILD_COMPLETED' || msg.type === 'LEAD_CREATED') {
            void loadStats();
            void loadLeads();
            void loadDeliverables();
          }
        } catch {
          // ignore
        }
      };
      ws.onclose = () => {
        if (!cancelled) reconnectId = window.setTimeout(connect, 3000);
      };
    };
    connect();

    return () => {
      cancelled = true;
      if (reconnectId !== null) window.clearTimeout(reconnectId);
      if (pollTimerRef.current !== null) window.clearTimeout(pollTimerRef.current);
      if (delivTimerRef.current !== null) window.clearTimeout(delivTimerRef.current);
      ws?.close();
    };
  }, [loadStats, loadLeads, loadDeliverables]);

  const pollLeadUntilScored = useCallback(
    async (leadId: number, attempt = 0) => {
      if (attempt > 20) {
        setRadarLoading(false);
        return;
      }
      try {
        const lead = await apiRequest<Lead>(`/api/leads/${leadId}`);
        if (lead.score > 0) {
          setRadarLead(lead);
          setRadarLoading(false);
          if (!lead.plan) {
            await apiRequest(`/api/leads/${leadId}/generate-plan`, { method: 'POST' }).catch(() => {});
          }
          void loadStats();
          void loadLeads();
          return;
        }
      } catch {
        // retry
      }
      pollTimerRef.current = window.setTimeout(() => void pollLeadUntilScored(leadId, attempt + 1), 2000);
    },
    [loadStats, loadLeads]
  );

  const handlePreset = async (p: PresetSpec) => {
    setActivePreset(p.key);
    setSimBotName(p.botName);
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setSimMessages([
      { dir: 'incoming', text: 'Hello! Welcome to our automated business concierge. How can we help you today?', time: now },
      { dir: 'outgoing', text: p.customerInquiry, time: now },
      { dir: 'incoming', text: '⚡ Analyzing requirement with Qwen3 4B on local GPU...', time: now },
    ]);
    setRadarInfo({ name: p.clientName, company: p.company, budget: p.budget, timeline: p.timeline });
    setRadarLead(null);
    setRadarLoading(true);
    try {
      const lead = await apiRequest<Lead>('/api/leads', {
        method: 'POST',
        body: JSON.stringify({
          name: p.clientName,
          company: p.company,
          requirement: p.customerInquiry,
          budget: p.budget,
          timeline: p.timeline,
          source: 'whatsapp',
        }),
      });
      void pollLeadUntilScored(lead.id);
    } catch {
      setRadarLoading(false);
    }
  };

  const handlePhoneSend = async (e: FormEvent) => {
    e.preventDefault();
    const text = simInput.trim();
    if (!text) return;
    setSimInput('');
    const now = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    setSimMessages((prev) => [
      ...prev,
      { dir: 'outgoing', text, time: now },
      { dir: 'incoming', text: '⚡ Analyzing requirement with Qwen3 4B on local GPU...', time: now },
    ]);
    setRadarInfo({ name: 'Live Simulator Lead', company: 'Interactive Session', budget: 'Flexible', timeline: 'Immediate' });
    setRadarLead(null);
    setRadarLoading(true);
    try {
      const lead = await apiRequest<Lead>('/api/leads', {
        method: 'POST',
        body: JSON.stringify({
          name: 'Live Simulator Lead',
          company: 'Interactive Session',
          requirement: text,
          source: 'whatsapp',
        }),
      });
      void pollLeadUntilScored(lead.id);
    } catch {
      setRadarLoading(false);
    }
  };

  const callDot = async (dotName: string, message: string) => {
    setWorkingDot(dotName);
    setDotOutputError(false);
    setDotOutput(`Dispatching to ${DESIGN_DOTS_META[dotName]?.label || dotName}…`);
    try {
      const res = await fetch(`${getApiBase()}/api/dots/${dotName}/dispatch`, {
        method: 'POST',
        headers: getAuthHeaders({ 'Content-Type': 'application/json' }),
        body: JSON.stringify({ message }),
      });
      if (!res.ok) {
        const errText = await res.text();
        throw new Error(`HTTP ${res.status}: ${errText.slice(0, 200)}`);
      }
      const contentType = res.headers.get('Content-Type') || '';
      if (contentType.includes('text/event-stream') && res.body) {
        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let accumulated = '';
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;
          const chunk = decoder.decode(value, { stream: true });
          for (const line of chunk.split('\n')) {
            if (line.startsWith('data: ')) {
              const payload = line.slice(6).trim();
              if (payload === '[DONE]') break;
              try {
                const parsed = JSON.parse(payload) as { content?: string; text?: string; delta?: string };
                accumulated += parsed.content || parsed.text || parsed.delta || '';
              } catch {
                accumulated += payload;
              }
              setDotOutput(accumulated);
            }
          }
        }
        const html = extractHtmlDocument(accumulated);
        if (html) setPreviewHtml(html);
      } else {
        const data = (await res.json()) as Record<string, unknown>;
        const output = String(data.result || data.response || data.output || data.message || JSON.stringify(data, null, 2));
        setDotOutput(output);
        const html = extractHtmlDocument(output);
        if (html) setPreviewHtml(html);
      }
    } catch (err) {
      setDotOutputError(true);
      setDotOutput(
        `⚠ Dispatch failed: ${err instanceof Error ? err.message : 'Error'}\n\nMake sure the FALTU backend is running on port 8000.`
      );
    } finally {
      setWorkingDot(null);
    }
  };

  const openFilePreview = async (buildId: number, fileName: string) => {
    try {
      const res = await apiRequest<{ content?: string } | string>(
        `/api/projects/${buildId}/file?file_name=${encodeURIComponent(fileName)}`
      );
      const content = typeof res === 'string' ? res : res.content || JSON.stringify(res, null, 2);
      setFileModal({ name: fileName, content, size: content.length });
    } catch {
      // ignore
    }
  };

  const downloadProjectZip = async (buildId: number) => {
    try {
      const blob = await apiDownloadBlob(`/api/projects/${buildId}/download-zip`);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `project-${buildId}.zip`;
      a.click();
      URL.revokeObjectURL(url);
    } catch {
      // ignore
    }
  };

  const pendingApprovals = leads.filter((l) => l.plan && (l.status === 'PLAN_PENDING' || l.status === 'PLAN_APPROVED'));

  return (
    <div className="min-h-screen bg-[#0a0b0e] font-sans text-slate-200">
      <div className="mx-auto max-w-[1540px] px-4 py-6 sm:px-8">
        <header className="mb-6 flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/[0.08] bg-[#12141a] px-5 py-3.5">
          <div className="flex items-center gap-3">
            <div className="grid h-9 w-9 place-items-center rounded-lg border border-amber-500/35 bg-amber-500/10 font-mono text-sm font-bold text-amber-400">
              DS
            </div>
            <div>
              <h1 className="text-sm font-bold text-white">FALTU Workbench &amp; Design Studio</h1>
              <p className="text-xs text-slate-400">Live Pitch Simulator · Pipeline · Frontend Engineering Dots</p>
            </div>
          </div>

          <nav className="flex flex-wrap gap-1.5">
            {(
              [
                { id: 'demo', label: 'Simulator & Pitch' },
                { id: 'pipeline', label: `Pipeline (${pendingApprovals.length})` },
                { id: 'deliverables', label: `Deliverables (${projects.length})` },
                { id: 'design-studio', label: 'Design Studio' },
              ] as const
            ).map((tab) => (
              <button
                key={tab.id}
                type="button"
                onClick={() => {
                  setActiveTab(tab.id);
                  if (tab.id === 'pipeline') void loadLeads();
                  if (tab.id === 'deliverables') void loadDeliverables();
                  if (tab.id === 'design-studio') void loadDotsList();
                }}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                  activeTab === tab.id
                    ? 'border border-amber-500/40 bg-amber-500/15 text-amber-300'
                    : 'border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </nav>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setKeyModalOpen(true)}
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]"
            >
              API Key
            </button>
            <Link to="/command-center" className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]">
              Operations
            </Link>
            <Link to="/brain" className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]">
              Brain Hub
            </Link>
            <Link to="/orbital" className="rounded-md border border-amber-500/35 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20">
              3D Swarm
            </Link>
          </div>
        </header>

        {/* KPI Strip */}
        <section className="mb-6 grid grid-cols-2 gap-3.5 lg:grid-cols-5">
          <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
            <span className="font-mono text-[10px] uppercase text-slate-400">Total Leads</span>
            <div className="mt-1 text-xl font-bold text-white">{stats?.total_leads ?? 0}</div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
            <span className="font-mono text-[10px] uppercase text-slate-400">High-Intent</span>
            <div className="mt-1 text-xl font-bold text-rose-400">{stats?.hot_deals ?? 0}</div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
            <span className="font-mono text-[10px] uppercase text-slate-400">Approval Queue</span>
            <div className="mt-1 text-xl font-bold text-amber-400">{stats?.pending_approvals ?? 0}</div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
            <span className="font-mono text-[10px] uppercase text-slate-400">Verified Builds</span>
            <div className="mt-1 text-xl font-bold text-emerald-400">{stats?.built_projects ?? 0}</div>
          </div>
          <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
            <span className="font-mono text-[10px] uppercase text-slate-400">Pipeline Value</span>
            <div className="mt-1 text-xl font-bold text-cyan-400">
              ₹{(stats?.pipeline_value_inr ?? 0).toLocaleString()}
            </div>
          </div>
        </section>

        {activeTab === 'demo' && (
          <section className="space-y-5">
            <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4">
              <span className="font-mono text-[10px] font-bold uppercase tracking-wider text-amber-400">
                Industry Scenarios
              </span>
              <div className="mt-2.5 flex flex-wrap gap-2">
                {PRESETS.map((p) => (
                  <button
                    key={p.key}
                    type="button"
                    onClick={() => void handlePreset(p)}
                    className={`rounded-lg border px-3 py-1.5 text-xs transition ${
                      activePreset === p.key
                        ? 'border-amber-500/50 bg-amber-500/15 text-amber-200'
                        : 'border-white/10 bg-[#0a0b0e] text-slate-300 hover:border-white/25'
                    }`}
                  >
                    <strong>{p.title}</strong> · {p.subtitle}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-1 gap-6 lg:grid-cols-[360px_1fr]">
              <div className="overflow-hidden rounded-2xl border border-white/15 bg-[#0e1419] shadow-2xl">
                <div className="bg-[#075e54] px-4 py-3 text-white">
                  <div className="text-sm font-bold">{simBotName}</div>
                  <div className="text-[11px] opacity-80">Online · Automated Qualification</div>
                </div>
                <div className="flex h-80 flex-col gap-2.5 overflow-y-auto bg-[#0b141a] p-3.5">
                  {simMessages.map((m, idx) => (
                    <div
                      key={idx}
                      className={`max-w-[85%] rounded-lg px-3 py-2 text-xs leading-relaxed ${
                        m.dir === 'incoming'
                          ? 'self-start bg-[#202c33] text-slate-100'
                          : 'self-end bg-[#005c4b] text-white'
                      }`}
                    >
                      <p>{m.text}</p>
                      <span className="mt-1 block text-right text-[10px] opacity-60">{m.time}</span>
                    </div>
                  ))}
                </div>
                <form onSubmit={handlePhoneSend} className="flex gap-2 bg-[#202c33] p-2.5">
                  <input
                    type="text"
                    value={simInput}
                    onChange={(e) => setSimInput(e.target.value)}
                    placeholder="Type customer requirement..."
                    className="flex-1 rounded-lg bg-[#2a3942] px-3 py-1.5 text-xs text-white outline-none"
                    required
                  />
                  <button type="submit" className="rounded-lg bg-[#00a884] px-3 py-1.5 text-xs font-semibold text-white">
                    Send
                  </button>
                </form>
              </div>

              <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-bold text-amber-400">REAL-TIME QUALIFICATION RADAR</span>
                  <span className="rounded-full border border-white/10 bg-black/30 px-3 py-1 font-mono text-xs">
                    {radarLoading
                      ? '⚡ QUALIFYING (QWEN3 4B)...'
                      : radarLead
                        ? `${radarLead.score}/100 ${radarLead.temperature}`
                        : 'Awaiting Inbound Prospect'}
                  </span>
                </div>

                <div className="mb-4 grid grid-cols-2 gap-3 rounded-lg border border-white/[0.06] bg-[#0a0b0e] p-3.5 text-xs">
                  <div>
                    <span className="block font-mono text-[10px] text-slate-500">PROSPECT</span>
                    <strong className="text-white">{radarInfo.name}</strong>
                  </div>
                  <div>
                    <span className="block font-mono text-[10px] text-slate-500">ORGANIZATION</span>
                    <strong className="text-white">{radarInfo.company}</strong>
                  </div>
                  <div>
                    <span className="block font-mono text-[10px] text-slate-500">BUDGET</span>
                    <strong className="text-emerald-400">{radarInfo.budget}</strong>
                  </div>
                  <div>
                    <span className="block font-mono text-[10px] text-slate-500">TIMELINE</span>
                    <strong className="text-amber-400">{radarInfo.timeline}</strong>
                  </div>
                </div>

                <p className="mb-4 text-xs leading-relaxed text-slate-300">
                  {radarLoading
                    ? 'Local LLM (Qwen3 4B) is performing commercial intent analysis...'
                    : radarLead?.ai_rationale ||
                      'Submit an inquiry through the phone simulator to trigger local qualification.'}
                </p>

                <div className="rounded-lg border border-white/[0.06] bg-[#0a0b0e] p-3.5">
                  <div className="mb-1.5 text-xs font-bold text-white">
                    {radarLead?.plan?.title || 'Deliverable Blueprint'}
                  </div>
                  <ul className="list-disc space-y-1 pl-4 text-xs text-slate-400">
                    {radarLead?.plan?.core_features?.length ? (
                      radarLead.plan.core_features.map((f, i) => <li key={i}>{f}</li>)
                    ) : (
                      <li>Architecture breakdown generated upon qualification</li>
                    )}
                  </ul>
                </div>
              </div>
            </div>
          </section>
        )}

        {activeTab === 'pipeline' && (
          <section className="space-y-3.5">
            {pendingApprovals.length === 0 ? (
              <EmptyPanel title="No pending deals in approval queue" />
            ) : (
              pendingApprovals.map((l) => (
                <div key={l.id} className="rounded-xl border border-white/[0.07] bg-[#12141a] p-5">
                  <div className="flex items-start justify-between gap-4">
                    <div>
                      <h3 className="text-sm font-bold text-white">{l.plan?.title || 'Implementation Plan'}</h3>
                      <p className="text-xs text-slate-400">
                        {l.name} · {l.company || 'Direct Client'} · {l.budget || 'Flexible'}
                      </p>
                    </div>
                    <span className="rounded bg-white/10 px-2 py-0.5 font-mono text-[11px]">{l.status}</span>
                  </div>
                  <div className="mt-3 flex gap-2">
                    {l.status === 'PLAN_PENDING' ? (
                      <>
                        <button
                          type="button"
                          onClick={async () => {
                            await apiRequest(`/api/approvals/${l.id}/plan`, {
                              method: 'POST',
                              body: JSON.stringify({ decision: 'APPROVED', feedback: '' }),
                            });
                            void loadLeads();
                          }}
                          className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
                        >
                          Approve Scope
                        </button>
                        <button
                          type="button"
                          onClick={async () => {
                            await apiRequest(`/api/approvals/${l.id}/plan`, {
                              method: 'POST',
                              body: JSON.stringify({ decision: 'REJECTED', feedback: 'Rejected in studio' }),
                            });
                            void loadLeads();
                          }}
                          className="rounded-lg border border-rose-500/35 px-3 py-1.5 text-xs text-rose-300"
                        >
                          Reject
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        onClick={async () => {
                          await apiRequest(`/api/approvals/${l.id}/build`, { method: 'POST', body: '{}' });
                          setActiveTab('deliverables');
                          void loadDeliverables();
                        }}
                        className="rounded-lg bg-amber-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Authorize Build
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </section>
        )}

        {activeTab === 'deliverables' && (
          <section className="grid gap-4 md:grid-cols-2">
            {projects.length === 0 ? (
              <div className="col-span-full">
                <EmptyPanel title="No turnkey deliverables built yet" />
              </div>
            ) : (
              projects.map((p) => (
                <div key={p.id} className="rounded-xl border border-white/[0.07] bg-[#12141a] p-5">
                  <div className="flex items-start justify-between">
                    <div>
                      <h3 className="text-sm font-bold text-white">{p.project_name}</h3>
                      <p className="font-mono text-[11px] text-slate-400">{p.project_path}</p>
                    </div>
                    <span className="rounded bg-emerald-500/15 px-2 py-0.5 font-mono text-[11px] text-emerald-300">
                      {p.status} · {p.progress_percent}%
                    </span>
                  </div>
                  {p.files?.length ? (
                    <div className="mt-3 flex flex-wrap gap-1.5">
                      {p.files.map((fname) => (
                        <button
                          key={fname}
                          type="button"
                          onClick={() => void openFilePreview(p.id, fname)}
                          className="rounded border border-white/10 bg-black/30 px-2 py-0.5 font-mono text-[11px] text-slate-300 hover:border-amber-400"
                        >
                          {fname}
                        </button>
                      ))}
                    </div>
                  ) : null}
                  <div className="mt-3 flex gap-2">
                    {['COMPLETED', 'VERIFIED'].includes(p.status) && (
                      <button
                        type="button"
                        onClick={() => void downloadProjectZip(p.id)}
                        className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        Download ZIP
                      </button>
                    )}
                  </div>
                </div>
              ))
            )}
          </section>
        )}

        {activeTab === 'design-studio' && (
          <section className="space-y-5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-base font-bold text-white">Frontend Engineering Workbench</h2>
                <p className="text-xs text-slate-400">
                  Dispatch tasks to FrontendDot, WebDesignDot, UnslopDot, DesignCriticDot, and QALeadDot.
                </p>
              </div>
              <button
                type="button"
                onClick={() => void loadDotsList()}
                className="rounded-lg border border-amber-500/35 bg-amber-500/15 px-3 py-1.5 text-xs font-semibold text-amber-300"
              >
                Refresh Dots
              </button>
            </div>

            {dotsError ? (
              <ErrorBanner message={dotsError} onRetry={() => void loadDotsList()} />
            ) : (
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
                {dots.map((dot) => {
                  const meta = DESIGN_DOTS_META[dot.name] || { label: dot.name, subtitle: dot.title || '', tags: [] };
                  return (
                    <div
                      key={dot.name}
                      className={`rounded-xl border bg-[#12141a] p-3.5 ${
                        workingDot === dot.name ? 'border-amber-400' : 'border-white/[0.07]'
                      }`}
                    >
                      <div className="text-xs font-bold text-white">{meta.label}</div>
                      <div className="mt-0.5 text-[11px] text-slate-400">{meta.subtitle}</div>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedDot(dot.name);
                          if (taskInput.trim()) void callDot(dot.name, taskInput.trim());
                        }}
                        className="mt-2.5 rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] font-medium text-amber-300"
                      >
                        Select →
                      </button>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Split Workbench: Left Dispatcher / Right Output & Live Preview */}
            <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
              <div className="space-y-4">
                <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4 space-y-3">
                  <div className="grid grid-cols-1 gap-3 sm:grid-cols-[200px_1fr]">
                    <label className="block text-[11px] font-semibold text-slate-400">
                      Dot
                      <select
                        value={selectedDot}
                        onChange={(e) => setSelectedDot(e.target.value)}
                        className="mt-1 w-full rounded-lg border border-white/10 bg-[#0a0b0e] px-2.5 py-2 text-xs text-white"
                      >
                        <option value="frontend">FrontendDot</option>
                        <option value="web_design">WebDesignDot</option>
                        <option value="unslop">UnslopDot</option>
                        <option value="design_critic">DesignCriticDot</option>
                        <option value="qa">QALeadDot</option>
                      </select>
                    </label>
                    <label className="block text-[11px] font-semibold text-slate-400">
                      Task Description
                      <input
                        type="text"
                        value={taskInput}
                        onChange={(e) => setTaskInput(e.target.value)}
                        placeholder="Build a lead triage table with all 6 states..."
                        className="mt-1 w-full rounded-lg border border-white/10 bg-[#0a0b0e] px-3 py-2 text-xs text-white"
                      />
                    </label>
                  </div>
                  <div className="flex gap-2">
                    <button
                      type="button"
                      onClick={() => taskInput.trim() && void callDot(selectedDot, taskInput.trim())}
                      className="rounded-lg bg-amber-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-500"
                    >
                      Dispatch to Dot
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setDotOutput(null);
                        setPreviewHtml(null);
                      }}
                      className="rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-300"
                    >
                      Clear
                    </button>
                  </div>
                </div>

                <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-4 space-y-3">
                  <label className="block text-[11px] font-semibold text-slate-400">
                    Unslop 9-Pass HTML Input
                    <textarea
                      rows={5}
                      value={unslopInput}
                      onChange={(e) => setUnslopInput(e.target.value)}
                      placeholder="Paste HTML here for 9-pass anti-slop cleanup..."
                      className="mt-1 w-full rounded-lg border border-white/10 bg-[#0a0b0e] p-2.5 font-mono text-xs text-white"
                    />
                  </label>
                  <button
                    type="button"
                    onClick={() =>
                      unslopInput.trim() &&
                      void callDot('unslop', `Run the full 9-pass unslop transformation on this HTML:\n\n${unslopInput.trim()}`)
                    }
                    className="rounded-lg bg-amber-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-amber-500"
                  >
                    Run Unslop 9-Pass
                  </button>
                </div>
              </div>

              <div className="space-y-4">
                <div
                  className={`h-64 overflow-y-auto rounded-xl border border-white/[0.07] bg-[#07080b] p-4 font-mono text-xs leading-relaxed whitespace-pre-wrap ${
                    dotOutputError ? 'text-rose-300' : 'text-slate-200'
                  }`}
                >
                  {dotOutput ?? 'Dispatch a task on the left to stream Dot output here.'}
                </div>

                {previewHtml && (
                  <div className="rounded-xl border border-white/[0.07] bg-[#12141a] p-3">
                    <div className="mb-2 flex items-center gap-2">
                      {(['390px', '768px', '100%'] as const).map((w) => (
                        <button
                          key={w}
                          type="button"
                          onClick={() => setPreviewWidth(w)}
                          className={`rounded border px-2 py-0.5 text-[11px] ${
                            previewWidth === w
                              ? 'border-amber-400 text-amber-300'
                              : 'border-white/10 text-slate-400'
                          }`}
                        >
                          {w === '100%' ? 'Desktop' : w}
                        </button>
                      ))}
                      <button
                        type="button"
                        onClick={() => setPreviewHtml(null)}
                        className="ml-auto text-xs text-slate-400 hover:text-white"
                      >
                        Close
                      </button>
                    </div>
                    <div className="overflow-hidden rounded-lg bg-white">
                      <iframe
                        style={{ width: previewWidth, height: '420px', margin: '0 auto', display: 'block', border: 0 }}
                        sandbox="allow-scripts"
                        srcDoc={previewHtml}
                        title="Generated HTML Preview"
                      />
                    </div>
                  </div>
                )}
              </div>
            </div>
          </section>
        )}
      </div>

      {fileModal && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 p-6 backdrop-blur-xs"
          onClick={() => setFileModal(null)}
          role="dialog"
          aria-modal="true"
        >
          <div
            className="flex max-h-[85vh] w-full max-w-4xl flex-col rounded-xl border border-white/10 bg-[#12141a]"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between border-b border-white/10 px-5 py-3 font-mono text-xs text-white">
              <span>
                {fileModal.name} ({fileModal.size} bytes)
              </span>
              <button type="button" onClick={() => setFileModal(null)} className="text-slate-400 hover:text-white">
                ✕
              </button>
            </div>
            <pre className="flex-1 overflow-auto p-5 font-mono text-xs text-slate-300">
              <code>{fileModal.content}</code>
            </pre>
          </div>
        </div>
      )}

      <ApiKeyModal open={keyModalOpen} onClose={() => setKeyModalOpen(false)} />
    </div>
  );
}
