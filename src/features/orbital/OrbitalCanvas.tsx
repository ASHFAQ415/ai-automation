import { useEffect, useImperativeHandle, useRef, forwardRef } from 'react';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import type { OrbitalNode, OrbitalTopologyResponse } from '../../types/api';

export type TacticalMode = 'swarm' | 'dag' | 'satellite';

export interface SelectedPodInfo {
  badge: string;
  title: string;
  desc: string;
  model: string;
  podType: string;
  cmd: string;
  latency: string;
  rawName: string;
}

export interface OrbitalCanvasHandle {
  focusCore: () => void;
  resetCamera: () => void;
  switchMode: (mode: TacticalMode) => void;
}

interface OrbitalCanvasProps {
  isRotating: boolean;
  speedMultiplier: number;
  onSelectNode: (info: SelectedPodInfo) => void;
  onTopologyLoaded: (count: number, altitudeKm: number) => void;
}

interface PhotonPacket {
  line: THREE.Line;
  packet: THREE.Mesh;
  target: THREE.Group;
  progress: number;
  speed: number;
}

function generateFallbackTopology(): OrbitalTopologyResponse {
  return {
    shells: [
      { id: 'orbit_core', name: 'Core Strategy', radius: 140, inclination: 0, speed: 0.0055, color: '#00f2fe' },
      { id: 'orbit_eng', name: 'Engineering', radius: 240, inclination: 0, speed: 0.0038, color: '#a855f7' },
      { id: 'orbit_outer', name: 'Verification & Growth', radius: 340, inclination: 0, speed: 0.0024, color: '#00df89' },
    ],
    nodes: [
      { id: 'intelligence', name: 'IntelligenceDot', role: 'F.A.L.T.U Cognitive Swarm Nexus', pod_type: 'strategy_nexus', orbit_radius: 140, speed: 0.0055, phase: 0, color: '#ffaa00', provider: 'openrouter' },
      { id: 'lead', name: 'LeadDot', role: 'Inbound Prospect Triage & CRM', pod_type: 'data_cylinder', orbit_radius: 140, speed: 0.0055, phase: 1.25, color: '#00f2fe', provider: 'ollama' },
      { id: 'sales', name: 'SalesDot', role: 'Quotes, Commercials & Invoicing', pod_type: 'data_cylinder', orbit_radius: 140, speed: 0.0055, phase: 2.5, color: '#00f2fe', provider: 'groq' },
      { id: 'architect', name: 'ArchitectDot', role: 'Deep-Module & AST Sentinel', pod_type: 'server_cluster', orbit_radius: 240, speed: 0.0038, phase: 0, color: '#a855f7', provider: 'ollama' },
      { id: 'opencode', name: 'OpenCodeDot', role: 'Full-Stack Code Synthesis', pod_type: 'server_cluster', orbit_radius: 240, speed: 0.0038, phase: 1.5, color: '#a855f7', provider: 'openrouter' },
      { id: 'build', name: 'BuildDot', role: 'Autonomous Deliverable Assembler', pod_type: 'server_cluster', orbit_radius: 340, speed: 0.0024, phase: 0, color: '#00df89', provider: 'ollama' },
      { id: 'qa', name: 'QALeadDot', role: 'Playwright Headless Browser QA', pod_type: 'hologram_screen', orbit_radius: 340, speed: 0.0024, phase: 1.2, color: '#00df89', provider: 'ollama' },
      { id: 'growth', name: 'GrowthDot', role: 'SEO, Sitemap, GA4 & AEO Engine', pod_type: 'hologram_screen', orbit_radius: 340, speed: 0.0024, phase: 2.4, color: '#00df89', provider: 'openrouter' },
      { id: 'spatial', name: 'SpatialDot', role: "God's Eye View & Orbital TLE", pod_type: 'satellite_station', orbit_radius: 340, speed: 0.0024, phase: 3.6, color: '#00df89', provider: 'ollama' },
    ],
    links: [],
  };
}

function createSunCoronaTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 512;
  const ctx = c.getContext('2d')!;
  const g = ctx.createRadialGradient(256, 256, 12, 256, 256, 250);
  g.addColorStop(0, 'rgba(255, 255, 255, 1)');
  g.addColorStop(0.15, 'rgba(255, 235, 120, 0.95)');
  g.addColorStop(0.35, 'rgba(255, 160, 20, 0.7)');
  g.addColorStop(0.65, 'rgba(255, 90, 0, 0.28)');
  g.addColorStop(0.88, 'rgba(255, 40, 0, 0.08)');
  g.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, 512, 512);
  const tex = new THREE.CanvasTexture(c);
  tex.minFilter = THREE.LinearFilter;
  return tex;
}

function createRadarFloorTexture(): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 2048;
  c.height = 2048;
  const ctx = c.getContext('2d')!;
  const cx = 1024;
  const cy = 1024;
  ctx.clearRect(0, 0, 2048, 2048);

  const bgGrad = ctx.createRadialGradient(cx, cy, 50, cx, cy, 980);
  bgGrad.addColorStop(0, 'rgba(2, 10, 28, 0.94)');
  bgGrad.addColorStop(0.55, 'rgba(1, 6, 18, 0.88)');
  bgGrad.addColorStop(0.92, 'rgba(0, 3, 10, 0.95)');
  bgGrad.addColorStop(1, 'rgba(0, 0, 0, 0)');
  ctx.fillStyle = bgGrad;
  ctx.beginPath();
  ctx.arc(cx, cy, 1000, 0, Math.PI * 2);
  ctx.fill();

  const ringRadii = [130, 240, 380, 520, 680, 840, 960];
  ringRadii.forEach((r, idx) => {
    ctx.strokeStyle = idx === 3 ? 'rgba(255, 170, 0, 0.65)' : 'rgba(0, 242, 254, 0.42)';
    ctx.lineWidth = idx === 3 || idx === 5 ? 3.5 : 1.8;
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.stroke();

    ctx.strokeStyle = 'rgba(0, 242, 254, 0.22)';
    ctx.lineWidth = 1;
    ctx.setLineDash([8, 12]);
    ctx.beginPath();
    ctx.arc(cx, cy, r + 18, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
  });

  for (let i = 0; i < 16; i++) {
    const angle = (i * Math.PI * 2) / 16;
    ctx.strokeStyle = i % 4 === 0 ? 'rgba(255, 170, 0, 0.5)' : 'rgba(0, 242, 254, 0.28)';
    ctx.lineWidth = i % 4 === 0 ? 2.5 : 1.2;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(angle) * 130, cy + Math.sin(angle) * 130);
    ctx.lineTo(cx + Math.cos(angle) * 980, cy + Math.sin(angle) * 980);
    ctx.stroke();

    const tx = cx + Math.cos(angle) * 840;
    const ty = cy + Math.sin(angle) * 840;
    ctx.fillStyle = '#00f2fe';
    ctx.beginPath();
    ctx.arc(tx, ty, 5, 0, Math.PI * 2);
    ctx.fill();
  }

  for (let deg = 0; deg < 360; deg += 3) {
    const rad = (deg * Math.PI) / 180;
    const isMajor = deg % 15 === 0;
    const rIn = isMajor ? 935 : 952;
    const rOut = 965;
    ctx.strokeStyle = isMajor ? 'rgba(0, 242, 254, 0.8)' : 'rgba(0, 242, 254, 0.35)';
    ctx.lineWidth = isMajor ? 2.5 : 1;
    ctx.beginPath();
    ctx.moveTo(cx + Math.cos(rad) * rIn, cy + Math.sin(rad) * rIn);
    ctx.lineTo(cx + Math.cos(rad) * rOut, cy + Math.sin(rad) * rOut);
    ctx.stroke();
  }

  const tex = new THREE.CanvasTexture(c);
  tex.minFilter = THREE.LinearFilter;
  return tex;
}

