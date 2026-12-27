import { Fragment, useEffect, useRef, useState } from 'react';
import '../styles/portfolio.css';
import { HermesModal, type HermesTab } from '../features/portfolio/HermesModal';
import { WorkflowDemo } from '../features/portfolio/WorkflowDemo';

const TYPEWRITER_LINES: Array<[string, string]> = [
  ['I connect AI to the tools', 'you already use.'],
  ['So your team stops doing', 'repetitive work by hand.'],
  ['Working automations.', 'Not chatbot wrappers.'],
];

export default function PortfolioPage() {
  const [typedText, setTypedText] = useState('');
  const [scrolled, setScrolled] = useState(false);
  const [showStickyCta, setShowStickyCta] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [modalTab, setModalTab] = useState<HermesTab>('intake');
  const [packageHint, setPackageHint] = useState('');

  const rootRef = useRef<HTMLDivElement | null>(null);
  const gridRef = useRef<HTMLDivElement | null>(null);
  const orb1Ref = useRef<HTMLDivElement | null>(null);
  const orb2Ref = useRef<HTMLDivElement | null>(null);

  const openModal = (tab: HermesTab, hint = '') => {
    setModalTab(tab);
    setPackageHint(hint);
    setModalOpen(true);
  };

  // Typewriter loop
  useEffect(() => {
    let lineIdx = 0;
    let charIdx = 0;
    let deleting = false;
    let timerId = 0;

    const tick = () => {
      const full = TYPEWRITER_LINES[lineIdx].join('\n');
      setTypedText(full.substring(0, charIdx));

      if (!deleting) {
        charIdx += 1;
        if (charIdx > full.length) {
          deleting = true;
          timerId = window.setTimeout(tick, 2400);
          return;
        }
      } else {
        charIdx -= 1;
        if (charIdx < 0) {
          charIdx = 0;
          deleting = false;
          lineIdx = (lineIdx + 1) % TYPEWRITER_LINES.length;
        }
      }
      timerId = window.setTimeout(tick, deleting ? 35 : 62);
    };

    tick();
    return () => window.clearTimeout(timerId);
  }, []);

  // Mouse parallax + scroll listeners + IntersectionObserver
  useEffect(() => {
    const onMouseMove = (e: MouseEvent) => {
      const x = e.clientX / window.innerWidth - 0.5;
      const y = e.clientY / window.innerHeight - 0.5;
      if (gridRef.current) gridRef.current.style.transform = `translate(${x * 18}px,${y * 18}px)`;
      if (orb1Ref.current) orb1Ref.current.style.transform = `translate(${x * 30}px,${y * 30}px)`;
      if (orb2Ref.current) orb2Ref.current.style.transform = `translate(${x * -20}px,${y * -20}px)`;
    };

    const onScroll = () => {
      const y = window.scrollY;
      setScrolled(y > 50);
      setShowStickyCta(y > window.innerHeight * 0.55);
    };

    document.addEventListener('mousemove', onMouseMove);
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('show');
          }
        });
      },
      { threshold: 0.1 }
    );

    const reveals = rootRef.current?.querySelectorAll('.reveal') ?? [];
    reveals.forEach((el) => observer.observe(el));

    return () => {
      document.removeEventListener('mousemove', onMouseMove);
      window.removeEventListener('scroll', onScroll);
      observer.disconnect();
    };
  }, []);

  const typedLines = typedText.split('\n');

  return (
    <div ref={rootRef} className="portfolio-root">
      <nav id="navbar" className={scrolled ? 'scrolled' : ''}>
        <div className="container nav-wrap">
          <a href="#hero" className="nav-logo">
            <div className="logo-icon">MA</div>
            <span className="logo-name">Mohd Ashfaq</span>
          </a>
          <ul className="nav-links">
            <li>
              <a href="#services">Services</a>
            </li>
            <li>
              <a href="#demo">Demo</a>
            </li>
            <li>
              <a href="#how">Process</a>
            </li>
            <li>
              <a href="#projects">Projects</a>
            </li>
            <li>
              <a href="#pricing">Pricing</a>
            </li>
          </ul>
          <button type="button" onClick={() => openModal('intake')} className="btn btn-sky">
            💬 Book Free Call
          </button>
        </div>
      </nav>

      <section id="hero">
        <div className="hero-bg" />
        <div className="hero-grid" ref={gridRef} />
        <div className="orb orb-1" ref={orb1Ref} />
        <div className="orb orb-2" ref={orb2Ref} />
        <div className="container hero-inner">
          <div>
            <div className="hero-avail">
              <div className="avail-dot" />
              Available for new projects
            </div>
            <h1 className="hero-h1">
              <span className="tw-blue">
                {typedLines.map((line, idx) => (
                  <Fragment key={idx}>
                    {line}
                    {idx < typedLines.length - 1 && <br />}
                  </Fragment>
                ))}
              </span>
              <span className="cursor" />
            </h1>
            <p className="hero-p">
              Working automation systems that read your data, take action across your apps, and keep running
              without babysitting.
            </p>
            <p className="hero-meta">
              Mohd Ashfaq · Software Engineer, <span>AI/ML &amp; Automation</span> · Hyderabad
            </p>
            <div className="hero-btns">
              <button type="button" onClick={() => openModal('intake')} className="btn btn-sky">
                💬 Book Free 20-min Call
              </button>
              <a href="#services" className="btn btn-outline">
                See What I Build ↓
              </a>
            </div>
          </div>

          <div className="hero-card">
            <div className="hero-card-label">Live Automation — Lead Qualification</div>
            <div className="hero-nodes">
              <div className="h-node">
                <div className="h-node-box" style={{ background: '#f0fdf4', borderColor: '#10b981', color: '#10b981' }}>
                  📋 Form
                </div>
                <span className="h-node-sub">Trigger</span>
              </div>
              <div className="h-arrow">
                <div className="h-arrow-inner">
                  <div className="h-packet" />
                </div>
              </div>
              <div className="h-node">
                <div className="h-node-box" style={{ background: '#faf5ff', borderColor: '#8b5cf6', color: '#8b5cf6' }}>
                  🤖 Claude
                </div>
                <span className="h-node-sub">Qualify</span>
              </div>
              <div className="h-arrow">
                <div className="h-arrow-inner">
                  <div className="h-packet d1" />
                </div>
              </div>
              <div className="h-node">
                <div className="h-node-box" style={{ background: '#fffbeb', borderColor: '#f59e0b', color: '#f59e0b' }}>
                  📊 CRM
                </div>
                <span className="h-node-sub">Log Lead</span>
              </div>
              <div className="h-arrow">
                <div className="h-arrow-inner">
                  <div className="h-packet d2" />
                </div>
              </div>
              <div className="h-node">
                <div className="h-node-box" style={{ background: '#fff1f2', borderColor: '#f43f5e', color: '#f43f5e' }}>
                  📧 Email
                </div>
                <span className="h-node-sub">Follow-up</span>
              </div>
            </div>
            <div className="hero-status">✓ Lead qualified and logged automatically</div>
            <div className="hero-stats">
              <div className="h-stat">
                <div className="h-stat-num">4+</div>
                <div className="h-stat-label">Projects Built</div>
              </div>
              <div className="h-stat">
                <div className="h-stat-num">2x</div>
                <div className="h-stat-label">Certified</div>
              </div>
              <div className="h-stat">
                <div className="h-stat-num">0</div>
                <div className="h-stat-label">Manual Steps</div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="problem" className="section">
        <div className="container">
          <div className="label reveal">The Problem</div>
          <div className="problem-quote reveal d1">
            &ldquo;Most AI services freelancers sell are just prompt wrappers — a chatbot bolted onto your website
            that can&apos;t actually do anything in your systems.&rdquo;
          </div>
          <div className="pain-grid">
            <div className="pain-card reveal d1">
              <div className="pain-ico">📋</div>
              <div className="pain-h">You&apos;re still copy-pasting every day</div>
              <div className="pain-p">
                Between your CRM, WhatsApp, spreadsheets, and inbox. That&apos;s the waste.
              </div>
            </div>
            <div className="pain-card reveal d2">
              <div className="pain-ico">💬</div>
              <div className="pain-h">Your chatbot can&apos;t touch your systems</div>
              <div className="pain-p">
                It only knows what you paste into it. It can&apos;t read your CRM or send a WhatsApp message.
              </div>
            </div>
            <div className="pain-card reveal d3">
              <div className="pain-ico">⏳</div>
              <div className="pain-h">Manual steps drain your team&apos;s hours</div>
              <div className="pain-p">
                Your team does in 4 hours what a properly built system handles in 4 seconds.
              </div>
            </div>
          </div>
          <div className="problem-end reveal">
            <strong>That&apos;s the part worth automating.</strong>
          </div>
        </div>
      </section>

      <section id="services" className="section">
        <div className="container">
          <div className="label reveal">What I Build</div>
          <h2 className="title reveal">
            End-to-end automation,
            <br />
            not another chatbot
          </h2>
          <p className="sub reveal">
            Systems that connect your existing tools, handle the logic, and run without you touching them.
          </p>
          <div className="svc-grid">
            <div className="svc-card reveal d1">
              <div className="svc-ico">⚙</div>
              <div className="svc-name">End-to-End Workflow Automation</div>
              <div className="svc-desc">
                Lead comes in → gets qualified → logged in your CRM → follow-up sent — automatically, no manual
                step in between.
              </div>
              <div className="tags-wrap">
                <span className="tag">n8n</span>
                <span className="tag">Claude API</span>
                <span className="tag">WhatsApp</span>
                <span className="tag">Email</span>
                <span className="tag">CRM sync</span>
              </div>
            </div>
            <div className="svc-card reveal d2">
              <div className="svc-ico">🔗</div>
              <div className="svc-name">AI Connected to Your Own Tools</div>
              <div className="svc-desc">
                AI that reads and writes directly inside Slack, Notion, your database — instead of a bot that only
                knows what you paste into it.
              </div>
              <div className="tags-wrap">
                <span className="tag">MCP Servers</span>
                <span className="tag">Claude / GPT</span>
                <span className="tag">Custom connectors</span>
              </div>
            </div>
            <div className="svc-card reveal d3">
              <div className="svc-ico">👁</div>
              <div className="svc-name">Computer Vision for Physical Ops</div>
              <div className="svc-desc">
                Turn cameras you already have into automatic counting, monitoring, or compliance alerts — no new
                hardware needed.
              </div>
              <div className="tags-wrap">
                <span className="tag">YOLOv8</span>
                <span className="tag">Real-time detection</span>
                <span className="tag">Dashboard alerts</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <WorkflowDemo />

      <section id="how" className="section">
        <div className="container">
          <div className="label reveal">The Process</div>
          <h2 className="title reveal">
            From first call to running system
            <br />
            in days, not months
          </h2>
          <div className="how-grid">
            <div className="how-step reveal d1">
              <div className="how-num">1</div>
              <div className="how-h">Free 20-min Call</div>
              <div className="how-p">
                Describe the manual process. I scope what&apos;s automatable and where the highest leverage is.
              </div>
            </div>
            <div className="how-step reveal d2">
              <div className="how-num">2</div>
              <div className="how-h">Fixed-Price Proposal</div>
              <div className="how-p">Clear deliverable, timeline, and cost. No hourly billing, no scope creep.</div>
            </div>
            <div className="how-step reveal d3">
              <div className="how-num">3</div>
              <div className="how-h">Build &amp; Demo</div>
              <div className="how-p">
                You see it running on your real data before final payment. No black boxes.
              </div>
            </div>
            <div className="how-step reveal d4">
              <div className="how-num">4</div>
              <div className="how-h">Handover + Support</div>
              <div className="how-p">Full documentation and a 2-week bug-fix window. You own it completely.</div>
            </div>
          </div>
        </div>
      </section>

      <section id="projects" className="section">
        <div className="container">
          <div className="label reveal">Proof of Work</div>
          <h2 className="title reveal">Built, shipped, and running</h2>
          <p className="sub reveal">Not side projects. Real systems that solve real problems.</p>
          <div className="proj-grid">
            <div className="proj-card reveal d1">
              <div className="proj-thumb thumb-drone">🚁</div>
              <div className="proj-body">
                <span className="proj-badge b-vision">Computer Vision</span>
                <div className="proj-name">Drone Object Detection &amp; Tracking</div>
                <div className="proj-desc">
                  Real-time detection on Raspberry Pi + YOLOv8 for aerial surveillance — edge AI without cloud
                  dependency.
                </div>
                <div className="proj-tags">
                  <span className="proj-tag">Raspberry Pi</span>
                  <span className="proj-tag">YOLOv8</span>
                  <span className="proj-tag">Real-time</span>
                  <span className="proj-tag">Edge AI</span>
                </div>
              </div>
            </div>

            <div className="proj-card reveal d2">
              <div className="proj-thumb thumb-rag">🧠</div>
              <div className="proj-body">
                <span className="proj-badge b-ai">RAG / LLM</span>
                <div className="proj-name">Enterprise RAG Chatbot</div>
                <div className="proj-desc">
                  Hybrid retrieval chatbot for HR and policy Q&amp;A with enterprise-grade accuracy and source
                  citations.
                </div>
                <div className="proj-tags">
                  <span className="proj-tag">Hybrid Retrieval</span>
                  <span className="proj-tag">FastAPI</span>
                  <span className="proj-tag">Vector DB</span>
                  <span className="proj-tag">LangChain</span>
                </div>
              </div>
            </div>

            <div className="proj-card reveal d3">
              <div className="proj-thumb thumb-wa">💬</div>
              <div className="proj-body">
                <span className="proj-badge b-auto">Automation</span>
                <div className="proj-name">WhatsApp Automation Bot</div>
                <div className="proj-desc">
                  Personality-driven bot on Claude API + whatsapp-web.js — deployed and actively used by real users.
                </div>
                <div className="proj-tags">
                  <span className="proj-tag">Claude API</span>
                  <span className="proj-tag">whatsapp-web.js</span>
                  <span className="proj-tag">Node.js</span>
                </div>
              </div>
            </div>

            <div className="proj-card reveal d4">
              <div className="proj-thumb thumb-cert">🏆</div>
              <div className="proj-body">
                <span className="proj-badge b-cert">Certification</span>
                <div className="proj-name">Salesforce Agentforce Certified</div>
                <div className="proj-desc">
                  Certified in Salesforce Agentforce and Generative AI — enterprise AI agent deployment on
                  Salesforce.
                </div>
                <div className="proj-tags">
                  <span className="proj-tag">Salesforce</span>
                  <span className="proj-tag">Agentforce</span>
                  <span className="proj-tag">Generative AI</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="testimonials" className="section" style={{ background: 'var(--bg-2)' }}>
        <div className="container">
          <div className="label reveal">Client Feedback</div>
          <h2 className="title reveal">Early clients — testimonials coming soon</h2>
          <p className="sub reveal">
            Currently onboarding first clients. Real results will fill this section soon.
          </p>
          <div className="testi-grid">
            <div className="testi-card reveal d1">
              <span className="testi-soon">Coming Soon</span>
              <div className="stars">★★★★★</div>
              <div className="testi-q">
                &ldquo;Our lead follow-up went from 4 hours a day to completely hands-off. The automation just
                runs.&rdquo;
              </div>
              <div className="testi-author">
                <div className="avatar av-1">RK</div>
                <div>
                  <div className="author-name">Business Owner</div>
                  <div className="author-role">E-commerce, Hyderabad</div>
                </div>
              </div>
            </div>

            <div className="testi-card reveal d2">
              <span className="testi-soon">Coming Soon</span>
              <div className="stars">★★★★★</div>
              <div className="testi-q">
                &ldquo;Finally an AI integration that works inside our Notion workspace — not bolted alongside
                it.&rdquo;
              </div>
              <div className="testi-author">
                <div className="avatar av-2">SM</div>
                <div>
                  <div className="author-name">Operations Lead</div>
                  <div className="author-role">SaaS Startup</div>
                </div>
              </div>
            </div>

            <div className="testi-card reveal d3">
              <span className="testi-soon">Coming Soon</span>
              <div className="stars">★★★★★</div>
              <div className="testi-q">
                &ldquo;The CV monitoring caught compliance issues we&apos;d missed manually for months. ROI in week
                one.&rdquo;
              </div>
              <div className="testi-author">
                <div className="avatar av-3">AP</div>
                <div>
                  <div className="author-name">Facility Manager</div>
                  <div className="author-role">Manufacturing Co.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="pricing" className="section">
        <div className="container">
          <div className="label reveal">Starting Packages</div>
          <h2 className="title reveal">Transparent, fixed-price delivery</h2>
          <p className="sub reveal">
            No hourly billing. You know exactly what you&apos;re getting before we start.
          </p>
          <div className="price-grid">
            <div className="price-card reveal d1">
              <div className="plan-name">⚡ Automation Starter</div>
              <div className="plan-desc">One workflow, one tool integration, up to 3 automated steps.</div>
              <div className="plan-price">
                ₹15k–25k <small>/ project</small>
              </div>
              <button
                type="button"
                onClick={() => openModal('intake', 'Automation Starter')}
                className="plan-btn"
              >
                Get a Quote →
              </button>
            </div>

            <div className="price-card feat reveal d2">
              <div className="pop-badge">⭐ Most Popular</div>
              <div className="plan-name">🔄 Full Workflow System</div>
              <div className="plan-desc">Multi-step automation across 2–3 platforms. The complete solution.</div>
              <div className="plan-price">
                ₹35k–70k <small>/ project</small>
              </div>
              <button
                type="button"
                onClick={() => openModal('intake', 'Full Workflow System')}
                className="plan-btn"
              >
                Book Free Call →
              </button>
            </div>

            <div className="price-card reveal d3">
              <div className="plan-name">👁 Vision / CV Monitoring</div>
              <div className="plan-desc">Camera-based detection with real-time alerts and a monitoring dashboard.</div>
              <div className="plan-price">
                ₹40k–90k <small>/ project</small>
              </div>
              <button
                type="button"
                onClick={() => openModal('intake', 'Vision / CV Monitoring')}
                className="plan-btn"
              >
                Get a Quote →
              </button>
            </div>
          </div>
        </div>
      </section>

      <section id="contact">
        <div className="container">
          <div className="label reveal">Let&apos;s Talk</div>
          <h2 className="title reveal">
            Have a manual process
            <br />
            eating your team&apos;s time?
          </h2>
          <p className="cta-sub reveal">
            Let&apos;s scope it on a free 20-minute call. No obligation, no sales pitch — just an honest look at
            what&apos;s worth automating.
          </p>
          <button
            type="button"
            onClick={() => openModal('intake')}
            className="btn btn-white reveal"
            style={{ border: 'none' }}
          >
            💬 Book Free Call →
          </button>
          <p className="cta-email reveal">
            Or direct call:{' '}
            <button
              type="button"
              onClick={() => openModal('call')}
              style={{
                background: 'none',
                border: 'none',
                color: '#fff',
                fontWeight: 600,
                cursor: 'pointer',
                fontSize: 'inherit',
                fontFamily: 'inherit',
              }}
            >
              +91 6303862018
            </button>{' '}
            · <a href="mailto:theashfaq02@gmail.com">theashfaq02@gmail.com</a>
          </p>
        </div>
      </section>

      <footer>
        <div className="container foot-inner">
          <div className="foot-copy">© 2025 Mohd Ashfaq · AI Automation &amp; Integration · Hyderabad</div>
          <div className="foot-links">
            <a
              href="https://github.com/your-github"
              target="_blank"
              rel="noopener noreferrer"
              className="foot-link"
              title="GitHub"
              aria-label="GitHub"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 0 .315.225.69.825.57A12.02 12.02 0 0 0 24 12c0-6.63-5.37-12-12-12z" />
              </svg>
            </a>
            <a
              href="https://linkedin.com/in/your-linkedin"
              target="_blank"
              rel="noopener noreferrer"
              className="foot-link"
              title="LinkedIn"
              aria-label="LinkedIn"
            >
              <svg width="16" height="16" viewBox="0 0 24 24" fill="currentColor">
                <path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 0 1-2.063-2.065 2.064 2.064 0 1 1 2.063 2.065zm1.782 13.019H3.555V9h3.564v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z" />
              </svg>
            </a>
            <a href="mailto:theashfaq02@gmail.com" className="foot-link" title="Email" aria-label="Email">
              <svg
                width="16"
                height="16"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
              >
                <path d="M4 4h16c1.1 0 2 .9 2 2v12c0 1.1-.9 2-2 2H4c-1.1 0-2-.9-2-2V6c0-1.1.9-2 2-2z" />
                <polyline points="22,6 12,13 2,6" />
              </svg>
            </a>
          </div>
          <a href="#hero" className="back-top">
            ↑ Back to top
          </a>
        </div>
      </footer>

      <div id="sticky-cta" className={showStickyCta ? 'show' : ''}>
        <button
          type="button"
          onClick={() => openModal('intake')}
          className="sticky-btn"
          style={{ border: 'none', cursor: 'pointer' }}
        >
          💬 Book Free Call
        </button>
      </div>

      <button
        type="button"
        id="hermes-badge"
        onClick={() => openModal('chat')}
        title="Chat with FALTU AI / Scope Project"
      >
        <div className="h-pulse-wrap">
          <div className="h-pulse-ring" />
          ⚡
        </div>
        <div className="h-badge-body">
          <div className="h-badge-title">
            FALTU AI <span className="h-status-dot" />
          </div>
          <div className="h-badge-sub">Ask AI / Scope Project</div>
        </div>
      </button>

      <HermesModal
        open={modalOpen}
        initialTab={modalTab}
        packageHint={packageHint}
        onClose={() => setModalOpen(false)}
      />
    </div>
  );
}
