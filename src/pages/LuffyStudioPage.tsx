import { Suspense, useState } from 'react';
import { Link } from 'react-router-dom';
import { Canvas } from '@react-three/fiber';
import { ContactShadows, Environment, OrbitControls } from '@react-three/drei';
import { LuffyModel, type LuffyExpression } from '../features/luffy/LuffyModel';

const ANIMATION_GROUPS = [
  {
    label: 'Essential',
    clips: ['Idle', 'Breathing', 'Blink', 'Walk', 'Run', 'Jump', 'Land'],
  },
  {
    label: 'Combat',
    clips: ['Fighting_Stance', 'Punch', 'Kick', 'Dodge', 'Combat_Combo'],
  },
  {
    label: 'Personality',
    clips: ['Laugh', 'Angry', 'Victory', 'Happy'],
  },
  {
    label: 'Gum-Gum Specials',
    clips: ['Rubber_Arm_Stretch', 'Gum_Gum_Punch', 'Gum_Gum_Attack', 'Elastic_Body'],
  },
] as const;

const EXPRESSIONS: LuffyExpression[] = [
  'Neutral',
  'Smile',
  'Laugh',
  'Angry',
  'Surprised',
  'Eyes_Closed',
  'Determined',
  'Mouth_Open',
  'Blink',
];

export default function LuffyStudioPage() {
  const [animation, setAnimation] = useState<string>('Idle');
  const [expression, setExpression] = useState<LuffyExpression>('Smile');

  return (
    <div className="flex h-screen flex-col bg-[#080a0f] font-sans text-slate-200">
      <header className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 bg-[#0f131a] px-5 py-3">
        <div className="flex items-center gap-3">
          <div className="grid h-9 w-9 place-items-center rounded-lg border border-amber-500/40 bg-amber-500/15 font-mono text-sm font-bold text-amber-300">
            3D
          </div>
          <div>
            <h1 className="text-sm font-bold text-white">Luffy 3D Character &amp; Animation Controller</h1>
            <p className="text-xs text-slate-400">
              React Three Fiber + Drei · 20 Named Clips · 9 Facial Expressions · Gum-Gum Stretch
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <Link
            to="/orbital"
            className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]"
          >
            3D Swarm
          </Link>
          <Link
            to="/brain"
            className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]"
          >
            Brain Hub
          </Link>
          <Link
            to="/"
            className="rounded-md border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs text-slate-200 hover:bg-white/[0.08]"
          >
            Portfolio
          </Link>
        </div>
      </header>

      <div className="grid flex-1 grid-cols-1 overflow-hidden lg:grid-cols-[1fr_340px]">
        <div className="relative h-full w-full bg-gradient-to-b from-[#0d131f] to-[#06080d]">
          <Canvas camera={{ position: [0, 1.35, 3.4], fov: 42 }} dpr={[1, 2]}>
            <ambientLight intensity={0.7} />
            <directionalLight position={[4, 6, 4]} intensity={1.8} />
            <directionalLight position={[-4, 3, -3]} intensity={0.7} color="#bae6fd" />
            <Suspense fallback={null}>
              <LuffyModel animationName={animation} expression={expression} />
              <Environment preset="studio" />
              <ContactShadows position={[0, 0, 0]} opacity={0.45} scale={6} blur={2} />
            </Suspense>
            <OrbitControls target={[0, 0.95, 0]} minDistance={1.5} maxDistance={7} />
          </Canvas>
          <div className="pointer-events-none absolute bottom-4 left-4 rounded-lg border border-white/10 bg-black/50 px-3 py-1.5 font-mono text-[11px] text-slate-300 backdrop-blur-xs">
            Clip: <span className="text-amber-300">{animation}</span> · Expression:{' '}
            <span className="text-emerald-300">{expression}</span>
          </div>
        </div>

        <aside className="space-y-5 overflow-y-auto border-l border-white/10 bg-[#0f131a] p-4">
          <div>
            <h2 className="mb-2 font-mono text-[11px] font-bold uppercase tracking-wider text-emerald-400">
              Facial Expressions
            </h2>
            <div className="flex flex-wrap gap-1.5">
              {EXPRESSIONS.map((expr) => (
                <button
                  key={expr}
                  type="button"
                  onClick={() => setExpression(expr)}
                  className={`rounded-md border px-2.5 py-1 text-xs font-medium transition ${
                    expression === expr
                      ? 'border-emerald-500/50 bg-emerald-500/15 text-emerald-300'
                      : 'border-white/10 bg-black/25 text-slate-300 hover:border-white/25'
                  }`}
                >
                  {expr.replace('_', ' ')}
                </button>
              ))}
            </div>
          </div>

          {ANIMATION_GROUPS.map((group) => (
            <div key={group.label}>
              <h2 className="mb-2 font-mono text-[11px] font-bold uppercase tracking-wider text-amber-400">
                {group.label}
              </h2>
              <div className="flex flex-wrap gap-1.5">
                {group.clips.map((clip) => (
                  <button
                    key={clip}
                    type="button"
                    onClick={() => setAnimation(clip)}
                    className={`rounded-md border px-2.5 py-1 font-mono text-[11px] transition ${
                      animation === clip
                        ? 'border-amber-500/50 bg-amber-500/20 text-amber-200'
                        : 'border-white/10 bg-black/25 text-slate-300 hover:border-white/25'
                    }`}
                  >
                    {clip.replace(/_/g, ' ')}
                  </button>
                ))}
              </div>
            </div>
          ))}
        </aside>
      </div>
    </div>
  );
}