function createHologramScreenTexture(agentName: string, podType: string): THREE.CanvasTexture {
  const c = document.createElement('canvas');
  c.width = 512;
  c.height = 320;
  const ctx = c.getContext('2d')!;
  ctx.fillStyle = 'rgba(2, 16, 36, 0.95)';
  ctx.fillRect(0, 0, 512, 320);

  ctx.strokeStyle = '#00f2fe';
  ctx.lineWidth = 4;
  ctx.strokeRect(6, 6, 500, 308);

  ctx.fillStyle = 'rgba(0, 242, 254, 0.28)';
  ctx.fillRect(10, 10, 492, 42);
  ctx.fillStyle = '#00f2fe';
  ctx.font = 'bold 22px monospace';
  ctx.fillText(`SYS.NODE: ${(agentName || 'AGENT').toUpperCase()}`, 24, 38);

  ctx.fillStyle = '#00df89';
  ctx.beginPath();
  ctx.arc(480, 31, 7, 0, Math.PI * 2);
  ctx.fill();

  ctx.strokeStyle = 'rgba(0, 242, 254, 0.1)';
  ctx.lineWidth = 1;
  for (let y = 60; y < 310; y += 8) {
    ctx.beginPath();
    ctx.moveTo(10, y);
    ctx.lineTo(502, y);
    ctx.stroke();
  }

  ctx.strokeStyle = '#00f2fe';
  ctx.lineWidth = 3;
  ctx.beginPath();
  for (let x = 30; x < 280; x += 10) {
    const y = 140 + Math.sin(x * 0.08) * 35 + Math.cos(x * 0.03) * 15;
    if (x === 30) ctx.moveTo(x, y);
    else ctx.lineTo(x, y);
  }
  ctx.stroke();

  const bars = [0.8, 0.6, 0.95, 0.45, 0.75, 0.88, 0.65];
  bars.forEach((b, i) => {
    ctx.fillStyle = i === 2 ? '#ffaa00' : 'rgba(0, 242, 254, 0.85)';
    ctx.fillRect(320 + i * 22, 220 - b * 110, 15, b * 110);
  });

  ctx.fillStyle = 'rgba(255, 255, 255, 0.85)';
  ctx.font = '14px monospace';
  ctx.fillText(`TYPE: ${podType.toUpperCase()}`, 30, 240);
  ctx.fillText('GATE: 13-POINT VERIFIED', 30, 265);
  ctx.fillText('STATUS: AUTONOMOUS_ACTIVE', 30, 290);

  const tex = new THREE.CanvasTexture(c);
  tex.minFilter = THREE.LinearFilter;
  return tex;
}

function createAgentBadgeSprite(label: string, colorHex: string): THREE.Sprite {
  const canvas = document.createElement('canvas');
  canvas.width = 256;
  canvas.height = 64;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = 'rgba(4, 10, 26, 0.92)';
  ctx.strokeStyle = colorHex || '#00f2fe';
  ctx.lineWidth = 3;
  ctx.beginPath();
  if (ctx.roundRect) {
    ctx.roundRect(8, 8, 240, 48, 10);
  } else {
    ctx.rect(8, 8, 240, 48);
  }
  ctx.fill();
  ctx.stroke();

  ctx.shadowColor = colorHex || '#00f2fe';
  ctx.shadowBlur = 10;
  ctx.fillStyle = '#ffffff';
  ctx.font = 'bold 20px "JetBrains Mono", monospace';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  const cleanLabel = (label.length > 13 ? `${label.slice(0, 11)}..` : label).toUpperCase();
  ctx.fillText(cleanLabel, 128, 32);

  const texture = new THREE.CanvasTexture(canvas);
  texture.minFilter = THREE.LinearFilter;
  const mat = new THREE.SpriteMaterial({ map: texture, transparent: true, depthWrite: false });
  const sprite = new THREE.Sprite(mat);
  sprite.scale.set(22, 5.5, 1);
  sprite.position.y = 20;
  return sprite;
}

function createPedestalMesh(color: THREE.Color, radius = 16): THREE.Group {
  const group = new THREE.Group();
  const baseGeo = new THREE.CylinderGeometry(radius, radius * 1.15, 2.5, 32);
  const baseMat = new THREE.MeshStandardMaterial({ color: 0x0a1628, metalness: 0.9, roughness: 0.2 });
  const base = new THREE.Mesh(baseGeo, baseMat);
  base.position.y = 1;
  group.add(base);

  const ringGeo = new THREE.TorusGeometry(radius, 0.65, 8, 32);
  const ringMat = new THREE.MeshBasicMaterial({ color });
  const ring = new THREE.Mesh(ringGeo, ringMat);
  ring.rotation.x = Math.PI / 2;
  ring.position.y = 2.4;
  group.add(ring);

  const coneGeo = new THREE.CylinderGeometry(radius * 0.85, radius * 0.4, 9, 16, 1, true);
  const coneMat = new THREE.MeshBasicMaterial({
    color,
    transparent: true,
    opacity: 0.22,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
  });
  const cone = new THREE.Mesh(coneGeo, coneMat);
  cone.position.y = 6.5;
  group.add(cone);
  return group;
}

