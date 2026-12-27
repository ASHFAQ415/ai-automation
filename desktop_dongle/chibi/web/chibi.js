/* 3D chibi companion. Model: static mesh, so all motion is whole-body
   (hop, squash, sway, tilt). Tune colours / face positions in CONFIG. */
(function () {
  "use strict";

  const CONFIG = {
    height: 3.6,                       // character height in scene units
    // Colours (the model has no texture, so we paint it by region)
    skin: 0xffdcca, boots: 0x6a4bc4, dress: 0xffb3e1,
    hairTop: 0x3a2270, hairMid: 0x7a52d6, hairLow: 0xd08bff,
    iris: 0x8a4bff, blush: 0xff9ab8,
    // Face landmarks in the model's own coordinates (model spans y -0.89..0.89)
    faceX: 0.2, faceY0: 0.02, faceY1: 0.42,
    eyeX: 0.115, eyeY: 0.27, eyeR: 0.07,
  };

  const canvas = document.getElementById("gl");
  const W = 260, H = 340;
  const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.setSize(W, H, false);
  renderer.setClearColor(0x000000, 0);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, W / H, 0.1, 50);
  camera.position.set(0, 2.2, 11);
  camera.lookAt(0, 2.2, 0);

  scene.add(new THREE.AmbientLight(0xffffff, 0.75));
  const key = new THREE.DirectionalLight(0xffffff, 0.9); key.position.set(2, 4, 6); scene.add(key);
  const rim = new THREE.PointLight(0xb070ff, 1.2, 14); rim.position.set(-3, 3, -3); scene.add(rim);

  // ---- background contact shadow (no purple glow) ------------------------
  function radialTex(inner, outer) {
    const c = document.createElement("canvas"); c.width = c.height = 128;
    const g = c.getContext("2d"), gr = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    gr.addColorStop(0, inner); gr.addColorStop(1, outer);
    g.fillStyle = gr; g.fillRect(0, 0, 128, 128);
    return new THREE.CanvasTexture(c);
  }
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(1, 32),
    new THREE.MeshBasicMaterial({ map: radialTex("rgba(10,0,30,.40)", "rgba(10,0,30,0)"), transparent: true, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.scale.set(1.5, 1.5, 1.5); shadow.position.y = 0.01; scene.add(shadow);

  // ---- character -----------------------------------------------------------
  const root = new THREE.Group();   // hop position
  const body = new THREE.Group();   // squash / sway, pivot at feet
  root.add(body); scene.add(root);
  root.position.y = -8;             // hidden below screen until hopIn()
  root.visible = false;

  function paint(geo) {
    const p = geo.attributes.position, n = geo.attributes.normal, col = new Float32Array(p.count * 3);
    const c = new THREE.Color(), C = CONFIG;
    const hTop = new THREE.Color(C.hairTop), hMid = new THREE.Color(C.hairMid), hLow = new THREE.Color(C.hairLow);
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), nz = n ? n.getZ(i) : 0;
      if (y < -0.72) c.setHex(C.boots);
      else if (y < -0.45 && Math.abs(x) < 0.45) c.setHex(C.skin);
      else if (nz > 0.25 && Math.abs(x) < C.faceX && y > C.faceY0 && y < C.faceY1) {
        const dx = Math.abs(Math.abs(x) - C.eyeX), dy = y - C.eyeY;
        if (Math.hypot(dx, dy) < C.eyeR) c.setHex(C.iris);
        else if (Math.hypot(dx, y - (C.eyeY - 0.08)) < C.eyeR * 1.5 && Math.abs(x) > C.eyeX * 1.4) c.setHex(C.blush);
        else c.setHex(C.skin);
      } else if (nz > 0.2 && Math.abs(x) < 0.3 && y > -0.45 && y < 0.0) c.setHex(C.dress);
      else {
        const t = THREE.MathUtils.clamp((0.5 - y) / 0.9, 0, 1);
        if (t < 0.5) c.copy(hTop).lerp(hMid, t * 2); else c.copy(hMid).lerp(hLow, (t - 0.5) * 2);
      }
      col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    }
    geo.setAttribute("color", new THREE.BufferAttribute(col, 3));
  }

  let loaded = false;
  function b64ToBuf(b64) {
    const bin = atob(b64), u = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i);
    return u.buffer;
  }

  // Define window.chibi API early so callbacks and timers can reach it anytime
  window.chibi = {
    hopIn() {
      root.visible = true; mode = "hopin"; t0 = performance.now(); landed = [false, false, false];
      body.rotation.set(0, 0, 0);
    },
    hopOut() { if (mode === "hidden") return; mode = "hopout"; t0 = performance.now(); burst(20, 1.5, 2.4); },
    hop() { jump = 0.45; burst(14, 1.0, 2.0); },
    wave(ms) { waveUntil = performance.now() + (ms || 1600); },
    talk(ms) { talkUntil = performance.now() + ms; },
    think(on) { thinking = !!on; },
    isVisible() { return mode !== "hidden"; },
    isLoaded() { return loaded; },
    _onLoaded: null, onLanded: null, onGone: null,
  };

  function setupCharacterModel(gltf) {
    const model = gltf.scene;
    let box = new THREE.Box3().setFromObject(model);
    let size = box.getSize(new THREE.Vector3());
    
    // If model was exported Z-up (e.g. from Blender), rotate it upright
    if (size.z > size.y * 1.4) {
      model.rotation.x = -Math.PI / 2;
      model.updateMatrixWorld(true);
      box = new THREE.Box3().setFromObject(model);
      size = box.getSize(new THREE.Vector3());
    }

    const s = CONFIG.height / (size.y || 1), ctr = box.getCenter(new THREE.Vector3());
    
    model.traverse((o) => {
      if (o.isMesh && o.geometry) {
        if (!o.geometry.attributes.color) {
          try { paint(o.geometry); } catch (e) { /* ignore */ }
        }
        o.material = new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.DoubleSide });
      }
    });

    const holder = new THREE.Group();
    model.position.set(-ctr.x, -box.min.y, -ctr.z);
    holder.add(model);
    holder.scale.setScalar(s);
    body.add(holder);

    loaded = true;
    console.log("3D Anime Girl model ready!");
    
    // Immediately hop in onto screen edge
    window.chibi.hopIn();
    window.chibi._onLoaded && window.chibi._onLoaded();
  }

  const gltfLoader = new THREE.GLTFLoader();

  function tryEmbeddedB64() {
    if (window.CHIBI_GLB_B64) {
      try {
        gltfLoader.parse(
          b64ToBuf(window.CHIBI_GLB_B64),
          "",
          setupCharacterModel,
          (e) => console.error("GLB parse error:", e)
        );
      } catch (err) {
        console.error("GLB parse exception:", err);
      }
    }
  }

  // Load the optimized embedded 3D anime chibi model first
  if (window.CHIBI_GLB_B64) {
    tryEmbeddedB64();
  } else {
    try {
      gltfLoader.load(
        "chibi_style_anime_girl.glb",
        (gltf) => {
          console.log("Loaded chibi_style_anime_girl.glb from disk!");
          setupCharacterModel(gltf);
        },
        undefined,
        (err) => {
          console.warn("Direct file load failed:", err);
        }
      );
    } catch (e) {
      console.warn("Loader exception:", e);
    }
  }

  // Safety fallback: if not triggered within 1.5s, auto-hop in
  setTimeout(() => {
    if (window.chibi && window.chibi.isLoaded() && !window.chibi.isVisible()) {
      window.chibi.hopIn();
    }
  }, 1500);

