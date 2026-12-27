import { Fragment, useEffect, useRef, useState, type FormEvent } from 'react';
import type { ChatMessage, ContactChatResponse, ContactEvaluation, ContactLeadResponse } from '../../types/api';

export type HermesTab = 'intake' | 'chat' | 'call';

interface HermesModalProps {
  open: boolean;
  initialTab: HermesTab;
  packageHint: string;
  onClose: () => void;
}

const CHAT_CHIPS = [
  { label: '💬 WhatsApp Automation', prompt: 'Automate WhatsApp lead follow-ups' },
  { label: '🔗 Tool / MCP Sync', prompt: 'Connect CRM, Google Sheets and Claude AI' },
  { label: '👁 Vision AI System', prompt: 'Real-time YOLOv8 Computer Vision alert system' },
  { label: '📞 Book Scoping Call', prompt: 'Book a 20-min technical scoping call with Ashfaq' },
];

function triggerDirectCallPing(): void {
  fetch('/api/contact', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ type: 'instant_call' }),
  }).catch(() => {
    // Non-blocking call telemetry
  });
}

function mapPackageToService(hint: string): string {
  if (hint.includes('Vision')) return 'Computer Vision (YOLOv8)';
  if (hint.includes('Starter') || hint.includes('Full Workflow')) {
    return 'Workflow Automation (n8n/CRM)';
  }
  return 'Workflow Automation (n8n/CRM)';
}

function MultilineText({ text }: { text: string }) {
  const lines = text.split('\n');
  return (
    <>
      {lines.map((line, i) => (
        <Fragment key={i}>
          {line}
          {i < lines.length - 1 && <br />}
        </Fragment>
      ))}
    </>
  );
}