function createPodMesh(podType: string, colorHex: string, agentName: string): THREE.Group {
  const group = new THREE.Group();
  const color = new THREE.Color(colorHex || '#00f2fe');
  group.add(createPedestalMesh(color, 16));

  if (podType === 'data_cylinder') {
    for (let i = 0; i < 3; i++) {
      const disk = new THREE.Mesh(
        new THREE.CylinderGeometry(7.5, 7.5, 3.5, 24),
        new THREE.MeshStandardMaterial({ color: 0x112233, metalness: 0.95, roughness: 0.1 })
      );
      disk.position.y = 4.5 + i * 5;
      group.add(disk);

      const glowRing = new THREE.Mesh(
        new THREE.TorusGeometry(8, 0.5, 8, 24),
        new THREE.MeshBasicMaterial({ color })
      );
      glowRing.rotation.x = Math.PI / 2;
      glowRing.position.y = 4.5 + i * 5;
      group.add(glowRing);
    }
    const innerCore = new THREE.Mesh(
      new THREE.CylinderGeometry(5.5, 5.5, 14, 16),
      new THREE.MeshBasicMaterial({
        color,
        transparent: true,
        opacity: 0.8,
        blending: THREE.AdditiveBlending,
      })
    );
    innerCore.position.y = 9.5;
    group.add(innerCore);
  } else if (podType === 'hologram_screen') {
    const stand = new THREE.Mesh(
      new THREE.CylinderGeometry(1.2, 2.4, 11, 12),
      new THREE.MeshStandardMaterial({ color: 0x223344, metalness: 0.9, roughness: 0.2 })
    );
    stand.position.y = 6;
    group.add(stand);

    const kb = new THREE.Mesh(
      new THREE.BoxGeometry(10, 1.2, 6),
      new THREE.MeshStandardMaterial({ color: 0x091424, metalness: 0.8 })
    );
    kb.position.set(0, 10, 4);
    kb.rotation.x = 0.25;
    group.add(kb);

    const screen = new THREE.Mesh(
      new THREE.PlaneGeometry(16, 10.5),
      new THREE.MeshBasicMaterial({
        map: createHologramScreenTexture(agentName, podType),
        side: THREE.DoubleSide,
      })
    );
    screen.position.set(0, 15, 0);
    screen.rotation.x = -0.15;
    group.add(screen);

    const frame = new THREE.Mesh(
      new THREE.RingGeometry(8, 8.8, 4),
      new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide })
    );
    frame.position.set(0, 15, -0.05);
    frame.rotation.x = -0.15;
    group.add(frame);
  } else if (podType === 'server_cluster') {
    const offsets: Array<[number, number]> = [
      [-3.5, -3.5],
      [3.5, -3.5],
      [-3.5, 3.5],
      [3.5, 3.5],
    ];
    offsets.forEach(([ox, oz]) => {
      const rack = new THREE.Mesh(
        new THREE.BoxGeometry(3.6, 13, 3.6),
        new THREE.MeshStandardMaterial({ color: 0x081326, metalness: 0.95, roughness: 0.15 })
      );
      rack.position.set(ox, 7.5, oz);
      group.add(rack);

      const led = new THREE.Mesh(
        new THREE.PlaneGeometry(0.8, 10),
        new THREE.MeshBasicMaterial({ color, side: THREE.DoubleSide })
      );
      led.position.set(ox, 7.5, oz + 1.85);
      group.add(led);
    });
  } else if (podType === 'satellite_station') {
    const body = new THREE.Mesh(
      new THREE.SphereGeometry(5.5, 16, 16),
      new THREE.MeshStandardMaterial({ color: 0xddeeff, metalness: 0.98, roughness: 0.05 })
    );
    body.position.y = 11;
    group.add(body);

    const panel = new THREE.Mesh(
      new THREE.BoxGeometry(16, 0.4, 4.5),
      new THREE.MeshStandardMaterial({ color: 0x113366, metalness: 0.8, roughness: 0.3 })
    );
    panel.position.y = 11;
    group.add(panel);

    const satRing = new THREE.Mesh(
      new THREE.TorusGeometry(8, 0.3, 8, 24),
      new THREE.MeshBasicMaterial({ color })
    );
    satRing.rotation.x = Math.PI / 3;
    satRing.position.y = 11;
    group.add(satRing);
  } else {
    const oct = new THREE.Mesh(
      new THREE.OctahedronGeometry(6.5),
      new THREE.MeshStandardMaterial({
        color,
        metalness: 0.3,
        roughness: 0.1,
        emissive: color,
        emissiveIntensity: 0.6,
      })
    );
    oct.position.y = 11;
    group.add(oct);

    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(10, 0.4, 8, 32),
      new THREE.MeshBasicMaterial({ color: 0xffaa00 })
    );
    ring.rotation.x = Math.PI / 2;
    ring.position.y = 11;
    group.add(ring);
  }

  group.add(createAgentBadgeSprite(agentName || 'AGENT', colorHex));
  return group;
}