// ---- sparkles --------------------------------------------------------------
const SN = 90, sp = new Float32Array(SN * 3), sv = new Float32Array(SN * 3), sl = new Float32Array(SN), sc = new Float32Array(SN * 3);
const starC = document.createElement("canvas"); starC.width = starC.height = 64;
(function () {
  const g = starC.getContext("2d"); g.translate(32, 32); g.fillStyle = "#fff"; g.beginPath();
  for (let i = 0; i < 8; i++) { const r = i % 2 ? 5 : 30, a = i * Math.PI / 4; g.lineTo(Math.cos(a) * r, Math.sin(a) * r); }
  g.closePath(); g.fill();
})();
const sgeo = new THREE.BufferGeometry();
sgeo.setAttribute("position", new THREE.BufferAttribute(sp, 3));
sgeo.setAttribute("color", new THREE.BufferAttribute(sc, 3));
const sparks = new THREE.Points(sgeo, new THREE.PointsMaterial({
  size: 0.32, map: new THREE.CanvasTexture(starC), vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
}));
sparks.frustumCulled = false; scene.add(sparks);
const palette = [new THREE.Color(0xff9ad6), new THREE.Color(0xb996ff), new THREE.Color(0xffffff)];
function burst(n, y, spread) {
  for (let k = 0, made = 0; k < SN && made < n; k++) {
    if (sl[k] > 0) continue;
    sl[k] = 0.7 + Math.random() * 0.8; made++;
    sp[k * 3] = (Math.random() - 0.5) * spread; sp[k * 3 + 1] = y + Math.random() * 1.2; sp[k * 3 + 2] = (Math.random() - 0.5) * 1.2;
    sv[k * 3] = (Math.random() - 0.5) * 2.2; sv[k * 3 + 1] = 0.6 + Math.random() * 1.8; sv[k * 3 + 2] = (Math.random() - 0.5);
    const c = palette[(Math.random() * 3) | 0]; sc[k * 3] = c.r; sc[k * 3 + 1] = c.g; sc[k * 3 + 2] = c.b;
  }
}
function updateSparks(dt) {
  for (let k = 0; k < SN; k++) {
    if (sl[k] <= 0) { sp[k * 3 + 1] = -99; continue; }
    sl[k] -= dt;
    sp[k * 3] += sv[k * 3] * dt; sp[k * 3 + 1] += sv[k * 3 + 1] * dt; sp[k * 3 + 2] += sv[k * 3 + 2] * dt;
    sv[k * 3 + 1] -= 1.2 * dt;
  }
  sgeo.attributes.position.needsUpdate = true;
}

