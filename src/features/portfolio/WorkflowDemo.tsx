import { useCallback, useEffect, useRef, useState } from 'react';

interface WorkflowNode {
  id: string;
  label: string;
  sub: string;
  color: string;
  bg: string;
  x: number;
  y: number;
}

interface WorkflowSpec {
  tabLabel: string;
  title: string;
  status: string;
  nodes: WorkflowNode[];
  edges: Array<[string, string]>;
}

const NW = 114;
const NH = 52;

const WORKFLOWS: WorkflowSpec[] = [
  {
    tabLabel: '🎯 Lead Qualification',
    title: 'Lead Qualification Flow',
    status: '✓ Lead received → qualified by AI → logged in CRM → follow-up email sent',
    nodes: [
      { id: 'n1', label: '📋 Form', sub: 'Trigger', color: '#10b981', bg: '#f0fdf4', x: 30, y: 29 },
      { id: 'n2', label: '🤖 Claude', sub: 'Qualify AI', color: '#8b5cf6', bg: '#faf5ff', x: 210, y: 29 },
      { id: 'n3', label: '📊 CRM', sub: 'Log Lead', color: '#f59e0b', bg: '#fffbeb', x: 390, y: 29 },
      { id: 'n4', label: '📧 Email', sub: 'Follow-up', color: '#f43f5e', bg: '#fff1f2', x: 570, y: 29 },
    ],
    edges: [
      ['n1', 'n2'],
      ['n2', 'n3'],
      ['n3', 'n4'],
    ],
  },
  {
    tabLabel: '💬 WhatsApp Bot',
    title: 'WhatsApp Bot Flow',
    status: '✓ Message received → GPT generates reply → reply sent under 2 seconds',
    nodes: [
      { id: 'n1', label: '💬 WhatsApp', sub: 'Inbound', color: '#10b981', bg: '#f0fdf4', x: 80, y: 29 },
      { id: 'n2', label: '🧠 GPT-4', sub: 'Reply AI', color: '#8b5cf6', bg: '#faf5ff', x: 290, y: 29 },
      { id: 'n3', label: '📤 Reply', sub: 'WA outbound', color: '#f43f5e', bg: '#fff1f2', x: 500, y: 29 },
    ],
    edges: [
      ['n1', 'n2'],
      ['n2', 'n3'],
    ],
  },
  {
    tabLabel: '👁 CV Monitoring',
    title: 'CV Monitoring Flow',
    status: '✓ Camera feed → YOLOv8 detects → Claude analyzes → alert dashboard fired',
    nodes: [
      { id: 'n1', label: '📷 Camera', sub: 'Feed', color: '#10b981', bg: '#f0fdf4', x: 30, y: 29 },
      { id: 'n2', label: '👁 YOLOv8', sub: 'Detect', color: '#8b5cf6', bg: '#faf5ff', x: 210, y: 29 },
      { id: 'n3', label: '🤖 Claude', sub: 'Analyze', color: '#0ea5e9', bg: '#f0f9ff', x: 390, y: 29 },
      { id: 'n4', label: '🚨 Alert', sub: 'Dashboard', color: '#f43f5e', bg: '#fff1f2', x: 570, y: 29 },
    ],
    edges: [
      ['n1', 'n2'],
      ['n2', 'n3'],
      ['n3', 'n4'],
    ],
  },
];

function bezierPath(ax: number, ay: number, bx: number, by: number): string {
  const mx = (ax + bx) / 2;
  return `M${ax},${ay} C${mx},${ay} ${mx},${by} ${bx},${by}`;
}