function disposeObject3D(obj: THREE.Object3D): void {
  obj.traverse((child) => {
    const mesh = child as THREE.Mesh;
    if (mesh.geometry) {
      mesh.geometry.dispose();
    }
    const mat = mesh.material;
    if (Array.isArray(mat)) {
      mat.forEach((m) => {
        if ('map' in m && m.map instanceof THREE.Texture) m.map.dispose();
        m.dispose();
      });
    } else if (mat) {
      if ('map' in mat && mat.map instanceof THREE.Texture) mat.map.dispose();
      mat.dispose();
    }
  });
}

export const OrbitalCanvas = forwardRef<OrbitalCanvasHandle, OrbitalCanvasProps>(
  function OrbitalCanvas({ isRotating, speedMultiplier, onSelectNode, onTopologyLoaded }, ref) {
    const canvasRef = useRef<HTMLCanvasElement | null>(null);
    const rotatingRef = useRef(isRotating);
    const speedRef = useRef(speedMultiplier);
    const onSelectRef = useRef(onSelectNode);
    const onLoadedRef = useRef(onTopologyLoaded);

    rotatingRef.current = isRotating;
    speedRef.current = speedMultiplier;
    onSelectRef.current = onSelectNode;
    onLoadedRef.current = onTopologyLoaded;

    const sceneCtrlRef = useRef<{
      camera: THREE.PerspectiveCamera;
      controls: OrbitControls;
      nodeObjects: THREE.Group[];
      setCameraTarget: (pos: THREE.Vector3 | null, node: THREE.Group | null) => void;
    } | null>(null);

    useImperativeHandle(ref, () => ({
      focusCore() {
        const ctrl = sceneCtrlRef.current;
        if (!ctrl) return;
        ctrl.setCameraTarget(new THREE.Vector3(0, 160, 360), null);
        onSelectRef.current({
          badge: 'FUSION CORE NEXUS',
          title: 'F.A.L.T.U COGNITIVE CORE',
          desc: 'Supreme master intelligence nexus presiding over all 35 specialist dots, lead verification gates, and autonomous delivery pipelines.',
          model: 'Ollama + Cloud Cascade',
          podType: 'Fusion Plasma Core',
          cmd: '/intelligence',
          latency: '12ms',
          rawName: 'F.A.L.T.U Core',
        });
      },
      resetCamera() {
        const ctrl = sceneCtrlRef.current;
        if (!ctrl) return;
        ctrl.setCameraTarget(new THREE.Vector3(0, 380, 720), null);
        ctrl.controls.target.set(0, 0, 0);
      },
      switchMode(mode: TacticalMode) {
        const ctrl = sceneCtrlRef.current;
        if (!ctrl) return;
        if (mode === 'dag') {
          ctrl.nodeObjects.forEach((pod, idx) => {
            pod.userData.orbitRadius = 160 + (idx % 6) * 45;
          });
        } else if (mode === 'satellite') {
          ctrl.setCameraTarget(new THREE.Vector3(0, 750, 420), null);
        } else {
          ctrl.setCameraTarget(new THREE.Vector3(0, 380, 720), null);
          ctrl.controls.target.set(0, 0, 0);
        }
      },
    }));

    useEffect(() => {
      const canvas = canvasRef.current;
      if (!canvas) return;

      let disposed = false;
      let rafId = 0;

      const width = window.innerWidth;
      const height = window.innerHeight;

      const scene = new THREE.Scene();
      scene.fog = new THREE.FogExp2(0x02050e, 0.0009);

      const camera = new THREE.PerspectiveCamera(46, width / height, 1, 4000);
      camera.position.set(0, 380, 720);

      const renderer = new THREE.WebGLRenderer({
        canvas,
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
      renderer.setSize(width, height);
      renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
      renderer.toneMapping = THREE.ACESFilmicToneMapping;
      renderer.toneMappingExposure = 1.35;

      const controls = new OrbitControls(camera, renderer.domElement);
      controls.enableDamping = true;
      controls.dampingFactor = 0.05;
      controls.maxDistance = 1800;
      controls.minDistance = 60;
      controls.target.set(0, 0, 0);

      let composer: EffectComposer | null = null;
      try {
        const renderPass = new RenderPass(scene, camera);
        const bloomPass = new UnrealBloomPass(new THREE.Vector2(width, height), 1.4, 0.6, 0.22);
        composer = new EffectComposer(renderer);
        composer.addPass(renderPass);
        composer.addPass(bloomPass);
      } catch {
        composer = null;
      }

      // Lights
      scene.add(new THREE.AmbientLight(0xffffff, 0.7));
      scene.add(new THREE.PointLight(0xffaa00, 5.5, 1200));
      const cyanRim = new THREE.DirectionalLight(0x00f2fe, 1.4);
      cyanRim.position.set(-400, 250, 400);
      scene.add(cyanRim);
      const purpleRim = new THREE.DirectionalLight(0xa855f7, 1.1);
      purpleRim.position.set(400, -150, -400);
      scene.add(purpleRim);

      // Radar floor + Starfield
      const radarMesh = new THREE.Mesh(
        new THREE.PlaneGeometry(1000, 1000),
        new THREE.MeshBasicMaterial({
          map: createRadarFloorTexture(),
          transparent: true,
          opacity: 0.85,
          side: THREE.DoubleSide,
          depthWrite: false,
        })
      );
      radarMesh.rotation.x = -Math.PI / 2;
      radarMesh.position.y = -2;
      scene.add(radarMesh);

      const starsGeo = new THREE.BufferGeometry();
      const count = 1800;
      const pos = new Float32Array(count * 3);
      for (let i = 0; i < count * 3; i += 3) {
        pos[i] = (Math.random() - 0.5) * 2800;
        pos[i + 1] = (Math.random() - 0.5) * 2800;
        pos[i + 2] = (Math.random() - 0.5) * 2800;
      }
      starsGeo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
      scene.add(
        new THREE.Points(
          starsGeo,
          new THREE.PointsMaterial({ color: 0x55ccff, size: 1.8, transparent: true, opacity: 0.55 })
        )
      );

      // Amber Fusion Core
      const coreGroup = new THREE.Group();
      coreGroup.add(new THREE.Mesh(new THREE.SphereGeometry(24, 32, 32), new THREE.MeshBasicMaterial({ color: 0xfff0bb })));
      const coronaSprite = new THREE.Sprite(
        new THREE.SpriteMaterial({
          map: createSunCoronaTexture(),
          color: 0xffaa00,
          transparent: true,
          blending: THREE.AdditiveBlending,
          depthWrite: false,
        })
      );
      coronaSprite.scale.set(130, 130, 1);
      coreGroup.add(coronaSprite);
      coreGroup.add(
        new THREE.Mesh(
          new THREE.SphereGeometry(32, 32, 32),
          new THREE.MeshStandardMaterial({
            color: 0xff8800,
            metalness: 0.1,
            roughness: 0.1,
            transparent: true,
            opacity: 0.35,
          })
        )
      );

      const innerRings: Array<{ mesh: THREE.Mesh; speed: number }> = [];
      [
        { radius: 46, color: 0xffaa00, speed: 0.012 },
        { radius: 62, color: 0xffd700, speed: -0.008 },
        { radius: 80, color: 0x00f2fe, speed: 0.005 },
      ].forEach((cfg) => {
        const ring = new THREE.Mesh(
          new THREE.TorusGeometry(cfg.radius, 1.2, 12, 64),
          new THREE.MeshStandardMaterial({
            color: cfg.color,
            metalness: 0.85,
            roughness: 0.2,
            emissive: cfg.color,
            emissiveIntensity: 0.35,
          })
        );
        ring.rotation.x = Math.PI / 2;
        coreGroup.add(ring);
        for (let i = 0; i < 12; i++) {
          const angle = (i * Math.PI * 2) / 12;
          const led = new THREE.Mesh(
            new THREE.SphereGeometry(1.6, 8, 8),
            new THREE.MeshBasicMaterial({ color: 0xffffff })
          );
          led.position.set(Math.cos(angle) * cfg.radius, 0, Math.sin(angle) * cfg.radius);
          ring.add(led);
        }
        innerRings.push({ mesh: ring, speed: cfg.speed });
      });
      scene.add(coreGroup);

      const orbitalGroup = new THREE.Group();
      const linkGroup = new THREE.Group();
      const particlesGroup = new THREE.Group();
      scene.add(orbitalGroup);
      scene.add(linkGroup);
      scene.add(particlesGroup);

      const nodeObjects: THREE.Group[] = [];
      const photonPackets: PhotonPacket[] = [];
      let selectedNode: THREE.Group | null = null;
      let cameraTargetPos: THREE.Vector3 | null = null;

      sceneCtrlRef.current = {
        camera,
        controls,
        nodeObjects,
        setCameraTarget: (target, node) => {
          cameraTargetPos = target;
          selectedNode = node;
        },
      };

      const renderTopology = (data: OrbitalTopologyResponse) => {
        (data.shells || []).forEach((shell) => {
          const track = new THREE.Mesh(
            new THREE.RingGeometry(shell.radius - 1, shell.radius + 1, 96),
            new THREE.MeshBasicMaterial({
              color: new THREE.Color(shell.color || '#00f2fe'),
              side: THREE.DoubleSide,
              transparent: true,
              opacity: 0.38,
            })
          );
          track.rotation.x = Math.PI / 2;
          orbitalGroup.add(track);
        });

        (data.nodes || []).forEach((node: OrbitalNode) => {
          if (node.id === 'faltu_core') return;
          const podGroup = createPodMesh(node.pod_type || 'server_cluster', node.color || '#00f2fe', node.name);
          podGroup.userData = {
            ...node,
            currentAngle: node.phase ?? Math.random() * Math.PI * 2,
            orbitRadius: node.orbit_radius || 200,
            orbitSpeed: node.speed || 0.004,
          };
          orbitalGroup.add(podGroup);
          nodeObjects.push(podGroup);

          const lineGeo = new THREE.BufferGeometry().setFromPoints([
            new THREE.Vector3(0, 0, 0),
            new THREE.Vector3(100, 0, 100),
          ]);
          const line = new THREE.Line(
            lineGeo,
            new THREE.LineBasicMaterial({
              color: 0x00f2fe,
              transparent: true,
              opacity: 0.32,
              blending: THREE.AdditiveBlending,
            })
          );
          linkGroup.add(line);

          const packet = new THREE.Mesh(
            new THREE.SphereGeometry(2.4, 8, 8),
            new THREE.MeshBasicMaterial({ color: 0xffffff, blending: THREE.AdditiveBlending })
          );
          particlesGroup.add(packet);

          photonPackets.push({
            line,
            packet,
            target: podGroup,
            progress: Math.random(),
            speed: 0.008 + Math.random() * 0.006,
          });
        });

        onLoadedRef.current(nodeObjects.length, Math.round(data.spatial_live?.altitude_km || 415));
      };

      const loadTopology = async () => {
        let topologyData: OrbitalTopologyResponse;
        try {
          const res = await fetch('/api/graph/3d-topology');
          if (!res.ok) throw new Error('API offline');
          topologyData = (await res.json()) as OrbitalTopologyResponse;
        } catch {
          topologyData = generateFallbackTopology();
        }
        if (!disposed) {
          renderTopology(topologyData);
        }
      };

      void loadTopology();

      const raycaster = new THREE.Raycaster();
      const mouse = new THREE.Vector2();
      const originVec = new THREE.Vector3(0, 0, 0);

      const onMouseMove = (e: MouseEvent) => {
        mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
        mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
      };

      const onCanvasClick = () => {
        raycaster.setFromCamera(mouse, camera);
        const intersects = raycaster.intersectObjects(nodeObjects, true);
        if (intersects.length > 0) {
          let root: THREE.Object3D = intersects[0].object;
          while (root.parent && root.parent !== orbitalGroup) {
            root = root.parent;
          }
          const podGroup = root as THREE.Group;
          selectedNode = podGroup;
          const d = podGroup.userData as OrbitalNode;
          const pPos = podGroup.position;
          cameraTargetPos = new THREE.Vector3(pPos.x * 1.35, pPos.y + 60, pPos.z * 1.35 + 80);

          onSelectRef.current({
            badge: (d.category || 'SPECIALIST POD').toUpperCase(),
            title: (d.name || 'AGENT').toUpperCase(),
            desc: d.role || 'Autonomous F.A.L.T.U specialist agent executing deterministic workflows.',
            model: `${(d.provider || 'Ollama').toUpperCase()} (RTX 3050)`,
            podType: (d.pod_type || 'Server Cluster').replace('_', ' ').toUpperCase(),
            cmd: d.slash_cmd || `/${(d.name || 'agent').toLowerCase()}`,
            latency: `${Math.floor(10 + Math.random() * 8)}ms`,
            rawName: d.name || 'Agent',
          });
        }
      };

      const onWindowResize = () => {
        const w = window.innerWidth;
        const h = window.innerHeight;
        camera.aspect = w / h;
        camera.updateProjectionMatrix();
        renderer.setSize(w, h);
        composer?.setSize(w, h);
      };

      window.addEventListener('mousemove', onMouseMove);
      canvas.addEventListener('click', onCanvasClick);
      window.addEventListener('resize', onWindowResize);

      const animate = () => {
        if (disposed) return;
        rafId = window.requestAnimationFrame(animate);
        const spd = speedRef.current;

        coreGroup.rotation.y += 0.003 * spd;
        innerRings.forEach((r) => {
          r.mesh.rotation.z += r.speed * spd;
        });

        nodeObjects.forEach((pod) => {
          if (rotatingRef.current) {
            pod.userData.currentAngle += (pod.userData.orbitSpeed as number) * spd;
          }
          const angle = pod.userData.currentAngle as number;
          const radius = pod.userData.orbitRadius as number;
          pod.position.x = Math.cos(angle) * radius;
          pod.position.z = Math.sin(angle) * radius;
          pod.position.y = 0;
          pod.lookAt(0, pod.position.y, 0);
        });

        photonPackets.forEach((p) => {
          const podPos = p.target.position;
          const posAttr = p.line.geometry.attributes.position as THREE.BufferAttribute;
          posAttr.setXYZ(0, 0, 0, 0);
          posAttr.setXYZ(1, podPos.x, podPos.y + 2, podPos.z);
          posAttr.needsUpdate = true;

          p.progress += p.speed * spd;
          if (p.progress > 1) p.progress = 0;
          p.packet.position.lerpVectors(originVec, podPos, p.progress);
          p.packet.position.y += 2;
        });

        if (cameraTargetPos) {
          camera.position.lerp(cameraTargetPos, 0.05);
          controls.target.lerp(selectedNode ? selectedNode.position : originVec, 0.05);
          if (camera.position.distanceTo(cameraTargetPos) < 1.5) {
            cameraTargetPos = null;
          }
        }

        controls.update();
        if (composer) {
          composer.render();
        } else {
          renderer.render(scene, camera);
        }
      };

      animate();

      return () => {
        disposed = true;
        window.cancelAnimationFrame(rafId);
        window.removeEventListener('mousemove', onMouseMove);
        canvas.removeEventListener('click', onCanvasClick);
        window.removeEventListener('resize', onWindowResize);
        controls.dispose();
        disposeObject3D(scene);
        composer?.dispose();
        renderer.dispose();
        sceneCtrlRef.current = null;
      };
    }, []);

    return <canvas ref={canvasRef} className="orb-canvas" />;
  }
);
