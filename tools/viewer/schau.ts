/** Werkschau: ein Modell mit drehbarer Kamera, umschaltbarem Licht und Tonansicht.
 *  /tools/viewer/schau.html?m=pickup   Ziehen dreht, Rad zoomt, Pfeile wechseln das Modell, T Ton, L Licht, G Gitter, F feine/grobe Fassung
 *  tools/pruefung/schau.mjs nutzt window.reihe() für die Vergleichsbilder. */
import * as THREE from 'three';
import { Beaver, type Emote } from '../../src/render/beaver';
import { Car } from '../../src/render/car';
import { MODELS, coarse, loadModels, make, parseModels, unpack } from '../../src/render/models';
import { Sky } from '../../src/render/sky';
import { installLook, paint, uber } from '../../src/render/uber';
installLook();
const q = new URLSearchParams(location.search), r = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true }); r.toneMapping = THREE.CustomToneMapping; r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFShadowMap; document.body.append(r.domElement);
const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(28, 1, 0.05, 900);
await loadModels('/'); for (const f of q.get('plus')?.split(',') ?? []) parseModels(await unpack(await (await fetch(f)).arrayBuffer())); const sky = new Sky(sc, r), DAY = sky.dir.clone();
const floor = (m: string) => { const g = new THREE.CircleGeometry(80, 64); g.rotateX(-Math.PI / 2); const f = new THREE.Mesh(paint(g, m), uber({ fine: true })); f.receiveShadow = true; sc.add(f); return f; }; const ground = floor(q.get('g') ?? 'pave');
const TON = new THREE.MeshStandardMaterial({ color: '#B9AFA6', roughness: 0.82, side: THREE.DoubleSide }), NETZ = new THREE.MeshBasicMaterial({ color: '#2b2024', wireframe: true });
/** Rückseiten grell: findet Flächen, die im Spiel fehlen, weil sie nur nach innen zeigen */
const RUECK = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: 'varying vec3 n; void main() { n = normalMatrix * normal; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }', fragmentShader: 'varying vec3 n; void main() { gl_FragColor = gl_FrontFacing ? vec4(vec3(0.35 + 0.4 * abs(normalize(n).z)), 1.0) : vec4(1.0, 0.0, 0.7, 1.0); }' });
/** Licht: Spiel, Streiflicht für Formen, Gegenlicht für die Silhouette */
const LIGHT: Record<string, [number, number, number]> = { spiel: [DAY.x, DAY.y, DAY.z], streif: [-0.9, 0.28, -0.2], gegen: [0.2, 0.35, 0.95], vorn: [-0.45, 0.6, -0.75], fassade: [-0.95, 0.5, 0.42] };
interface Shot { m: string; v?: string; ton?: boolean; netz?: boolean; rueck?: boolean; licht?: string; em?: string; t?: number; mode?: string; x?: string; f?: number; fern?: boolean }
let cur: { key: string; o: THREE.Object3D; c: THREE.Vector3; R: number } | null = null;
/** Modell oder Biber (biber0 bis biber3, mit Handlung und Zeitpunkt) aufstellen */
function put(s: Shot) {
  const key = [s.m, s.em, s.t, s.mode, s.x, s.fern].join('|'); if (cur?.key === key) return cur; if (cur) sc.remove(cur.o); let o: THREE.Object3D;
  if (/^biber\d$/.test(s.m)) { const b = new Beaver(+s.m[5]), n = Math.round((s.t ?? 1) * 60), ex = JSON.parse(s.x ?? '{}'); if (s.em) b.play(s.em as Emote, true); const sp = ex.sp ?? 0; for (let k = 0; k < n; k++) { b.idle = 0; b.blink = 2; b.update({ p: new THREE.Vector3(), yaw: 0, v: new THREE.Vector3(0, 0, -sp), mode: 'foot', ground: true, dt: 1 / 60, stow: true, ...ex, ...(s.mode ? { mode: s.mode as 'foot' } : {}) }); } if (s.mode === 'drive' || s.mode === 'ride') b.root.position.y = 0.45; o = b.root; }
  else if (/^(pickup|van|streife|car\d|taxi|tractor|bus)$/.test(s.m)) { const c = new Car(s.m, s.x ? JSON.parse(s.x) : ['sideboards']); for (const n of ['gurt1', 'gurt2']) if (s.em && c.m.parts[n]) c.m.parts[n].visible = true; o = c.root; }
  else { o = make(s.m, { fine: true, wall: true, double: DOUBLE.test(s.m) }); if (s.fern) o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh) m.geometry = coarse(m.geometry).geo; }); }
  sc.add(o); o.updateMatrixWorld(true); const bb = new THREE.Box3(); o.traverse((c) => { const m = c as THREE.Mesh; if (m.isMesh && m.visible) { m.geometry.computeBoundingBox(); bb.union(m.geometry.boundingBox!.clone().applyMatrix4(m.matrixWorld)); } });
  if (/^biber\d$/.test(s.m)) bb.set(new THREE.Vector3(-0.62, 0, -0.55), new THREE.Vector3(0.62, 1.32, 0.95)); else if (bb.min.y < -0.02) { o.position.y -= bb.min.y; bb.translate(new THREE.Vector3(0, -bb.min.y, 0)); }
  const z = bb.getSize(new THREE.Vector3()); return (cur = { key, o, c: bb.getCenter(new THREE.Vector3()), R: Math.max(z.y, Math.hypot(z.x, z.z) * 0.82, 0.05) });
}
const DOUBLE = /^(pine|puff|corn|bush|birke|eiche|busch|mais)/;
/** Ansichten: Winkel um die Hochachse (0 = von hinten), Höhe über dem Horizont, Abstand, Blickpunkt */
const VIEW: Record<string, [number, number, number, number]> = { vorn: [Math.PI, 0.1, 1, 0], hinten: [0, 0.12, 1, 0], seite: [-Math.PI / 2, 0.08, 1, 0], rechts: [Math.PI / 2, 0.08, 1, 0], drei: [Math.PI - 0.72, 0.2, 1, 0], heck: [0.62, 0.28, 0.95, 0], spiel: [0.12, 0.42, 1.15, 0], oben: [0.4, 1.1, 1.05, 0], nah: [Math.PI - 0.5, 0.12, 0.42, 0.22], hecknah: [0.5, 0.2, 0.45, 0], fern: [0.5, 0.2, 4, 0] };
function render(s: Shot, a: number, h: number, d: number, up: number, W: number, H: number, asp = W / H) {
  const p = put(s), dir = LIGHT[s.licht ?? 'spiel']; sky.dir.set(...dir).normalize(); sky.sun.color.set(s.ton ? '#FFF4E4' : '#FFD9A8');
  const D = p.R * 2.25 * d * (s.f ?? 1) * Math.max(1, 1.15 / asp); cam.aspect = asp; cam.position.set(p.c.x + Math.sin(a) * Math.cos(h) * D, p.c.y + p.R * up + Math.sin(h) * D, p.c.z + Math.cos(a) * Math.cos(h) * D); cam.position.y = Math.max(cam.position.y, 0.04); cam.lookAt(p.c.x, p.c.y + p.R * up, p.c.z); cam.updateProjectionMatrix();
  sky.extent(Math.max(1.2, p.R * 1.1)); sky.follow(p.c, cam.position, 0); sky.sun.shadow.normalBias = Math.min(0.045, p.R * 0.012); sky.dome.visible = sky.clouds.visible = !s.ton && !s.netz; sc.background = s.ton || s.netz ? new THREE.Color('#D9CFC4') : null; ground.visible = !s.netz;
  // Ton und Netz tauschen die Materialien einzeln: ein Einheitsmaterial würde auch die groben Schattenmodelle sichtbar machen
  const alt: [THREE.Mesh, THREE.Material | THREE.Material[]][] = []; if (s.netz || s.ton || s.rueck) sc.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh && (m.material as THREE.Material).colorWrite && m !== sky.dome) { alt.push([m, m.material]); m.material = s.rueck ? RUECK : s.netz ? NETZ : TON; } });
  r.render(sc, cam); for (const [m, x] of alt) m.material = x;
}
declare global { interface Window { reihe: (l: Shot[], cols: number, W: number, H: number, dpr?: number) => string; dreiecke: (m: string) => number } }
window.reihe = (l, cols, W, H, dpr = 1) => {
  const out = document.createElement('canvas'), x = out.getContext('2d')!; out.width = cols * W * dpr; out.height = Math.ceil(l.length / cols) * H * dpr; r.setPixelRatio(dpr); r.setSize(W, H);
  l.forEach((s, i) => { const [v, k] = (s.v ?? 'drei').split('@'), V = VIEW[v] ?? v.split(',').map(Number); render({ ...s, f: (s.f ?? 1) * (k ? +k : 1) }, V[0], V[1], V[2], V[3], W, H); x.drawImage(r.domElement, (i % cols) * W * dpr, Math.floor(i / cols) * H * dpr); }); return out.toDataURL('image/jpeg', 0.92);
};
window.dreiecke = (m) => MODELS[m].reduce((n, p) => n + p.geo.index!.count / 3, 0);
// Handbetrieb
const names = ['biber0', 'biber1', 'biber2', 'biber3', ...Object.keys(MODELS).filter((n) => n !== 'biber')], st: Shot = { m: q.get('m') ?? 'biber0' }; let a = Math.PI - 0.6, h = 0.2, d = 1, up = 0, drag = false;
const go = () => { r.setPixelRatio(Math.min(2, devicePixelRatio)); r.setSize(innerWidth, innerHeight); render(st, a, h, d, up, innerWidth, innerHeight); document.getElementById('h')!.textContent = `${st.m}  ${/^biber/.test(st.m) ? '' : `${window.dreiecke(st.m)} Dreiecke`}\nZiehen dreht, Rad zoomt, ← → Modell, T Ton, G Gitter, L Licht (${st.licht ?? 'spiel'}), F grob`; };
if (!q.has('still')) {
  addEventListener('pointerdown', () => (drag = true)); addEventListener('pointerup', () => (drag = false)); addEventListener('pointermove', (e) => { if (!drag) return; if (e.shiftKey) up += e.movementY * 0.002; else { a -= e.movementX * 0.008; h = Math.max(-0.1, Math.min(1.5, h + e.movementY * 0.006)); } go(); });
  addEventListener('wheel', (e) => { d *= Math.exp(e.deltaY * 0.001); go(); }); addEventListener('resize', go);
  addEventListener('keydown', (e) => { const i = names.indexOf(st.m), k = Object.keys(LIGHT); if (e.key === 'ArrowRight') st.m = names[(i + 1) % names.length]; if (e.key === 'ArrowLeft') st.m = names[(i + names.length - 1) % names.length]; if (e.key === 't') st.ton = !st.ton; if (e.key === 'g') st.netz = !st.netz; if (e.key === 'f') st.fern = !st.fern; if (e.key === 'l') st.licht = k[(k.indexOf(st.licht ?? 'spiel') + 1) % k.length]; go(); }); go();
}
document.documentElement.dataset.bereit = '1';
