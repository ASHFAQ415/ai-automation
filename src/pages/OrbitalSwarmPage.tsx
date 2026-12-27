import { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  OrbitalCanvas,
  type OrbitalCanvasHandle,
  type SelectedPodInfo,
  type TacticalMode,
} from '../features/orbital/OrbitalCanvas';
import '../styles/orbitalSwarm.css';

const DEFAULT_INSPECTOR: SelectedPodInfo = {
  badge: 'FUSION CORE NEXUS',
  title: 'F.A.L.T.U COGNITIVE CORE',
  desc: 'Supreme master intelligence nexus presiding over all 35 specialist dots, lead verification gates, and autonomous delivery pipelines.',
  model: 'Ollama + Cloud Cascade',
  podType: 'Fusion Plasma Core',
  cmd: '/intelligence',
  latency: '12ms',
  rawName: 'F.A.L.T.U Core',
};

export default function OrbitalSwarmPage() {
  const canvasHandleRef = useRef<OrbitalCanvasHandle | null>(null);
  const [mode, setMode] = useState<TacticalMode>('swarm');
  const [isRotating, setIsRotating] = useState(true);
  const [speedVal, setSpeedVal] = useState(100);
  const [totalDots, setTotalDots] = useState(35);
  const [altitudeKm, setAltitudeKm] = useState(415);
  const [clock, setClock] = useState('00:00:00 UTC');
  const [inspector, setInspector] = useState<SelectedPodInfo>(DEFAULT_INSPECTOR);
  const [dispatchNotice, setDispatchNotice] = useState<string | null>(null);

  useEffect(() => {
    const tick = () => setClock(`${new Date().toISOString().slice(11, 19)} UTC`);
    tick();
    const id = window.setInterval(tick, 1000);
    return () => window.clearInterval(id);
  }, []);

  const handleModeSwitch = (nextMode: TacticalMode) => {
    setMode(nextMode);
    canvasHandleRef.current?.switchMode(nextMode);
  };

  const handleDispatch = () => {
    setDispatchNotice(
      `[F.A.L.T.U Protocol Dispatched] Specialist: ${inspector.rawName} · Mode: Autonomous Execution · Contract Invariants: Cryptographically Locked.`
    );
    window.setTimeout(() => setDispatchNotice(null), 4000);
  };

  return (
    <div className="orb-root">
      <OrbitalCanvas
        ref={canvasHandleRef}
        isRotating={isRotating}
        speedMultiplier={speedVal / 100}
        onSelectNode={setInspector}
        onTopologyLoaded={(count, alt) => {
          setTotalDots(count);
          setAltitudeKm(alt);
        }}
      />

      <div className="orb-hud-layer">
        <header className="orb-hud-header orb-interactive">
          <div className="orb-brand-wrap">
            <div className="orb-solar-core" />
            <div className="orb-brand-title">
              <h1>
                F.A.L.T.U 3D ORBITAL SWARM <span className="orb-badge">COGNITIVE NEXUS</span>
              </h1>
            </div>
          </div>

          <div className="orb-header-stats">
            <div className="orb-stat-item">
              <span className="orb-stat-label">System State</span>
              <span className="orb-stat-val" style={{ color: 'var(--emerald)' }}>
                ● NOMINAL 100%
              </span>
            </div>
            <div className="orb-stat-item">
              <span className="orb-stat-label">Active Swarm</span>
              <span className="orb-stat-val" style={{ color: 'var(--gold)' }}>
                {totalDots} SPECIALISTS
              </span>
            </div>
            <div className="orb-stat-item">
              <span className="orb-stat-label">Spacecraft</span>
              <span className="orb-stat-val">ISS ({altitudeKm} KM)</span>
            </div>
            <div className="orb-stat-item">
              <span className="orb-stat-label">Telemetry Clock</span>
              <span className="orb-stat-val">{clock}</span>
            </div>
          </div>
        </header>

        <div className="orb-controls-left orb-interactive">
          <div className="orb-control-card">
            <h3>Tactical Views</h3>
            <div className="orb-mode-group">
              <button
                type="button"
                className={`orb-btn ${mode === 'swarm' ? 'active' : ''}`}
                onClick={() => handleModeSwitch('swarm')}
              >
                <span>Cybernetic Swarm</span>
              </button>
              <button
                type="button"
                className={`orb-btn ${mode === 'dag' ? 'active' : ''}`}
                onClick={() => handleModeSwitch('dag')}
              >
                <span>Lead-to-Cash DAG</span>
              </button>
              <button
                type="button"
                className={`orb-btn ${mode === 'satellite' ? 'active' : ''}`}
                onClick={() => handleModeSwitch('satellite')}
              >
                <span>God&apos;s Eye Satellites</span>
              </button>
            </div>
          </div>

          <div className="orb-control-card">
            <h3>Navigation</h3>
            <div className="orb-mode-group">
              <button type="button" className="orb-btn" onClick={() => canvasHandleRef.current?.focusCore()}>
                <span>Focus Nexus Core</span>
              </button>
              <button type="button" className="orb-btn" onClick={() => canvasHandleRef.current?.resetCamera()}>
                <span>Reset Orbital View</span>
              </button>
              <button type="button" className="orb-btn" onClick={() => setIsRotating((r) => !r)}>
                <span>{isRotating ? 'Pause Rotation' : 'Resume Rotation'}</span>
              </button>
              <Link to="/brain" className="orb-btn">
                <span>F.A.L.T.U Brain Hub</span>
              </Link>
              <Link to="/" className="orb-btn">
                <span>Client Pitch Portal</span>
              </Link>
            </div>
          </div>
        </div>

        <div className="orb-right-panel orb-interactive">
          <div className="orb-node-card">
            <span className="orb-node-badge">{inspector.badge}</span>
            <h2 className="orb-node-title">{inspector.title}</h2>
            <p className="orb-node-desc">{inspector.desc}</p>

            <div className="orb-node-meta">
              <div>
                <span style={{ color: 'var(--text-dim)', display: 'block', fontSize: '0.62rem' }}>
                  MODEL CASCADE
                </span>
                <span style={{ color: 'var(--gold)' }}>{inspector.model}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-dim)', display: 'block', fontSize: '0.62rem' }}>
                  POD ARCHETYPE
                </span>
                <span style={{ color: '#fff' }}>{inspector.podType}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-dim)', display: 'block', fontSize: '0.62rem' }}>
                  COMMAND
                </span>
                <span style={{ color: 'var(--amber)' }}>{inspector.cmd}</span>
              </div>
              <div>
                <span style={{ color: 'var(--text-dim)', display: 'block', fontSize: '0.62rem' }}>
                  LATENCY
                </span>
                <span style={{ color: 'var(--emerald)' }}>{inspector.latency}</span>
              </div>
            </div>

            <button type="button" className="orb-action-btn" onClick={handleDispatch}>
              DISPATCH PROTOCOL
            </button>
            {dispatchNotice && (
              <div className="rounded-lg border border-amber-400/40 bg-amber-500/10 p-2 font-mono text-[11px] text-amber-200">
                {dispatchNotice}
              </div>
            )}
          </div>
        </div>

        <footer className="orb-hud-bottom orb-interactive">
          <div>
            <span style={{ color: 'var(--text-dim)' }}>COCKPIT CONTROLS:</span>{' '}
            <span style={{ color: '#fff' }}>
              Left-Drag: Rotate | Right-Drag: Pan | Scroll: Zoom | Click any 3D Agent Pod
            </span>
          </div>

          <div className="orb-speed-wrap">
            <label htmlFor="orbit-speed-slider" style={{ color: 'var(--text-dim)' }}>
              ORBIT VELOCITY:
            </label>
            <input
              id="orbit-speed-slider"
              type="range"
              min={0}
              max={300}
              value={speedVal}
              onChange={(e) => setSpeedVal(Number(e.target.value))}
            />
            <span style={{ color: 'var(--gold)' }}>{(speedVal / 100).toFixed(1)}x</span>
          </div>
        </footer>
      </div>
    </div>
  );
}