// ---- state machine ---------------------------------------------------------
let mode = "hidden", t0 = 0, clock = 0;
let jump = 0, talkUntil = 0, thinking = false, waveUntil = 0;
const look = { x: 0, y: 0 };
document.addEventListener("mousemove", (e) => {
  look.x = (e.clientX / innerWidth - 0.5) * 2; look.y = (e.clientY / innerHeight - 0.5) * 2;
});

const ease = (u) => (u < 0.5 ? 2 * u * u : 1 - Math.pow(-2 * u + 2, 2) / 2);
let landed = [false, false, false];

function hopY(t) {                    // returns [y, squash, spin]
  if (t < 0.85) { const u = t / 0.85; return [-6.5 * (1 - u) * (1 - u) + 2.0 * Math.sin(Math.PI * u), 0, 0]; }
  if (t < 1.4) { const u = (t - 0.85) / 0.55; return [1.0 * Math.sin(Math.PI * u), t < 0.98 ? 0.28 : 0, ease(u) * Math.PI * 2]; }
  if (t < 1.85) { const u = (t - 1.4) / 0.45; return [0.45 * Math.sin(Math.PI * u), t < 1.5 ? 0.22 : 0, 0]; }
  return [0, Math.max(0, 0.18 - (t - 1.85) * 0.6), 0];
}

function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(0.05, (now - clock) / 1000 || 0.016); clock = now;
  const t = now / 1000;
  updateSparks(dt);
  if (!loaded || mode === "hidden") { renderer.render(scene, camera); return; }

  let y = 0, squash = 0, spin = 0;
  if (mode === "hopin") {
    const lt = (now - t0) / 1000, r = hopY(lt); y = r[0]; squash = r[1]; spin = r[2];
    if (lt > 0.8 && !landed[0]) { landed[0] = true; burst(36, 0.4, 2.2); }
    if (lt > 1.38 && !landed[1]) { landed[1] = true; burst(20, 0.3, 2.0); }
    if (lt > 1.85 && !landed[2]) { landed[2] = true; burst(24, 0.3, 2.4); mode = "idle"; waveUntil = now + 1800; window.chibi.onLanded && window.chibi.onLanded(); }
  } else if (mode === "hopout") {
    const u = Math.min(1, (now - t0) / 1000);
    y = 1.0 * Math.sin(Math.PI * Math.min(u / 0.3, 1)) - 9 * Math.pow(Math.max(0, (u - 0.3) / 0.7), 2);
    if (u >= 1) { mode = "hidden"; root.visible = false; window.chibi.onGone && window.chibi.onGone(); }
  }

  if (mode === "idle") {
    if (jump > 0) { jump -= dt; y += 0.55 * Math.sin(Math.PI * Math.max(0, jump) / 0.45); }
    const talking = now < talkUntil, waving = now < waveUntil;
    const bob = Math.sin(t * 2.2) * 0.04;
    y += bob + (talking ? Math.abs(Math.sin(t * 13)) * 0.06 : 0) + (waving ? Math.abs(Math.sin(t * 9)) * 0.1 : 0);
    body.rotation.z = Math.sin(t * 1.3) * 0.035 + (thinking ? 0.14 : 0) + (waving ? Math.sin(t * 9) * 0.07 : 0);
    body.rotation.y += ((look.x * 0.45) - body.rotation.y) * 0.08;
    body.rotation.x += ((look.y * 0.08) - body.rotation.x) * 0.08;
    squash += Math.sin(t * 2.2) * 0.012;
  } else {
    body.rotation.y = spin;
  }
  root.position.y = y;
  body.scale.set(1 + squash * 0.5, 1 - squash, 1 + squash * 0.5);
  const hgt = Math.max(0, y);
  shadow.scale.setScalar(1.5 * (1 - Math.min(0.5, hgt * 0.12)));
  if (mode === "idle" && Math.random() < 0.012) burst(2, 2.2 + Math.random() * 1.4, 2.4);
  renderer.render(scene, camera);
}
requestAnimationFrame(frame);
}) ();
