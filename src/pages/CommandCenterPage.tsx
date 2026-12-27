import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { ApiKeyModal } from '../components/ApiKeyModal';
import { EmptyPanel, ErrorBanner, SkeletonRows } from '../components/StateViews';
import { apiDownloadBlob, apiRequest } from '../services/apiClient';
import type { HealthReadyResponse, Lead, ProjectDeliverable, SystemStats } from '../types/api';

type ConsoleView = 'overview' | 'leads' | 'approvals' | 'projects';

function statusPillClasses(value?: string | null): string {
  const x = String(value || '').toLowerCase();
  if (x.includes('hot') || x.includes('fail') || x.includes('reject')) {
    return 'border-rose-500/30 bg-rose-500/10 text-rose-300';
  }
  if (x.includes('warm') || x.includes('build') || x.includes('pending')) {
    return 'border-amber-500/30 bg-amber-500/10 text-amber-300';
  }
  if (x.includes('approved') || x.includes('complete') || x.includes('verified')) {
    return 'border-emerald-500/30 bg-emerald-500/10 text-emerald-300';
  }
  return 'border-slate-500/25 bg-slate-500/10 text-slate-300';
}

export default function CommandCenterPage() {
  const [view, setView] = useState<ConsoleView>('overview');
  const [health, setHealth] = useState<{ text: string; tone: 'ok' | 'warn' | 'err' }>({
    text: 'Checking…',
    tone: 'warn',
  });
  const [stats, setStats] = useState<SystemStats | null>(null);
  const [leads, setLeads] = useState<Lead[]>([]);
  const [projects, setProjects] = useState<ProjectDeliverable[]>([]);
  const [loading, setLoading] = useState(true);
  const [leadsError, setLeadsError] = useState<string | null>(null);
  const [projectsError, setProjectsError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [toastMsg, setToastMsg] = useState<{ text: string; error: boolean } | null>(null);
  const [selectedLead, setSelectedLead] = useState<Lead | null>(null);
  const [keyModalOpen, setKeyModalOpen] = useState(false);

  // Inline approval note state (replaces window.prompt)
  const [decisionNote, setDecisionNote] = useState('');
  const [decisionTarget, setDecisionTarget] = useState<{ id: number; decision: 'APPROVED' | 'REJECTED' } | null>(null);

  // Manual Lead Intake
  const [formName, setFormName] = useState('');
  const [formCompany, setFormCompany] = useState('');
  const [formEmail, setFormEmail] = useState('');
  const [formPhone, setFormPhone] = useState('');
  const [formReq, setFormReq] = useState('');
  const [formBudget, setFormBudget] = useState('Flexible');
  const [formTimeline, setFormTimeline] = useState('Immediate');
  const [submitting, setSubmitting] = useState(false);

  const showToast = useCallback((text: string, error = false) => {
    setToastMsg({ text, error });
  }, []);

  useEffect(() => {
    if (!toastMsg) return;
    const id = window.setTimeout(() => setToastMsg(null), 3600);
    return () => window.clearTimeout(id);
  }, [toastMsg]);

  const loadHealth = useCallback(async () => {
    try {
      const d = await apiRequest<HealthReadyResponse>('/api/health/ready');
      setHealth(
        d.status === 'APPLICATION_HEALTHY'
          ? { text: 'System Operational', tone: 'ok' }
          : { text: 'Degraded', tone: 'warn' }
      );
    } catch {
      setHealth({ text: 'Backend Offline', tone: 'err' });
    }
  }, []);

  const loadStats = useCallback(async () => {
    try {
      setStats(await apiRequest<SystemStats>('/api/stats'));
    } catch {
      // handled by leads/health banners
    }
  }, []);

  const loadLeads = useCallback(async () => {
    try {
      setLeads(await apiRequest<Lead[]>('/api/leads'));
      setLeadsError(null);
    } catch (err) {
      setLeadsError(err instanceof Error ? err.message : 'Failed to load leads');
    }
  }, []);

  const loadProjects = useCallback(async () => {
    try {
      setProjects(await apiRequest<ProjectDeliverable[]>('/api/projects'));
      setProjectsError(null);
    } catch (err) {
      setProjectsError(err instanceof Error ? err.message : 'Failed to load projects');
    }
  }, []);

  const refreshAll = useCallback(async () => {
    await Promise.allSettled([loadHealth(), loadStats(), loadLeads(), loadProjects()]);
    setLoading(false);
  }, [loadHealth, loadStats, loadLeads, loadProjects]);

  useEffect(() => {
    void refreshAll();
    const id = window.setInterval(() => void refreshAll(), 30000);
    return () => window.clearInterval(id);
  }, [refreshAll]);

  useEffect(() => {
    if (!selectedLead && !decisionTarget) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setSelectedLead(null);
        setDecisionTarget(null);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [selectedLead, decisionTarget]);

  const handleLeadSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const lead = await apiRequest<Lead>('/api/leads', {
        method: 'POST',
        body: JSON.stringify({
          name: formName,
          company: formCompany,
          email: formEmail,
          phone: formPhone,
          requirement: formReq,
          budget: formBudget,
          timeline: formTimeline,
          source: 'dashboard',
        }),
      });
      setFormName('');
      setFormCompany('');
      setFormEmail('');
      setFormPhone('');
      setFormReq('');
      showToast(`Lead #${lead.id} created. Qualification running.`);
      await refreshAll();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to create lead', true);
    } finally {
      setSubmitting(false);
    }
  };

  const submitPlanDecision = async (e: FormEvent) => {
    e.preventDefault();
    if (!decisionTarget) return;
    try {
      await apiRequest(`/api/approvals/${decisionTarget.id}/plan`, {
        method: 'POST',
        body: JSON.stringify({ decision: decisionTarget.decision, feedback: decisionNote }),
      });
      showToast(`Plan ${decisionTarget.decision.toLowerCase()}.`);
      setDecisionTarget(null);
      setDecisionNote('');
      await refreshAll();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Approval action failed', true);
    }
  };

  const startBuild = async (id: number) => {
    try {
      await apiRequest(`/api/approvals/${id}/build`, { method: 'POST', body: '{}' });
      showToast('Autonomous build authorized.');
      setView('projects');
      await refreshAll();
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Build authorization failed', true);
    }
  };

  const downloadProject = async (id: number) => {
    try {
      const blob = await apiDownloadBlob(`/api/projects/${id}/download-zip`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `project-${id}.zip`;
      link.click();
      URL.revokeObjectURL(url);
      showToast('Download started.');
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Download failed', true);
    }
  };

  const filteredLeads = leads.filter((l) =>
    [l.name, l.company, l.requirement].join(' ').toLowerCase().includes(searchQuery.toLowerCase())
  );
  const pendingPlans = leads.filter(
    (lead) => lead.plan && (lead.status === 'PLAN_PENDING' || lead.status === 'PLAN_APPROVED')
  );

  return (
    <div className="min-h-screen bg-[#080a0f] font-sans text-slate-200">
      <div className="mx-auto max-w-[1480px] px-4 py-6 sm:px-8">
        {/* Top Bar */}
        <header className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-white/[0.07] bg-[#0f131a] px-5 py-3.5">
          <div className="flex items-center gap-3.5">
            <div className="grid h-9 w-9 place-items-center rounded-lg border border-emerald-500/30 bg-emerald-500/10 font-mono text-sm font-bold text-emerald-400">
              F
            </div>
            <div>
              <h1 className="text-sm font-bold tracking-tight text-white">FALTU Operations Desk</h1>
              <p className="text-xs text-slate-400">Lead-to-Delivery Triage &amp; Deal Approvals</p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <div className="mr-2 flex items-center gap-2 rounded-md border border-white/[0.06] bg-black/30 px-2.5 py-1 font-mono text-[11px]">
              <span
                className={`h-2 w-2 rounded-full ${
                  health.tone === 'ok'
                    ? 'bg-emerald-400'
                    : health.tone === 'warn'
                      ? 'bg-amber-400'
                      : 'bg-rose-400'
                }`}
              />
              <span className="text-slate-300">{health.text}</span>
            </div>
            <button
              type="button"
              onClick={() => setKeyModalOpen(true)}
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              API Key
            </button>
            <Link
              to="/brain"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Brain Hub
            </Link>
            <Link
              to="/studio"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Design Studio
            </Link>
            <Link
              to="/orbital"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              3D Swarm
            </Link>
            <Link
              to="/"
              className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
            >
              Portfolio
            </Link>
          </div>
        </header>

        <div className="mt-6 grid grid-cols-1 gap-6 lg:grid-cols-[230px_minmax(0,1fr)]">
          {/* Sidebar */}
          <aside className="h-max rounded-xl border border-white/[0.07] bg-[#0f131a] p-3 lg:sticky lg:top-6">
            <nav className="space-y-1" aria-label="Console Views">
              {(
                [
                  { id: 'overview', label: 'Overview', count: null },
                  { id: 'leads', label: 'Lead Inbox', count: leads.length },
                  { id: 'approvals', label: 'Approval Queue', count: stats?.pending_approvals ?? pendingPlans.length },
                  { id: 'projects', label: 'Deliverables', count: projects.length },
                ] as const
              ).map((item) => (
                <button
                  key={item.id}
                  type="button"
                  onClick={() => {
                    setView(item.id);
                    if (item.id === 'projects') void loadProjects();
                  }}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left text-xs font-medium transition ${
                    view === item.id
                      ? 'border border-emerald-500/30 bg-emerald-500/10 text-emerald-300'
                      : 'border border-transparent text-slate-400 hover:bg-white/[0.04] hover:text-slate-100'
                  }`}
                >
                  <span>{item.label}</span>
                  {item.count !== null && (
                    <span className="rounded-full bg-white/[0.06] px-2 py-0.5 font-mono text-[11px] text-slate-300">
                      {item.count}
                    </span>
                  )}
                </button>
              ))}
            </nav>

            <div className="mt-4 border-t border-white/[0.07] pt-3 text-[11px] leading-relaxed text-slate-400">
              <strong className="text-slate-300">Operator Safeguards</strong>
              <p className="mt-1">
                Verify scope and commercial readiness before dispatching autonomous build pipelines.
              </p>
            </div>
          </aside>

          {/* Main Content */}
          <main className="min-w-0 space-y-6">
            {view === 'overview' && (
              <>
                <div className="flex flex-wrap items-end justify-between gap-4">
                  <div>
                    <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
                      Operations Desk
                    </span>
                    <h2 className="mt-0.5 text-xl font-bold text-white">Pipeline Intelligence &amp; Approvals</h2>
                  </div>
                  <button
                    type="button"
                    onClick={() => void refreshAll()}
                    className="rounded-lg border border-white/10 bg-white/[0.04] px-3.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
                  >
                    Refresh Data
                  </button>
                </div>

                {/* KPI Row */}
                <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
                  <div className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-4">
                    <span className="font-mono text-[11px] uppercase text-slate-400">Total Leads</span>
                    <strong className="mt-1 block text-2xl font-bold text-white">{stats?.total_leads ?? '—'}</strong>
                    <small className="text-[11px] text-slate-500">Omnichannel Ingestion</small>
                  </div>
                  <div className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-4">
                    <span className="font-mono text-[11px] uppercase text-slate-400">Qualified Deals</span>
                    <strong className="mt-1 block text-2xl font-bold text-emerald-400">{stats?.hot_deals ?? '—'}</strong>
                    <small className="text-[11px] text-slate-500">Score &gt; 80 / 100</small>
                  </div>
                  <div className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-4">
                    <span className="font-mono text-[11px] uppercase text-slate-400">Awaiting Approval</span>
                    <strong className="mt-1 block text-2xl font-bold text-amber-400">
                      {stats?.pending_approvals ?? '—'}
                    </strong>
                    <small className="text-[11px] text-slate-500">Human-in-the-Loop Gate</small>
                  </div>
                  <div className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-4">
                    <span className="font-mono text-[11px] uppercase text-slate-400">Verified Builds</span>
                    <strong className="mt-1 block text-2xl font-bold text-white">{stats?.built_projects ?? '—'}</strong>
                    <small className="text-[11px] text-slate-500">13 Acceptance Gates</small>
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-5 xl:grid-cols-[1.35fr_0.9fr]">
                  <section className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-5">
                    <div className="mb-4 flex items-center justify-between">
                      <div>
                        <h3 className="text-sm font-semibold text-white">Recent Inbound Enquiries</h3>
                        <p className="text-xs text-slate-400">Click any lead to inspect full scope and rationale</p>
                      </div>
                      <button
                        type="button"
                        onClick={() => setView('leads')}
                        className="rounded-md border border-white/10 px-2.5 py-1 text-xs text-slate-300 hover:bg-white/[0.06]"
                      >
                        Open Inbox
                      </button>
                    </div>

                    {loading ? (
                      <SkeletonRows rows={4} />
                    ) : leadsError ? (
                      <ErrorBanner message={leadsError} onRetry={() => void refreshAll()} />
                    ) : leads.length === 0 ? (
                      <EmptyPanel
                        title="No inbound leads yet"
                        subtitle="Submit a requirement via Manual Lead Intake or wait for WhatsApp/Telegram ingress."
                      />
                    ) : (
                      <div className="space-y-2">
                        {leads.slice(0, 6).map((l) => (
                          <button
                            key={l.id}
                            type="button"
                            onClick={() => setSelectedLead(l)}
                            className="flex w-full items-center gap-3 rounded-lg border border-white/[0.06] bg-[#141923] px-3.5 py-2.5 text-left transition hover:border-emerald-500/30 hover:bg-[#181f2c]"
                          >
                            <div className="grid h-8 w-8 shrink-0 place-items-center rounded-md border border-emerald-500/25 bg-emerald-500/10 font-mono text-xs font-bold text-emerald-300">
                              {(l.name || '?')[0].toUpperCase()}
                            </div>
                            <div className="min-w-0 flex-1">
                              <div className="truncate text-xs font-semibold text-white">{l.name}</div>
                              <div className="truncate text-[11px] text-slate-400">
                                {l.company || 'Direct Client'} · {l.requirement}
                              </div>
                            </div>
                            <span
                              className={`shrink-0 rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusPillClasses(
                                l.temperature
                              )}`}
                            >
                              {l.temperature || 'NEW'}
                            </span>
                          </button>
                        ))}
                      </div>
                    )}
                  </section>

                  <section className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-5">
                    <h3 className="text-sm font-semibold text-white">Manual Lead Intake</h3>
                    <p className="mb-4 text-xs text-slate-400">Dispatches directly to qualification DAG.</p>
                    <form onSubmit={handleLeadSubmit} className="space-y-3">
                      <div className="grid grid-cols-2 gap-3">
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Client Name *
                          <input
                            required
                            value={formName}
                            onChange={(e) => setFormName(e.target.value)}
                            placeholder="Contact or org"
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Company
                          <input
                            value={formCompany}
                            onChange={(e) => setFormCompany(e.target.value)}
                            placeholder="Company name"
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Email
                          <input
                            type="email"
                            value={formEmail}
                            onChange={(e) => setFormEmail(e.target.value)}
                            placeholder="client@example.com"
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Phone / WhatsApp
                          <input
                            value={formPhone}
                            onChange={(e) => setFormPhone(e.target.value)}
                            placeholder="+91…"
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                      </div>
                      <label className="block text-[11px] font-semibold text-slate-400">
                        Software Requirements *
                        <textarea
                          required
                          rows={3}
                          value={formReq}
                          onChange={(e) => setFormReq(e.target.value)}
                          placeholder="Scope and feature requirements..."
                          className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                        />
                      </label>
                      <div className="grid grid-cols-2 gap-3">
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Budget
                          <input
                            value={formBudget}
                            onChange={(e) => setFormBudget(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                        <label className="block text-[11px] font-semibold text-slate-400">
                          Timeline
                          <input
                            value={formTimeline}
                            onChange={(e) => setFormTimeline(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
                          />
                        </label>
                      </div>
                      <button
                        type="submit"
                        disabled={submitting}
                        className="w-full rounded-lg bg-emerald-600 py-2.5 text-xs font-semibold text-white transition hover:bg-emerald-500 disabled:opacity-50"
                      >
                        {submitting ? 'Dispatching…' : 'Create & Qualify Lead'}
                      </button>
                    </form>
                  </section>
                </div>
              </>
            )}

            {view === 'leads' && (
              <section className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-5">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-white">Lead Inbox</h2>
                    <p className="text-xs text-slate-400">Filter and inspect inbound prospect telemetry.</p>
                  </div>
                  <div className="flex items-center gap-2">
                    <input
                      aria-label="Search leads"
                      value={searchQuery}
                      onChange={(e) => setSearchQuery(e.target.value)}
                      placeholder="Search client, company, requirement..."
                      className="w-64 rounded-lg border border-white/10 bg-[#080a0f] px-3 py-1.5 text-xs text-white outline-none focus:border-emerald-500"
                    />
                    <button
                      type="button"
                      onClick={() => void loadLeads()}
                      className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
                    >
                      Refresh
                    </button>
                  </div>
                </div>

                {leadsError ? (
                  <ErrorBanner message={leadsError} onRetry={() => void loadLeads()} />
                ) : filteredLeads.length === 0 ? (
                  <EmptyPanel title="No matching leads" subtitle="Try clearing the search filter or add a new lead." />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-white/[0.07] font-mono text-[11px] uppercase text-slate-400">
                          <th className="pb-2.5 pr-4">Client</th>
                          <th className="pb-2.5 pr-4">Requirement</th>
                          <th className="pb-2.5 pr-4">Score</th>
                          <th className="pb-2.5 pr-4">Status</th>
                          <th className="pb-2.5">Inspect</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/[0.05]">
                        {filteredLeads.map((l) => (
                          <tr key={l.id} className="hover:bg-white/[0.02]">
                            <td className="py-3 pr-4">
                              <strong className="block text-white">{l.name}</strong>
                              <span className="text-[11px] text-slate-400">{l.company || l.email || 'Direct'}</span>
                            </td>
                            <td className="max-w-md truncate py-3 pr-4 text-slate-300">{l.requirement}</td>
                            <td className="py-3 pr-4">
                              <span
                                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusPillClasses(
                                  l.temperature
                                )}`}
                              >
                                {l.score || 0}/100 {l.temperature || 'WARM'}
                              </span>
                            </td>
                            <td className="py-3 pr-4">
                              <span
                                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusPillClasses(
                                  l.status
                                )}`}
                              >
                                {l.status}
                              </span>
                            </td>
                            <td className="py-3">
                              <button
                                type="button"
                                onClick={() => setSelectedLead(l)}
                                className="rounded border border-white/10 bg-white/[0.04] px-2.5 py-1 text-[11px] text-slate-200 hover:bg-white/[0.1]"
                              >
                                Inspect
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            )}

            {view === 'approvals' && (
              <section className="space-y-4">
                <div>
                  <h2 className="text-lg font-bold text-white">Plan Approval Queue</h2>
                  <p className="text-xs text-slate-400">Audit architecture scope and authorize autonomous code assembly.</p>
                </div>

                {pendingPlans.length === 0 ? (
                  <EmptyPanel
                    title="No implementation plans awaiting review"
                    subtitle="Qualified leads with generated blueprints will appear here."
                  />
                ) : (
                  pendingPlans.map((lead) => {
                    const plan = lead.plan!;
                    const paid = lead.payment_status === 'ADVANCE_PAID';
                    return (
                      <div key={lead.id} className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-5">
                        <div className="flex flex-wrap items-start justify-between gap-3">
                          <div>
                            <h3 className="text-sm font-bold text-white">{plan.title || 'Implementation Plan'}</h3>
                            <p className="text-xs text-slate-400">
                              {lead.name} · {lead.company || 'Independent Client'} · {lead.budget || 'Flexible'}
                            </p>
                          </div>
                          <span
                            className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusPillClasses(
                              lead.status
                            )}`}
                          >
                            {lead.status}
                          </span>
                        </div>
                        <p className="mt-2 text-xs text-slate-300">{plan.target_deliverable || 'Custom software package'}</p>
                        {Array.isArray(plan.core_features) && plan.core_features.length > 0 && (
                          <div className="mt-2 flex flex-wrap gap-1.5">
                            {plan.core_features.slice(0, 4).map((f, i) => (
                              <span
                                key={i}
                                className="rounded border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[11px] text-slate-300"
                              >
                                {f}
                              </span>
                            ))}
                          </div>
                        )}

                        <div className="mt-4 flex flex-wrap items-center gap-2">
                          {lead.status === 'PLAN_PENDING' ? (
                            <>
                              <button
                                type="button"
                                onClick={() => setDecisionTarget({ id: lead.id, decision: 'APPROVED' })}
                                className="rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                              >
                                Approve Scope
                              </button>
                              <button
                                type="button"
                                onClick={() => setDecisionTarget({ id: lead.id, decision: 'REJECTED' })}
                                className="rounded-lg border border-rose-500/35 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20"
                              >
                                Reject
                              </button>
                            </>
                          ) : paid ? (
                            <button
                              type="button"
                              onClick={() => void startBuild(lead.id)}
                              className="rounded-lg bg-emerald-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500"
                            >
                              Authorize Build
                            </button>
                          ) : (
                            <span className="rounded border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 font-mono text-[11px] text-amber-300">
                              Scope Approved · Awaiting Advance Payment
                            </span>
                          )}
                        </div>
                      </div>
                    );
                  })
                )}
              </section>
            )}

            {view === 'projects' && (
              <section className="rounded-xl border border-white/[0.07] bg-[#0f131a] p-5">
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h2 className="text-lg font-bold text-white">Verified Deliverables</h2>
                    <p className="text-xs text-slate-400">Monitor autonomous builds and download client packages.</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => void loadProjects()}
                    className="rounded-lg border border-white/10 bg-white/[0.04] px-3 py-1.5 text-xs font-medium text-slate-200 hover:bg-white/[0.08]"
                  >
                    Refresh
                  </button>
                </div>

                {projectsError ? (
                  <ErrorBanner message={projectsError} onRetry={() => void loadProjects()} />
                ) : projects.length === 0 ? (
                  <EmptyPanel title="No verified deliverables yet" subtitle="Authorized builds will appear here." />
                ) : (
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-white/[0.07] font-mono text-[11px] uppercase text-slate-400">
                          <th className="pb-2.5 pr-4">Project</th>
                          <th className="pb-2.5 pr-4">Status</th>
                          <th className="pb-2.5 pr-4">Progress</th>
                          <th className="pb-2.5 pr-4">Created</th>
                          <th className="pb-2.5">Package</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-white/[0.05]">
                        {projects.map((p) => (
                          <tr key={p.id}>
                            <td className="py-3 pr-4">
                              <strong className="block text-white">{p.project_name}</strong>
                              <span className="font-mono text-[11px] text-slate-400">{p.project_path}</span>
                            </td>
                            <td className="py-3 pr-4">
                              <span
                                className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusPillClasses(
                                  p.status
                                )}`}
                              >
                                {p.status}
                              </span>
                            </td>
                            <td className="py-3 pr-4 font-mono">{p.progress_percent || 0}%</td>
                            <td className="py-3 pr-4 text-slate-400">
                              {p.created_at ? new Date(p.created_at).toLocaleString() : '—'}
                            </td>
                            <td className="py-3">
                              {['COMPLETED', 'VERIFIED'].includes(p.status) && (
                                <button
                                  type="button"
                                  onClick={() => void downloadProject(p.id)}
                                  className="rounded border border-emerald-500/35 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-500/20"
                                >
                                  Download ZIP
                                </button>
                              )}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            )}
          </main>
        </div>
      </div>

      {/* Slide-over Lead Inspector Drawer */}
      {selectedLead && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-black/65 backdrop-blur-xs"
          onClick={() => setSelectedLead(null)}
          role="dialog"
          aria-modal="true"
        >
          <div
            className="flex h-full w-full max-w-md flex-col border-l border-white/10 bg-[#0f131a] p-6 shadow-2xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between border-b border-white/[0.08] pb-4">
              <div>
                <h3 className="text-base font-bold text-white">{selectedLead.name}</h3>
                <p className="text-xs text-slate-400">{selectedLead.company || 'Direct Client'}</p>
              </div>
              <button
                type="button"
                onClick={() => setSelectedLead(null)}
                className="rounded px-2 py-1 text-slate-400 hover:bg-white/10 hover:text-white"
              >
                ✕
              </button>
            </div>
            <div className="mt-4 flex-1 space-y-4 overflow-y-auto text-xs">
              <div className="flex flex-wrap gap-2 font-mono">
                <span className={`rounded border px-2 py-0.5 ${statusPillClasses(selectedLead.temperature)}`}>
                  {selectedLead.score}/100 {selectedLead.temperature}
                </span>
                <span className={`rounded border px-2 py-0.5 ${statusPillClasses(selectedLead.status)}`}>
                  {selectedLead.status}
                </span>
              </div>
              <div>
                <span className="font-mono text-[10px] uppercase text-slate-400">Requirement</span>
                <p className="mt-1 whitespace-pre-wrap leading-relaxed text-slate-200">{selectedLead.requirement}</p>
              </div>
              {selectedLead.ai_rationale && (
                <div>
                  <span className="font-mono text-[10px] uppercase text-slate-400">AI Qualification Rationale</span>
                  <p className="mt-1 whitespace-pre-wrap leading-relaxed text-slate-300">
                    {selectedLead.ai_rationale}
                  </p>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* Inline Decision Note Modal */}
      {decisionTarget && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
          onClick={() => setDecisionTarget(null)}
          role="dialog"
          aria-modal="true"
        >
          <form
            onSubmit={submitPlanDecision}
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-md space-y-4 rounded-xl border border-white/10 bg-[#0f131a] p-5 shadow-2xl"
          >
            <h3 className="text-sm font-bold text-white">
              {decisionTarget.decision === 'APPROVED' ? 'Approve Architecture Scope' : 'Reject Implementation Plan'}
            </h3>
            <label className="block text-xs text-slate-400">
              {decisionTarget.decision === 'APPROVED' ? 'Optional approval note' : 'Reason for rejection'}
              <textarea
                rows={3}
                value={decisionNote}
                onChange={(e) => setDecisionNote(e.target.value)}
                placeholder="Enter note..."
                className="mt-1.5 w-full rounded-lg border border-white/10 bg-[#080a0f] px-3 py-2 text-xs text-white outline-none focus:border-emerald-500"
              />
            </label>
            <div className="flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setDecisionTarget(null)}
                className="rounded-lg border border-white/10 px-3 py-1.5 text-xs text-slate-300 hover:bg-white/[0.06]"
              >
                Cancel
              </button>
              <button
                type="submit"
                className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold text-white ${
                  decisionTarget.decision === 'APPROVED'
                    ? 'bg-emerald-600 hover:bg-emerald-500'
                    : 'bg-rose-600 hover:bg-rose-500'
                }`}
              >
                Confirm {decisionTarget.decision}
              </button>
            </div>
          </form>
        </div>
      )}

      {toastMsg && (
        <div
          className={`fixed bottom-6 right-6 z-50 rounded-lg border px-4 py-2.5 font-mono text-xs shadow-xl ${
            toastMsg.error
              ? 'border-rose-500/40 bg-[#1a0f14] text-rose-200'
              : 'border-emerald-500/40 bg-[#0f1a15] text-emerald-200'
          }`}
        >
          {toastMsg.text}
        </div>
      )}

      <ApiKeyModal open={keyModalOpen} onClose={() => setKeyModalOpen(false)} onSaved={() => void refreshAll()} />
    </div>
  );
}