export function HermesModal({ open, initialTab, packageHint, onClose }: HermesModalProps) {
  const [activeTab, setActiveTab] = useState<HermesTab>(initialTab);

  // Intake state
  const [name, setName] = useState('');
  const [phone, setPhone] = useState('');
  const [email, setEmail] = useState('');
  const [service, setService] = useState('Workflow Automation (n8n/CRM)');
  const [budget, setBudget] = useState('₹35,000 - ₹70,000');
  const [timeline, setTimeline] = useState('Immediate (< 1 week)');
  const [desc, setDesc] = useState('');
  const [intakePhase, setIntakePhase] = useState<'form' | 'submitting' | 'result'>('form');
  const [statusText, setStatusText] = useState('Analyzing requirements with FALTU AI...');
  const [intakeResult, setIntakeResult] = useState<{
    ai: ContactEvaluation;
    waLink: string;
    isFallback: boolean;
  } | null>(null);

  // Chat state
  const [chatHistory, setChatHistory] = useState<ChatMessage[]>([]);
  const [chatInput, setChatInput] = useState('');
  const [chatTyping, setChatTyping] = useState(false);
  const chatScrollRef = useRef<HTMLDivElement | null>(null);
  const statusTimersRef = useRef<number[]>([]);

  useEffect(() => {
    if (open) {
      setActiveTab(initialTab);
      if (packageHint) {
        setService(mapPackageToService(packageHint));
      }
      document.body.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
    }
    return () => {
      document.body.style.overflow = '';
    };
  }, [open, initialTab, packageHint]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  useEffect(() => {
    return () => {
      statusTimersRef.current.forEach((id) => window.clearTimeout(id));
    };
  }, []);

  useEffect(() => {
    if (chatScrollRef.current) {
      chatScrollRef.current.scrollTop = chatScrollRef.current.scrollHeight;
    }
  }, [chatHistory, chatTyping]);

  const handleIntakeSubmit = async (e: FormEvent) => {
    e.preventDefault();
    statusTimersRef.current.forEach((id) => window.clearTimeout(id));
    statusTimersRef.current = [];

    setIntakePhase('submitting');
    setStatusText('⚡ Ingesting project parameters into FALTU Engine...');

    const t1 = window.setTimeout(() => {
      setStatusText('🤖 FALTU AI evaluating deal viability & architecture...');
    }, 1200);
    const t2 = window.setTimeout(() => {
      setStatusText('🚀 Dispatched to Mohd Ashfaq via Telegram & WhatsApp!');
    }, 2600);
    statusTimersRef.current.push(t1, t2);

    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          type: 'lead',
          name: name.trim(),
          phone: phone.trim(),
          email: email.trim(),
          requirement: `[Focus: ${service}] ${desc.trim()}`,
          budget,
          timeline,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as ContactLeadResponse;

      const ai: ContactEvaluation = data.ai_evaluation || {
        score: 88,
        temperature: 'HOT',
        summary: 'High-priority automation request matching Ashfaq core stack.',
        suggested_stack: 'n8n, Python, Claude API, WhatsApp Business API',
      };
      const waLink =
        data.whatsapp_url ||
        `https://wa.me/916303862018?text=${encodeURIComponent(
          `Hi Ashfaq, I am ${name.trim()}. I just submitted my project inquiry regarding: ${desc.trim().slice(0, 80)}`
        )}`;

      setIntakeResult({ ai, waLink, isFallback: false });
      setIntakePhase('result');
    } catch {
      const fallbackWa = `https://wa.me/916303862018?text=${encodeURIComponent(
        `Hi Ashfaq, I am ${name.trim()}. I submitted my automation requirement: ${desc.trim().slice(0, 100)}`
      )}`;
      setIntakeResult({
        ai: {
          score: 0,
          temperature: 'READY',
          summary: 'FALTU has generated your inquiry reference. Tap below to chat directly on WhatsApp:',
          suggested_stack: '',
        },
        waLink: fallbackWa,
        isFallback: true,
      });
      setIntakePhase('result');
    } finally {
      statusTimersRef.current.forEach((id) => window.clearTimeout(id));
      statusTimersRef.current = [];
    }
  };

  const sendChatMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;

    const nextHistory: ChatMessage[] = [...chatHistory, { role: 'user', content: trimmed }];
    setChatHistory(nextHistory);
    setChatInput('');
    setChatTyping(true);

    try {
      const res = await fetch('/api/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ type: 'chat', messages: nextHistory }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = (await res.json()) as ContactChatResponse;
      const reply =
        data.reply ||
        "I'd love to help automate that. Let's schedule a quick call with Ashfaq so we can map your architecture!";
      setChatHistory((prev) => [...prev, { role: 'assistant', content: reply }]);
    } catch {
      setChatHistory((prev) => [
        ...prev,
        {
          role: 'assistant',
          content:
            "Ashfaq specializes in end-to-end automation with Python, n8n, and LLM tool calling. Click 'Scope & Book Call' above or reach out on WhatsApp (+91 6303862018)!",
        },
      ]);
    } finally {
      setChatTyping(false);
    }
  };

  const handleChatSubmit = (e: FormEvent) => {
    e.preventDefault();
    void sendChatMessage(chatInput);
  };

  return (
    <div
      id="hermes-modal"
      className={open ? 'open' : ''}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      role="dialog"
      aria-modal="true"
      aria-labelledby="hermes-modal-title"
      aria-hidden={!open}
    >
      <div className="h-modal-card">
        <div className="h-modal-head">
          <div className="h-modal-agent">
            <div className="h-modal-avatar">⚡</div>
            <div>
              <div id="hermes-modal-title" className="h-modal-h1">
                FALTU AI Lead Agent <span className="h-chip">Autonomous</span>
              </div>
              <div className="h-modal-sub">
                Architecture Scoping &amp; Direct Telegram Dispatch · Mohd Ashfaq
              </div>
            </div>
          </div>
          <button type="button" className="h-close-btn" onClick={onClose} title="Close" aria-label="Close modal">
            &times;
          </button>
        </div>

        <div className="h-tabs" role="tablist">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'intake'}
            className={`h-tab-nav ${activeTab === 'intake' ? 'active' : ''}`}
            onClick={() => setActiveTab('intake')}
          >
            📋 Scope &amp; Book Call
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'chat'}
            className={`h-tab-nav ${activeTab === 'chat' ? 'active' : ''}`}
            onClick={() => setActiveTab('chat')}
          >
            🤖 Chat with FALTU
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'call'}
            className={`h-tab-nav ${activeTab === 'call' ? 'active' : ''}`}
            onClick={() => setActiveTab('call')}
          >
            📞 Instant Call
          </button>
        </div>

        <div className="h-body">
          {activeTab === 'intake' && (
            <div className="h-tab-pane">
              {intakePhase === 'form' && (
                <form onSubmit={handleIntakeSubmit}>
                  <div className="h-form-row">
                    <div className="h-form-group">
                      <label htmlFor="h-in-name" className="h-label">
                        Your Name *
                      </label>
                      <input
                        id="h-in-name"
                        type="text"
                        className="h-input"
                        placeholder="e.g. Rahul Sharma"
                        value={name}
                        onChange={(e) => setName(e.target.value)}
                        required
                      />
                    </div>
                    <div className="h-form-group">
                      <label htmlFor="h-in-phone" className="h-label">
                        WhatsApp / Phone *
                      </label>
                      <input
                        id="h-in-phone"
                        type="tel"
                        className="h-input"
                        placeholder="+91 98765 43210"
                        value={phone}
                        onChange={(e) => setPhone(e.target.value)}
                        required
                      />
                    </div>
                  </div>

                  <div className="h-form-row">
                    <div className="h-form-group">
                      <label htmlFor="h-in-email" className="h-label">
                        Email Address (Optional)
                      </label>
                      <input
                        id="h-in-email"
                        type="email"
                        className="h-input"
                        placeholder="name@company.com"
                        value={email}
                        onChange={(e) => setEmail(e.target.value)}
                      />
                    </div>
                    <div className="h-form-group">
                      <label htmlFor="h-in-service" className="h-label">
                        Automation Focus
                      </label>
                      <select
                        id="h-in-service"
                        className="h-select"
                        value={service}
                        onChange={(e) => setService(e.target.value)}
                      >
                        <option value="Workflow Automation (n8n/CRM)">End-to-End Workflow Automation</option>
                        <option value="WhatsApp AI Bot">WhatsApp Automation Bot</option>
                        <option value="AI connected to Tools (MCP/RAG)">AI Connected to Tools / MCP</option>
                        <option value="Computer Vision (YOLOv8)">Computer Vision / Real-time Monitoring</option>
                        <option value="Custom Software / Full-Stack">Autonomous Custom AI Application</option>
                      </select>
                    </div>
                  </div>

                  <div className="h-form-row">
                    <div className="h-form-group">
                      <label htmlFor="h-in-budget" className="h-label">
                        Budget Range
                      </label>
                      <select
                        id="h-in-budget"
                        className="h-select"
                        value={budget}
                        onChange={(e) => setBudget(e.target.value)}
                      >
                        <option value="₹15,000 - ₹25,000">₹15,000 – ₹25,000 (Starter)</option>
                        <option value="₹35,000 - ₹70,000">₹35,000 – ₹70,000 (Full System)</option>
                        <option value="₹70,000 - ₹1,50,000">₹70,000 – ₹1,50,000 (Advanced / Vision)</option>
                        <option value="Enterprise / Flexible">Enterprise / Flexible</option>
                      </select>
                    </div>
                    <div className="h-form-group">
                      <label htmlFor="h-in-timeline" className="h-label">
                        Timeline
                      </label>
                      <select
                        id="h-in-timeline"
                        className="h-select"
                        value={timeline}
                        onChange={(e) => setTimeline(e.target.value)}
                      >
                        <option value="Immediate (< 1 week)">Immediate (&lt; 1 week)</option>
                        <option value="1-2 weeks">1–2 weeks</option>
                        <option value="This month">Within 1 month</option>
                        <option value="Flexible">Exploratory / Flexible</option>
                      </select>
                    </div>
                  </div>

                  <div className="h-form-group">
                    <label htmlFor="h-in-desc" className="h-label">
                      Describe the manual process or problem you want automated *
                    </label>
                    <textarea
                      id="h-in-desc"
                      className="h-textarea"
                      placeholder="e.g. We get 50 leads a day on WhatsApp, copy them to Notion and send follow-ups manually. We need FALTU & Ashfaq to automate this."
                      value={desc}
                      onChange={(e) => setDesc(e.target.value)}
                      required
                    />
                  </div>

                  <button type="submit" className="h-submit-btn">
                    <span>⚡ Dispatch to FALTU &amp; Book Call</span>
                  </button>
                </form>
              )}

              {intakePhase === 'submitting' && (
                <div
                  style={{
                    marginTop: '16px',
                    textAlign: 'center',
                    padding: '18px',
                    background: 'rgba(30,41,59,.6)',
                    borderRadius: '14px',
                    border: '1px solid rgba(56,189,248,.3)',
                  }}
                >
                  <div className="animate-spin" style={{ fontSize: '24px', marginBottom: '8px', display: 'inline-block' }}>
                    ⚙️
                  </div>
                  <div style={{ fontWeight: 700, color: '#38bdf8', fontSize: '14px' }}>{statusText}</div>
                  <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
                    Notifying Mohd Ashfaq on Telegram in real time
                  </div>
                </div>
              )}

              {intakePhase === 'result' && intakeResult && (
                <div className="h-result-card">
                  {intakeResult.isFallback ? (
                    <>
                      <div className="h-res-score">⚡ Inquiry Ready</div>
                      <div className="h-res-h">Connect with Ashfaq on WhatsApp</div>
                      <div className="h-res-p">{intakeResult.ai.summary}</div>
                    </>
                  ) : (
                    <>
                      <div className="h-res-score">
                        🔥 Score: {intakeResult.ai.score || 88}/100 · {intakeResult.ai.temperature || 'HOT'} DEAL
                      </div>
                      <div className="h-res-h">✅ FALTU Dispatched Successfully!</div>
                      <div className="h-res-p">
                        {intakeResult.ai.summary ||
                          'Your project brief has been scored and transmitted directly to Mohd Ashfaq. FALTU has prepared your architecture overview.'}
                      </div>
                      <div className="h-stack-pills">
                        {(intakeResult.ai.suggested_stack || 'Python, LLM, Webhooks')
                          .split(',')
                          .map((s) => s.trim())
                          .filter(Boolean)
                          .map((pill) => (
                            <span key={pill} className="h-stack-pill">
                              {pill}
                            </span>
                          ))}
                      </div>
                    </>
                  )}
                  <div className="h-action-btns">
                    <a
                      href={intakeResult.waLink}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="h-btn-wa"
                    >
                      💬 {intakeResult.isFallback ? 'Connect on WhatsApp Now' : 'Open WhatsApp & Chat with Ashfaq Now →'}
                    </a>
                    <a
                      href="tel:+916303862018"
                      onClick={triggerDirectCallPing}
                      className="h-btn-call"
                    >
                      📞 {intakeResult.isFallback ? 'Call +91 6303862018' : 'Or Call Directly: +91 6303862018'}
                    </a>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'chat' && (
            <div className="h-tab-pane">
              <div className="h-chat-history" ref={chatScrollRef}>
                <div className="h-msg hermes">
                  <div className="h-msg-av">⚡</div>
                  <div className="h-msg-bubble">
                    👋 <strong>Greetings! I am FALTU</strong>, Mohd Ashfaq&apos;s Autonomous AI Architect.
                    <br />
                    <br />
                    Tell me about your business process, or what app/workflow you want to automate. I will scope
                    the tech stack and directly alert Ashfaq so we can start your build!
                  </div>
                </div>
                {chatHistory.map((msg, idx) => (
                  <div key={idx} className={`h-msg ${msg.role === 'user' ? 'user' : 'hermes'}`}>
                    <div className="h-msg-av">{msg.role === 'user' ? '👤' : '⚡'}</div>
                    <div className="h-msg-bubble">
                      <MultilineText text={msg.content} />
                    </div>
                  </div>
                ))}
                {chatTyping && (
                  <div className="h-msg hermes">
                    <div className="h-msg-av">⚡</div>
                    <div className="h-msg-bubble">FALTU is thinking...</div>
                  </div>
                )}
              </div>

              <div className="h-chips-bar">
                {CHAT_CHIPS.map((chip) => (
                  <button
                    key={chip.label}
                    type="button"
                    className="h-chip-btn"
                    onClick={() => void sendChatMessage(chip.prompt)}
                  >
                    {chip.label}
                  </button>
                ))}
              </div>

              <form className="h-chat-input-bar" onSubmit={handleChatSubmit}>
                <label htmlFor="hChatInput" className="sr-only">
                  Chat message
                </label>
                <input
                  id="hChatInput"
                  type="text"
                  className="h-chat-input"
                  placeholder="Type message or your phone number..."
                  autoComplete="off"
                  value={chatInput}
                  onChange={(e) => setChatInput(e.target.value)}
                />
                <button type="submit" className="h-chat-send" aria-label="Send message">
                  ➤
                </button>
              </form>
            </div>
          )}

          {activeTab === 'call' && (
            <div className="h-tab-pane">
              <div className="h-call-card">
                <div className="h-call-icon">📞</div>
                <div className="h-call-h">Direct Technical Call with Mohd Ashfaq</div>
                <div className="h-call-p">
                  Have a fast question or want to discuss your automation scope immediately? Click below to call
                  Ashfaq directly. FALTU will alert him of your inbound call.
                </div>
                <a href="tel:+916303862018" onClick={triggerDirectCallPing} className="h-call-primary">
                  📞 Call +91 6303862018 Now
                </a>
                <div style={{ marginTop: '20px', fontSize: '12px', color: '#94a3b8' }}>
                  Available Monday – Saturday · 10:00 AM – 8:00 PM IST
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