export function WorkflowDemo() {
  const [activeTab, setActiveTab] = useState(0);
  const [indicator, setIndicator] = useState<{ left: number; width: number }>({ left: 0, width: 0 });
  const tabRefs = useRef<Array<HTMLButtonElement | null>>([]);
  const cycleTimerRef = useRef<number | null>(null);
  const resumeTimerRef = useRef<number | null>(null);

  const updateIndicator = useCallback((idx: number) => {
    const el = tabRefs.current[idx];
    if (el) {
      setIndicator({ left: el.offsetLeft, width: el.offsetWidth });
    }
  }, []);

  const startCycle = useCallback(() => {
    if (cycleTimerRef.current !== null) window.clearInterval(cycleTimerRef.current);
    cycleTimerRef.current = window.setInterval(() => {
      setActiveTab((prev) => (prev + 1) % WORKFLOWS.length);
    }, 3600);
  }, []);

  useEffect(() => {
    updateIndicator(activeTab);
  }, [activeTab, updateIndicator]);

  useEffect(() => {
    startCycle();
    const onResize = () => updateIndicator(activeTab);
    window.addEventListener('resize', onResize);
    return () => {
      if (cycleTimerRef.current !== null) window.clearInterval(cycleTimerRef.current);
      if (resumeTimerRef.current !== null) window.clearTimeout(resumeTimerRef.current);
      window.removeEventListener('resize', onResize);
    };
  }, [startCycle, updateIndicator, activeTab]);

  const handleTabClick = (idx: number) => {
    setActiveTab(idx);
    if (cycleTimerRef.current !== null) window.clearInterval(cycleTimerRef.current);
    if (resumeTimerRef.current !== null) window.clearTimeout(resumeTimerRef.current);
    resumeTimerRef.current = window.setTimeout(startCycle, 9000);
  };

  const wf = WORKFLOWS[activeTab];
  const nodeMap = Object.fromEntries(wf.nodes.map((n) => [n.id, n]));
  const maxX = Math.max(...wf.nodes.map((n) => n.x)) + NW + 30;

  return (
    <section id="demo" className="section">
      <div className="container">
        <div className="label reveal">See It In Action</div>
        <h2 className="title reveal">
          Watch your automation
          <br />
          flow in real time
        </h2>
        <p className="sub reveal">
          These are the actual patterns I build. Watch data move through each step automatically.
        </p>

        <div className="wf-tabs" role="tablist" aria-label="Automation workflow patterns">
          {WORKFLOWS.map((item, idx) => (
            <button
              key={item.title}
              ref={(el) => {
                tabRefs.current[idx] = el;
              }}
              type="button"
              role="tab"
              aria-selected={activeTab === idx}
              className={`wf-tab ${activeTab === idx ? 'active' : ''}`}
              onClick={() => handleTabClick(idx)}
            >
              {item.tabLabel}
            </button>
          ))}
          <div
            className="wf-indicator"
            style={{ left: `${indicator.left}px`, width: `${indicator.width}px` }}
          />
        </div>

        <div className="wf-card reveal">
          <div className="wf-card-header">
            <div className="mac-dot" style={{ background: '#ff5f57' }} />
            <div className="mac-dot" style={{ background: '#febc2e' }} />
            <div className="mac-dot" style={{ background: '#28c840' }} />
            <span className="wf-card-title">{wf.title}</span>
          </div>
          <div className="wf-svg-wrap">
            <svg
              id="wf-svg"
              width={Math.max(680, maxX)}
              height="110"
              viewBox={`0 0 ${maxX} 110`}
              aria-label={wf.title}
            >
              <defs>
                <filter id="pkt-glow" x="-50%" y="-50%" width="200%" height="200%">
                  <feGaussianBlur stdDeviation="3.5" result="blur" />
                  <feMerge>
                    <feMergeNode in="blur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
                <marker id="arr" markerWidth="9" markerHeight="7" refX="9" refY="3.5" orient="auto">
                  <polygon points="0 0, 9 3.5, 0 7" fill="#cbd5e1" />
                </marker>
              </defs>

              <g>
                {wf.edges.map(([fromId, toId]) => {
                  const fn = nodeMap[fromId];
                  const tn = nodeMap[toId];
                  const pid = `p-${fromId}-${toId}-${activeTab}`;
                  const d = bezierPath(fn.x + NW, fn.y + NH / 2, tn.x, tn.y + NH / 2);
                  return (
                    <path
                      key={pid}
                      id={pid}
                      d={d}
                      stroke="#e2e8f0"
                      strokeWidth="2"
                      fill="none"
                      markerEnd="url(#arr)"
                    />
                  );
                })}
              </g>

              <g>
                {wf.nodes.map((n) => (
                  <g key={n.id}>
                    <rect
                      x={n.x}
                      y={n.y}
                      width={NW}
                      height={NH}
                      rx="12"
                      fill={n.bg}
                      stroke={n.color}
                      strokeWidth="1.5"
                    />
                    <text
                      x={n.x + NW / 2}
                      y={n.y + 20}
                      textAnchor="middle"
                      fontFamily="Inter,sans-serif"
                      fontSize="11"
                      fontWeight="700"
                      fill={n.color}
                    >
                      {n.label}
                    </text>
                    <text
                      x={n.x + NW / 2}
                      y={n.y + 36}
                      textAnchor="middle"
                      fontFamily="Inter,sans-serif"
                      fontSize="9.5"
                      fontWeight="500"
                      fill="#94a3b8"
                    >
                      {n.sub}
                    </text>
                  </g>
                ))}
              </g>

              <g>
                {wf.edges.map(([fromId, toId], ei) => {
                  const pid = `p-${fromId}-${toId}-${activeTab}`;
                  return (
                    <circle
                      key={`pkt-${pid}`}
                      r="7"
                      fill="#0ea5e9"
                      opacity="0.92"
                      filter="url(#pkt-glow)"
                    >
                      <animateMotion dur="1.1s" begin={`${ei * 0.95}s`} repeatCount="indefinite">
                        <mpath href={`#${pid}`} />
                      </animateMotion>
                    </circle>
                  );
                })}
              </g>
            </svg>
          </div>
          <div className="wf-status-bar">{wf.status}</div>
        </div>
      </div>
    </section>
  );
}
