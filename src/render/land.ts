import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/examples/jsm/geometries/RoundedBoxGeometry.js';
import type { UpgradeId } from '../config';
import { clamp, lerp, smooth, type V3 } from '../core/math';
import { Rng, noise2 } from '../core/rng';
import { pieceBoxes } from '../sim/chute';
import { nearest, onRoad } from '../sim/maps/roads';
import type { MapDef, ObstacleDef, PieceDef, PropDef, Road } from '../sim/maps/types';
import { KERB, SHOULDER, knotSheets, knots, rag, span, stations, type Profile, type Sheet } from '../sim/roadmesh';
import { terrainMesh, type TerrainMesh } from '../sim/terrain';
import type { View } from '../sim/types';
import { aufwurf, brett, bund, mauer, stamm, stein, type Teil } from './holz';
import { MODELS, coarse, make, merge, solid, type Inst } from './models';
import { MAT, U, paint, uber } from './uber';

const M4 = THREE.Matrix4, V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), Q = (x = 0, y = 0, z = 0) => new THREE.Quaternion().setFromEuler(new THREE.Euler(x, y, z, 'YXZ'));
export const mat4 = (p: THREE.Vector3 | V3, q = Q(), s: number | THREE.Vector3 = 1) => new M4().compose(Array.isArray(p) ? V(...p) : p, q, typeof s === 'number' ? V(s, s, s) : s);
const boxes = new Map<string, THREE.BufferGeometry>();
/** Brett mit weichen Kanten */
export function plank(w: number, h: number, l: number, mat: string, ao = 1, r = 0.35, seg = 2) {
  const k = `${w.toFixed(2)}|${h.toFixed(2)}|${l.toFixed(2)}|${mat}|${ao}|${r}|${seg}`; let g = boxes.get(k);
  if (!g) { g = paint(new RoundedBoxGeometry(w, h, l, seg, Math.min(w, h, l) * r) as unknown as THREE.BufferGeometry, mat, (_x, y) => ao * (0.8 + 0.2 * clamp(y / h + 0.5, 0, 1))); boxes.set(k, g); }
  return g;
}
export function rod(a: THREE.Vector3, b: THREE.Vector3, r: number, mat: string, seg = 9, ao = 0.9) {
  const d = b.clone().sub(a), L = d.length(), g = paint(new THREE.CapsuleGeometry(r, Math.max(0.01, L - r), 3, seg), mat, ao);
  return { g, m: new M4().compose(a.clone().add(b).multiplyScalar(0.5), new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize()), V(1, 1, 1)) };
}
/** Drehung eines Bretts: `up` ist seine Oberseite, `lang` seine Länge */
const legt = (up: THREE.Vector3, lang: THREE.Vector3) => { const z = lang.clone().normalize(), x = up.clone().cross(z).normalize(); return new THREE.Quaternion().setFromRotationMatrix(new M4().makeBasis(x, z.clone().cross(x), z)); };
/** Brett von a nach b, w breit, h dick */
const von = (a: THREE.Vector3, b: THREE.Vector3, up: THREE.Vector3, w: number, h: number, mat: string, rnd: Rng, o = {}): Teil => { const d = b.clone().sub(a); return { g: brett(w, h, d.length(), mat, rnd, o), m: mat4(a.clone().add(b).multiplyScalar(0.5), legt(up, d)) }; };
/** Band entlang einer Strasse aus beliebig vielen Spalten: Querversatz, Höhe, Verdeckung. Enden liegen genau auf from und to. */
type Col = { o: number | ((s: number, x: number, z: number) => number); y: number | ((s: number) => number); ao?: number | ((s: number) => number) };
function band(r: Road, cols: Col[], mat: string, from = 0, to = r.length) {
  const S = stations(r, from, to), n = S.length, w = cols.length, P = new Float32Array(n * w * 3), A = new Float32Array(n * w), T = new Float32Array(n * w * 4), I: number[] = [], val = (v: number | ((s: number) => number) | undefined, s: number, d: number) => (v === undefined ? d : typeof v === 'number' ? v : v(s));
  S.forEach((s, i) => { const q = onRoad(r, s), nx = -q.t[2], nz = q.t[0], l = Math.hypot(nx, nz); cols.forEach((c, k) => { const o0 = typeof c.o === 'number' ? c.o : c.o(s, q.p[0], q.p[2]), a = (i * w + k) * 3; P[a] = q.p[0] + (nx / l) * o0; P[a + 1] = q.p[1] + val(c.y, s, 0); P[a + 2] = q.p[2] + (nz / l) * o0; A[i * w + k] = val(c.ao, s, 1); T[(i * w + k) * 4] = o0 * 1024; T[(i * w + k) * 4 + 1] = s * 1024; }); if (i < n - 1) for (let k = 0; k < w - 1; k++) { const a = i * w + k; I.push(a, a + 1, a + w, a + w, a + 1, a + w + 1); } });
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); paint(g, mat); g.setAttribute('tq', new THREE.BufferAttribute(T, 4)); const am = g.getAttribute('am') as THREE.BufferAttribute; for (let i = 0; i < A.length; i++) am.setX(i, Math.round(A[i] * 255)); return g; // tq: quer und längs zur Strasse, danach richten sich Flicken und Fahrrinnen
}
const strip = (r: Road, a: number, la: number, b: number, lb: number, mat: string, from = 0, to = r.length, ao = 1) => band(r, [{ o: a, y: la, ao }, { o: b, y: lb, ao }], mat, from, to);
/** Dreiecksliste eines Knotens als Netz mit weichen Normalen */
function sheetGeo(s: Sheet, mat: string) {
  const id = new Map<string, number>(), P: number[] = [], A: number[] = [], I: number[] = [];
  for (let i = 0; i < s.ao.length; i++) { const x = s.pos[i * 3], y = s.pos[i * 3 + 1], z = s.pos[i * 3 + 2], k = `${Math.round(x * 500)}|${Math.round(y * 500)}|${Math.round(z * 500)}`; let q = id.get(k); if (q === undefined) { q = A.length; id.set(k, q); P.push(x, y, z); A.push(s.ao[i]); } I.push(q); }
  const F: number[] = []; for (let i = 0; i < I.length; i += 3) if (I[i] !== I[i + 1] && I[i + 1] !== I[i + 2] && I[i] !== I[i + 2]) F.push(I[i], I[i + 1], I[i + 2]);
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(F); g.computeVertexNormals(); paint(g, mat); g.setAttribute('tq', new THREE.BufferAttribute(new Float32Array(A.flatMap((_, i) => [P[i * 3] * 1024, P[i * 3 + 2] * 1024, 1024, 0])), 4)); const am = g.getAttribute('am') as THREE.BufferAttribute; for (let i = 0; i < A.length; i++) am.setX(i, Math.round(A[i] * 255)); return g;
}
export const mesh = (g: THREE.BufferGeometry, cast = true, o = {}) => { const m = new THREE.Mesh(g, uber(o)); m.castShadow = cast; m.receiveShadow = true; return m; };

/** Höhe und Bewuchs aus dem Geländegitter, schnell genug für Partikel und Gras */
export class Ground {
  t: TerrainMesh; green: Float32Array;
  constructor(readonly m: MapDef) { this.t = terrainMesh(m); this.green = new Float32Array(this.t.xs.length * this.t.zs.length); }
  private cell(a: number[], v: number) { let lo = 0, hi = a.length - 2; while (lo < hi) { const k = (lo + hi + 1) >> 1; if (a[k] <= v) lo = k; else hi = k - 1; } return lo; }
  at(x: number, z: number): { y: number; g: number } {
    const { xs, zs, pos } = this.t, i = this.cell(xs, x), j = this.cell(zs, z), n = xs.length, u = clamp((x - xs[i]) / (xs[i + 1] - xs[i]), 0, 1), v = clamp((z - zs[j]) / (zs[j + 1] - zs[j]), 0, 1), k = j * n + i;
    const f = (g: (q: number) => number) => g(k) * (1 - u) * (1 - v) + g(k + 1) * u * (1 - v) + g(k + n) * (1 - u) * v + g(k + n + 1) * u * v;
    return { y: f((q) => pos[q * 3 + 1]), g: f((q) => this.green[q]) };
  }
  /** Boden inklusive Fahrbahn */
  floor(x: number, z: number, y = 99) { let h = this.at(x, z).y; for (const r of this.m.roads) { const n = nearest(r, x, z); if (n.d < r.w + 0.6 && n.y > h && n.y < y + 1.2) h = n.y; } for (const b of this.m.boxes ?? []) { const c = Math.cos(b.yaw ?? 0), s = Math.sin(b.yaw ?? 0), dx = x - b.p[0], dz = z - b.p[2]; if (Math.abs(dx * c - dz * s) < b.s[0] && Math.abs(dx * s + dz * c) < b.s[2]) { const t = b.p[1] + b.s[1]; if (t > h && t < y + 1.2) h = t; } } return h; }
}

interface PieceVis { def: PieceDef; root: THREE.Group; halves: THREE.Object3D[]; ghost: THREE.Object3D | null; legs: THREE.Object3D | null; stub: THREE.Object3D | null; state: number; pop: number }
const ASSET: Record<string, string> = { bank: 'bank', mill: 'mill', barrel: 'barrel', silo: 'silo', bale: 'bale', cart: 'cart', logs: 'logs', milk: 'milk', hazard: 'hazard', fence: 'fence', crate: 'crate', cone: 'kegel', barrier: 'schranke' };

const SW = { m: new THREE.Matrix4(), back: new THREE.Matrix4(), turn: new THREE.Quaternion(), axis: new THREE.Vector3(), foot: new THREE.Vector3(), size: new THREE.Vector3() };
export class Land {
  root = new THREE.Group(); ground: Ground; pieces = new Map<string, PieceVis>(); free = new Map<string, THREE.Object3D>(); obs = new Map<string, THREE.Object3D[]>(); stubs = new Map<string, THREE.Object3D[]>(); gone = new Set<string>();
  vault: Inst | null = null; vault2: Inst | null = null; lever: Inst | null = null; divert: Inst | null = null; mascot: Inst | null = null; crow: Inst | null = null; wheel: THREE.Object3D | null = null; flags: THREE.Object3D[] = []; water: THREE.Mesh | null = null; bridge: { a: THREE.Object3D; b: THREE.Object3D; yaw: number } | null = null; bridgeK = 0; crowHat = { t: -1, done: false }; blocks = new THREE.Group(); cones: THREE.Object3D[] = []; air: { o: THREE.Object3D; v: THREE.Vector3; w: THREE.Vector3; y: number; t: number }[] = [];
  grass: Grass | null = null; sign: THREE.Object3D | null = null; seed = 0;
  constructor(readonly m: MapDef, readonly up: UpgradeId[], quality: number) {
    this.lodD = quality > 1 ? 170 : quality > 0 ? 90 : 60; this.smallD = quality > 1 ? 999 : quality > 0 ? 130 : 75; this.ground = new Ground(m); this.terrain(); this.roads(); this.obstacles(); this.props(); for (const p of m.pieces) this.pieces.set(p.id, this.piece(p));
    if (m.id !== 'home') this.stationsHeist(); if (quality > 0) { this.grass = new Grass(this.ground, quality); this.root.add(this.grass.root); } this.root.add(this.blocks);
  }
  private terrain() {
    const { pos, idx, xs, zs } = this.ground.t, m = this.m, n = xs.length * zs.length, g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(pos, 3)); g.setIndex(new THREE.BufferAttribute(idx, 1)); g.computeVertexNormals();
    const am = new Uint8Array(n * 2), tw = new Float32Array(n * 4), nor = g.getAttribute('normal'), near = m.roads.filter((r) => !r.deck);
    for (let i = 0; i < n; i++) {
      const x = pos[i * 3], z = pos[i * 3 + 2], s = m.ground(x, z), ny = nor.getY(i); let rd = 99; for (const r of near) { const b = r.samples; if (Math.abs(b[0].p[0] - x) > 260) continue; rd = Math.min(rd, nearest(r, x, z).d - r.w); }
      const pave = m.pave?.(x, z) ?? 0, soil = Math.max(m.soil?.(x, z) ?? 0, pave > 0.4 ? 0 : 1 - smooth(0.4, 1.9, rd)), bed = s === 'riverbed' ? 1 : 0; am[i * 2] = 255; am[i * 2 + 1] = MAT.ground; tw.set([0, soil, bed, pave], i * 4);
      this.ground.green[i] = bed || pave > 0.35 || rd < 0.9 || ny < 0.8 ? 0 : clamp(1 - soil * 1.3, 0, 1) * smooth(0.9, 2.2, rd);
    }
    // weiche Verdeckung in Mulden
    const nx = xs.length; for (let j = 1; j < zs.length - 1; j++) for (let i = 1; i < nx - 1; i++) { const k = j * nx + i, y = pos[k * 3 + 1]; let up = 0; for (const [a, b] of [[2, 0], [-2, 0], [0, 2], [0, -2], [1, 1], [-1, 1], [1, -1], [-1, -1]]) { const q = clamp(j + b, 0, zs.length - 1) * nx + clamp(i + a, 0, nx - 1), d = Math.hypot(pos[q * 3] - pos[k * 3], pos[q * 3 + 2] - pos[k * 3 + 2]); up += clamp((pos[q * 3 + 1] - y) / d, 0, 1); } am[k * 2] = Math.round(255 * clamp(1 - up * 0.13, 0.35, 1)); }
    g.setAttribute('am', new THREE.BufferAttribute(am, 2)); g.setAttribute('tw', new THREE.BufferAttribute(tw, 4)); const t = mesh(g, true, { terrain: true, fine: true }); t.renderOrder = 5; /* nach allem, was darauf steht: verdeckter Boden kostet dann nichts */ t.customDepthMaterial = new THREE.MeshDepthMaterial({ polygonOffset: true, polygonOffsetFactor: 5, polygonOffsetUnits: 4 }); this.root.add(t); // Hänge im Streiflicht würfen sonst Körnung auf sich selbst
  }
  private roads() {
    const flat: { g: THREE.BufferGeometry; m?: THREE.Matrix4 }[] = [], rnd = new Rng(3);
    for (const r of this.m.roads) {
      const open = !r.needs || this.up.includes(r.needs);
      if (r.deck) { this.deck(r, open, rnd); continue; }
      if (!open) continue;
      const dirt = r.surface !== 'road' && r.surface !== 'concrete', mt = dirt ? 'track' : r.surface, [a, b] = span(this.m, this.up, r); if (b - a < 0.3) continue;
      const city = (s: number, off: number) => { if (!this.m.city) return false; const p = onRoad(r, s, off).p; return (this.m.pave?.(p[0], p[2]) ?? 0) > 0.5; };
      // Fahrspuren: wo Reifen rollen, ist der Belag dunkler. Die Spuren laufen vor den Knoten aus.
      const fade = (s: number) => smooth(a, a + 5, s) * (1 - smooth(b - 5, b, s)), lanes = r.w > 3.5 && !dirt ? [-r.w * 0.5, r.w * 0.5] : [0], deep = dirt ? 0.5 : 0.2, cols: Col[] = [{ o: -r.w, y: 0, ao: 0.94 }];
      for (const c of lanes) for (const q of [-1, 1]) for (const [d, k] of [[-0.42, 0], [-0.14, 1], [0.14, 1], [0.42, 0]] as const) cols.push({ o: c + q * 0.86 + d, y: dirt && k ? (s) => 0.012 * fade(s) : 0, ao: k ? (s) => 1 - deep * fade(s) * (0.7 + 0.3 * Math.sin(s * 0.31 + c)) : 1 });
      cols.push({ o: r.w, y: 0, ao: 0.94 }); cols.sort((x, y) => (x.o as number) - (y.o as number)); flat.push({ g: band(r, cols, mt, a, b) });
      for (const sd of [-1, 1]) {
        const lay = (prof: Profile[], f: number, t: number, mat: (m: string) => string, h: (s: number) => number, wild: boolean) => { for (let k = 0; k < prof.length - 1; k++) { const mk = (p: Profile): Col => ({ o: (_s, x, z) => { if (!wild) return sd * (r.w + p.d); const q = onRoad(r, _s, sd * (r.w + 0.6)).p; void x; void z; return sd * (r.w + p.d * rag(q[0], q[2])); }, y: (s) => p.y * (p.y > 0 ? h(s) : 1), ao: p.ao }); flat.push({ g: band(r, sd < 0 ? [mk(prof[k + 1]), mk(prof[k])] : [mk(prof[k]), mk(prof[k + 1])], mat(prof[k].mat), f, t) }); } };
        // Abschnitte mit Gehsteig und mit Bankett; der Gehsteig senkt sich am Stadtrand ab
        const cut: [number, number, boolean][] = []; let from = a, now = city(a, sd * (r.w + 1.5)); for (let s = a + 0.5; s < b; s += 0.5) { const c = city(s, sd * (r.w + 1.5)); if (c !== now) { if (s - from > 2) cut.push([from, s, now]); else if (cut.length) cut[cut.length - 1][1] = s; from = s; now = c; } } cut.push([from, b, now]);
        cut.forEach(([f, t, c], i) => { if (c) lay(KERB, f, t, (m) => m, (s) => (i > 0 ? smooth(f, f + 2.4, s) : 1) * (i < cut.length - 1 ? 1 - smooth(t - 2.4, t, s) : 1), false); else lay(SHOULDER, Math.max(a, f - (i > 0 ? 2.4 : 0)), Math.min(b, t + (i < cut.length - 1 ? 2.4 : 0)), () => (dirt ? 'track' : 'shoulder'), () => 1, true); });
      }
      if (r.surface === 'road' && r.paint !== 'none') for (let s = a + 2.5; s < b - 3; s += 5) flat.push({ g: band(r, [{ o: -0.08, y: 0.014 }, { o: 0.08, y: 0.014 }], 'post', s, s + 2.2) });
      if (city(r.length / 2, 0) && r.surface === 'road') { // Zebrastreifen vor den Kreuzungen, Kanaldeckel dazwischen
        if (b - a > 14) for (const s of [a + 0.5, b - 3.1]) if (!(this.m.tunnels?.includes(r.id) && s > r.length - 20)) for (let o = -r.w + 0.45; o < r.w - 0.5; o += 1.02) flat.push({ g: strip(r, o, 0.016, o + 0.56, 0.016, 'mail', s, s + 2.6) });
        for (let s = 17; s < r.length - 8; s += 31) { const q = onRoad(r, s, r.w * 0.45), g = paint(new THREE.CylinderGeometry(0.42, 0.46, 0.03, 20), 'steel', (_x, y) => (y > 0 ? 0.7 : 0.4)); flat.push({ g, m: mat4([q.p[0], q.p[1] + 0.008, q.p[2]], Q(0, q.yaw)) }); }
      }
    }
    // alte Bremsspuren: zwei dunkle Bänder, die über den Rand hinausziehen
    for (const k of this.m.skids ?? []) { const r = this.m.roads.find((x) => x.id === k.road)!, at = (s: number) => { const f = clamp((s - k.from) / (k.to - k.from), 0, 1); return lerp(k.a, k.b, f * f * (1.6 - 0.6 * f)); }; for (const w of [-0.84, 0.84]) flat.push({ g: band(r, [-0.15, 0.15].map((d) => ({ o: (s: number) => at(s) + w + d * smooth(k.from, k.from + 3, s), y: 0.016, ao: (s: number) => lerp(0.95, 0.42, smooth(k.from, k.from + 4, s)) })), 'road', k.from, k.to) }); }
    for (const k of knots(this.m, this.up)) { const s = knotSheets(this.m, this.up, k); for (const q of [...s.road, ...s.edge]) if (q.pos.length) flat.push({ g: sheetGeo(q, q.mat === 'earth' || q.mat === 'soil' ? 'track' : q.mat) }); }
    for (const id of this.m.tunnels ?? []) { const r = this.m.roads.find((x) => x.id === id)!, q = onRoad(r, r.length - 8), g = make('portal', { fine: true }); g.position.set(q.p[0], q.p[1], q.p[2]); g.rotation.y = q.yaw; this.root.add(g); }
    if (flat.length) { const m = mesh(merge(flat), false, { fine: true, boden: true }); this.root.add(m); }
    if (this.m.water) { const g = this.waterGeo(this.m.water.pts, this.m.water.y); this.water = mesh(g, false); this.water.visible = this.up.includes('mill'); this.root.add(this.water); }
    for (const b of this.m.boxes ?? []) { const o = new THREE.Mesh(paint(new RoundedBoxGeometry(b.s[0] * 2, b.s[1] * 2, b.s[2] * 2, 2, 0.08) as unknown as THREE.BufferGeometry, b.surface === 'road' ? 'road' : b.surface === 'wood' ? 'plank' : 'concrete', (_x, y) => (y > 0 ? 1 : 0.6)), uber()); o.position.set(...b.p); o.rotation.y = b.yaw ?? 0; o.castShadow = o.receiveShadow = true; this.root.add(o); }
  }
  private waterGeo(pts: [number, number, number][], y: number) { const c = new THREE.CatmullRomCurve3(pts.map(([x, z]) => V(x, y, z))), n = 90, P: number[] = [], I: number[] = []; for (let i = 0; i <= n; i++) { const p = c.getPoint(i / n), t = c.getTangent(i / n), f = (i / n) * (pts.length - 1), k = Math.min(pts.length - 2, Math.floor(f)), w = pts[k][2] + (pts[k + 1][2] - pts[k][2]) * (f - k); for (const s of [-1, 1]) P.push(p.x - t.z * s * w * 0.86, y, p.z + t.x * s * w * 0.86); if (i < n) { const a = i * 2; I.push(a, a + 1, a + 2, a + 2, a + 1, a + 3); } } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setIndex(I); g.computeVertexNormals(); if (g.getAttribute('normal').getY(0) < 0) { for (let i = 0; i < I.length; i += 3) [I[i], I[i + 1]] = [I[i + 1], I[i]]; g.setIndex(I); g.computeVertexNormals(); } return paint(g, 'water'); }
  /** Holzbrücke aus einzelnen Bohlen, Trägern und Stützen */
  private deck(r: Road, open: boolean, rnd: Rng) {
    if (r.surface !== 'wood') { this.root.add(mesh(merge([{ g: strip(r, -r.w, 0, r.w, 0, 'concrete') }, { g: strip(r, r.w, -0.45, -r.w, -0.45, 'concrete', 0, r.length, 0.5) }, { g: strip(r, -r.w, -0.45, -r.w, 0, 'concrete') }, { g: strip(r, r.w, 0, r.w, -0.45, 'concrete') }]), true, { fine: true })); return; }
    const parts: Teil[][] = [[], []], under: Teil[] = [], half = r.length / 2, split = r.needs === 'mill', UP = V(0, 1, 0);
    for (let s = 0.2; s < r.length; ) { const w = rnd.range(0.34, 0.5), q = onRoad(r, s + w / 2), k = split && s > half ? 1 : 0, l = 2 * r.w + rnd.range(-0.06, 0.34), n = l / 2 - rnd.range(0.3, 0.4); parts[k].push({ g: brett(w * 0.95, 0.12, l, rnd.next() > 0.45 ? 'plank' : rnd.next() > 0.3 ? 'plank2' : 'holzgrau', rnd, { nagel: [-n, n], sag: rnd.range(0, 0.012), biss: rnd.next() < 0.13 ? [[rnd.next() < 0.5 ? 0.015 : 0.985, rnd.next() < 0.5 ? 1 : -1, 0.16]] : [] }), m: mat4([q.p[0], q.p[1] - 0.062 + rnd.range(-0.014, 0.006), q.p[2]], Q(-Math.asin(q.t[1]), q.yaw + rnd.range(-0.018, 0.018), rnd.range(-0.006, 0.006)).multiply(legt(UP, V(1, 0, 0)))) }); s += w; }
    for (const o of [-0.72, 0.05, 0.72]) for (let s = 0; s < r.length - 0.6; s += 3) { const a = onRoad(r, s, o * r.w, -0.29), b = onRoad(r, Math.min(r.length, s + 3.12), o * r.w, -0.29); (split ? parts[s > half ? 1 : 0] : under).push(von(V(...a.p), V(...b.p), UP, 0.22, 0.32, 'rail', rnd, { fase: 0.025 })); }
    if (!split) for (let s = 3; s < r.length - 2; s += 5.2) { // Joche: zwei Stämme, Querholz, Andreaskreuz, Seil um die Köpfe
      const L = [-1, 1].map((o) => { const a = onRoad(r, s, o * r.w * 0.74, -0.52), b = onRoad(r, s, o * r.w * 0.96); return { o, a: V(...a.p), y: this.m.height(b.p[0], b.p[2]) - 0.5, b: V(...b.p) }; }), q = onRoad(r, s), t = V(...q.t); under.push(von(V(...onRoad(r, s, -r.w * 0.98, -0.57).p), V(...onRoad(r, s, r.w * 0.98, -0.57).p), UP, 0.26, 0.24, 'rail', rnd, { fase: 0.03, biss: [[0.02, 1, 0.13]] }));
      const st = L.filter((x) => x.y < x.a.y - 0.6); for (const x of st) { const e = x.b.clone().setY(x.y); under.push(stamm(e, x.a.clone().setY(x.a.y - 0.1), 0.23, 0.19, 'trunk', rnd, 9), bund(x.a.clone().setY(x.a.y - 0.42), x.a.clone().sub(e), 0.21, rnd)); }
      if (st.length === 2 && Math.min(st[0].a.y - st[0].y, st[1].a.y - st[1].y) > 1.5) { const [u, v] = st, f = t.clone().setY(0).normalize(), lo = (x: (typeof st)[0]) => x.a.clone().lerp(x.b.clone().setY(x.y), 0.72); under.push(von(u.a.clone().setY(u.a.y - 0.6).addScaledVector(f, 0.24), lo(v).addScaledVector(f, 0.24), f, 0.2, 0.07, 'plank2', rnd, { nagel: [0] }), von(v.a.clone().setY(v.a.y - 0.6).addScaledVector(f, -0.24), lo(u).addScaledVector(f, -0.24), f.clone().negate(), 0.2, 0.07, 'plank', rnd)); }
    }
    // Widerlager: Trockenmauer unter jedem Ende, darauf eine Schwelle, an der die Fahrbahn sauber anschliesst
    const ends: Teil[] = []; for (const [s, d] of [[0, 1], [r.length, -1]] as const) { const q = onRoad(r, s), k = V(...q.t).setY(0).normalize().multiplyScalar(d), y = this.m.height(q.p[0] + k.x * 2.2, q.p[2] + k.z * 2.2), h = Math.max(1.1, q.p[1] - 0.12 - y + 0.8); ends.push(...mauer(r.w * 2 + 1.7, h, 0.95, 'feldstein', rnd, mat4([q.p[0] + k.x * 0.42, q.p[1] - 0.17 - h, q.p[2] + k.z * 0.42], Q(0, q.yaw))), { g: brett(0.34, 0.2, r.w * 2 + 0.5, 'rail', rnd, { fase: 0.03 }), m: mat4([q.p[0] + k.x * 0.1, q.p[1] - 0.098, q.p[2] + k.z * 0.1], Q(0, q.yaw).multiply(legt(UP, V(1, 0, 0)))) }); for (const o of [-1, 1]) { const c = onRoad(r, s, o * (r.w + 0.42)); for (let i = 0; i < 3; i++) ends.push({ g: stein(0.56 - i * 0.05, 0.42, 0.56 - i * 0.05, 'feldstein', rnd, 0.06, 0.8 + i * 0.1), m: mat4([c.p[0] + k.x * 0.3, c.p[1] - 0.72 + i * 0.41, c.p[2] + k.z * 0.3], Q(0, q.yaw + o * 0.1 + rnd.range(-0.12, 0.12))) }); } }
    if (!split) { this.root.add(mesh(merge([...parts[0], ...under, ...ends]), true, { fine: true })); return; }
    this.root.add(mesh(merge(ends), true, { fine: true }));
    const mk = (k: 0 | 1) => { const e = onRoad(r, k ? r.length : 0), g = new THREE.Group(), o = mesh(merge(parts[k]), true, { fine: true }); g.position.set(...e.p); o.position.set(-e.p[0], -e.p[1], -e.p[2]); g.rotation.order = 'YXZ'; const inner = new THREE.Group(); inner.add(o); g.add(inner); g.userData = { t: V(...e.t).multiplyScalar(k ? 1 : -1) }; this.root.add(g); return g; };
    this.bridge = { a: mk(0), b: mk(1), yaw: 0 }; this.bridgeK = open ? 1 : 0; this.setBridge(this.bridgeK);
  }
  /** 0 hochgeklappt, 1 befahrbar */
  setBridge(k: number) { if (!this.bridge) return; for (const g of [this.bridge.a, this.bridge.b]) { const t = g.userData.t as THREE.Vector3, ax = V(-t.z, 0, t.x).normalize(); g.quaternion.setFromAxisAngle(ax, -(1 - k) * 1.22); } }
  private obstacles() {
    const inst = new Map<string, { m: THREE.Matrix4; id: string; src: string }[]>();
    for (const o of this.m.obstacles) {
      if (o.hidden || o.kind === 'rail' || o.kind === 'railgap') { if (o.kind.startsWith('rail')) { const k = o.source ? `src:${o.source}` : 'rail'; (inst.get(k) ?? inst.set(k, []).get(k)!).push({ m: mat4(o.p, Q(0, o.yaw ?? 0)), id: o.id, src: o.source ?? '' }); } continue; }
      if (o.unless && this.up.includes(o.unless)) continue;
      if (o.dynamic === 'sign') { this.makeSign(o); continue; }
      const a = o.asset ?? ASSET[o.kind]; if (!a || !MODELS[a]) continue; const g = make(a, { fine: true, wall: o.kind === 'house' || o.kind === 'home' }), y = o.shape === 'box' ? o.p[1] - o.s[1] : o.p[1]; g.position.set(o.p[0], y, o.p[2]); g.rotation.y = o.yaw ?? 0; g.scale.setScalar(o.scale ?? 1); if (o.kind === 'cone') this.cones[this.m.obstacles.filter((x) => x.kind === 'cone').indexOf(o)] = g;
      if (o.group) { g.visible = false; g.userData.group = o.group; this.blocks.add(g); (this.obs.get(o.id) ?? this.obs.set(o.id, []).get(o.id)!).push(g); continue; }
      if (a === 'mill') this.wheel = g.parts.rad; (this.obs.get(o.source ?? o.id) ?? this.obs.set(o.source ?? o.id, []).get(o.source ?? o.id)!).push(g); this.root.add(g); if (!o.dynamic && o.kind !== 'cone') this.far(g);
      if (o.source && MODELS[o.kind === 'fence' ? 'fencebit' : 'stump'] && o.kind === 'fence') { const s = make('fencebit'); s.position.copy(g.position); s.rotation.y = g.rotation.y; s.visible = false; this.root.add(s); this.stubs.set(o.source, [s]); }
    }
    for (const [k, l] of inst) {
      const add = (asset: string) => { const im = new THREE.InstancedMesh(solid(asset), uber({ fine: true }), l.length); l.forEach((x, i) => im.setMatrixAt(i, x.m)); im.castShadow = im.receiveShadow = true; im.computeBoundingSphere(); this.root.add(im); return im; };
      const im = add('rail'); if (k.startsWith('src:')) { const id = k.slice(4), st = add('railstub'); st.visible = false; this.obs.set(id, [im]); this.stubs.set(id, [st]); }
    }
    if (this.m.id !== 'home') { const t = make('tor', { fine: true, see: 'ende' }), g = this.m.gate; t.position.set(...g.p); t.position.y = this.m.height(g.p[0], g.p[2]); t.rotation.y = g.yaw; this.root.add(t); for (const s of [-1, 1]) { const f = make('feder'); f.position.set(g.p[0] + Math.cos(g.yaw) * s * 6.4, g.p[1] - 0.1, g.p[2] - Math.sin(g.yaw) * s * 6.4); this.flags.push(f.parts.tuch); this.root.add(f); } }
  }
  private makeSign(o: ObstacleDef) { if (MODELS.schildblatt) { const g = make('schildblatt', { fine: true }); g.position.set(...o.p); this.sign = g; this.root.add(g); return; } const g = new THREE.Group(), p = mesh(plank(o.s[0] * 2, o.s[1] * 1.1, o.s[2] * 2, 'bank2', 1, 0.45)), f = mesh(plank(o.s[0] * 1.7, o.s[1] * 0.7, o.s[2] * 2 + 0.06, 'mail', 1, 0.4)); p.position.y = f.position.y = o.s[1] * 0.35; const post = rod(V(0, -o.s[1], 0), V(0, o.s[1], 0), 0.14, 'steel'), pm = mesh(post.g); pm.applyMatrix4(post.m); g.add(p, f, pm); g.position.set(...o.p); this.sign = g; this.root.add(g); }
  /** Leitungen von Mast zu Mast, mit Durchhang. Am angenagten Mast hängen sie tiefer. */
  private wires() {
    const l = this.m.props.filter((p) => p.asset === 'pole' || p.asset === 'mast'), g: { g: THREE.BufferGeometry; m?: THREE.Matrix4 }[] = [], top = (p: PropDef, q: number): THREE.Vector3 => new THREE.Vector3(p.asset === 'mast' ? 0.3 + q : q, 6.06 - (p.asset === 'mast' ? q * 0.05 : 0), 0).applyMatrix4(mat4(p.p, Q(0, p.yaw), p.s));
    for (let i = 1; i < l.length; i++) { const a = l[i - 1], b = l[i]; if (Math.hypot(a.p[0] - b.p[0], a.p[2] - b.p[2]) > 60) continue; for (const q of [-0.85, 0.85]) { const s = top(a, q), e = top(b, top(a, 0.85).distanceTo(top(b, 0.85)) + top(a, -0.85).distanceTo(top(b, -0.85)) <= top(a, 0.85).distanceTo(top(b, -0.85)) + top(a, -0.85).distanceTo(top(b, 0.85)) ? q : -q), sag = 1.15 + (i % 3) * 0.35 + (q > 0 ? 0.25 : 0), pts = Array.from({ length: 11 }, (_, k) => { const f = k / 10, v = s.clone().lerp(e, f); v.y -= sag * 4 * f * (1 - f); return v; }); g.push({ g: paint(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), 14, 0.028, 4, false), 'dark') }); } }
    if (g.length) { const w = mesh(merge(g), true, { see: true }); w.receiveShadow = false; this.root.add(w); }
  }
  private props() {
    this.wires(); const T = 42, by = new Map<string, { m: THREE.Matrix4; n: number }[]>();
    for (const [n, p] of this.m.props.entries()) {
      if (p.asset === 'mascot' || p.asset === 'scarecrow') { const g = make(p.asset, { fine: true }); g.position.set(...p.p); g.rotation.y = p.yaw + Math.PI; g.scale.setScalar(p.s); this.root.add(g); if (p.asset === 'mascot') this.mascot = g; else this.crow = g; continue; }
      // Zweite Wuchsform derselben Art, nur im Bild: Körper und Masse bleiben die der Requisite
      const b = `${p.asset}b`, a = MODELS[b] && ((n * 2654435761) >>> 0) % 5 < 2 ? b : p.asset, K = p.asset === 'corn' ? T / 2 : T, k = `${a}|${Math.floor(p.p[0] / K)}|${Math.floor(p.p[2] / K)}`; (by.get(k) ?? by.set(k, []).get(k)!).push({ m: mat4(p.p, Q(0, p.yaw), p.s), n });
    }
    for (const [key, l] of by) { const v = key.split('|')[0], a = v.replace(/(?<=\d|bush|corn)b$/, ''), plant = /^(pine|puff|corn|bush)/.test(a), im = new THREE.InstancedMesh(solid(v), uber({ sway: plant, vary: true, double: plant, see: /^(pole|mast|tafel|lamp)/.test(a) }), l.length); l.forEach((x, i) => { im.setMatrixAt(i, x.m); if (plant) { const p = this.m.props[x.n]; this.plants.set(x.n, { im, i, m: x.m, a, p: p.p, s: p.s, r: (a[0] === 'p' ? (a[1] === 'i' ? 1.15 : 0.95) : a === 'bush' ? 0.85 : 0.6) * p.s }); const k = `${Math.floor(p.p[0] / 6)}|${Math.floor(p.p[2] / 6)}`; (this.near.get(k) ?? this.near.set(k, []).get(k)!).push(x.n); } }); im.castShadow = true; im.receiveShadow = true; im.computeBoundingSphere(); this.root.add(im); if (!a.startsWith('tafel')) this.far(im, a === 'corn' ? 1.1 : plant ? 2 : 1); if (/^(corn|bush|rock|stump)/.test(a)) this.small.push(im); }
  }
  /** Pflanzen, die auf Berührung reagieren: jede kennt ihren Platz in der Instanzliste */
  private plants = new Map<number, { im: THREE.InstancedMesh; i: number; m: THREE.Matrix4; a: string; p: V3; s: number; r: number }>(); private near = new Map<string, number[]>(); private moving = new Map<number, { t: number; k: number; x: number; z: number }>();
  /** Anstoss bei p: die nächste Pflanze dieses Hindernisses schwankt vom Aufprall weg. Liefert, was es war. */
  knock(id: string, p: V3, k: number): { asset: string; p: V3; s: number } | null {
    let best = 1e9, n = -1; for (const o of this.m.obstacles) { if (o.id !== id) continue; if (o.prop !== undefined) { const d = Math.hypot(o.p[0] - p[0], o.p[2] - p[2]); if (d < best) { best = d; n = o.prop; } } }
    if (id === 'maisfeld') for (const [i, q] of this.plants) if (q.a === 'corn') { const d = Math.hypot(q.p[0] - p[0], q.p[2] - p[2]); if (d < 2.4) this.sway(i, k * (1 - d / 3), q.p[0] - p[0], q.p[2] - p[2]); if (d < best) { best = d; n = i; } }
    const q = this.plants.get(n); if (!q) return null; this.sway(n, k, q.p[0] - p[0], q.p[2] - p[2]); return { asset: q.a, p: q.p, s: q.s };
  }
  sway(n: number, k: number, x: number, z: number) { const o = this.moving.get(n), l = Math.hypot(x, z) || 1; if (o && o.k * Math.exp(-o.t * 2) > k) return; this.moving.set(n, { t: 0, k, x: x / l, z: z / l }); }
  /** Streifen durch Laub: Pflanzen im Umkreis bewegen sich, wenn etwas hindurchfährt oder -läuft */
  brush(p: THREE.Vector3, vx: number, vz: number, reach: number, hit: (p: V3, s: number, a: string) => void) {
    const sp = Math.hypot(vx, vz); if (sp < 1) return; const i = Math.floor(p.x / 6), j = Math.floor(p.z / 6); for (let a = -1; a <= 1; a++) for (let b = -1; b <= 1; b++) for (const n of this.near.get(`${i + a}|${j + b}`) ?? []) { const q = this.plants.get(n)!, d = Math.hypot(q.p[0] - p.x, q.p[2] - p.z); if (d > q.r + reach) continue; const o = this.moving.get(n); if (o && o.t < 0.35) continue; this.sway(n, Math.min(0.5, 0.12 + sp * 0.03), vx, vz); if (!o || o.t > 0.8) hit(q.p, q.s, q.a); }
  }
  /** Angestossene Pflanzen schwingen um ihren Fuss aus: Stämme steif und kurz, Büsche und Mais weich */
  private swaying(dt: number) {
    for (const [n, w] of this.moving) {
      const q = this.plants.get(n)!; w.t += dt; if (w.t > 2.6) { q.im.setMatrixAt(q.i, q.m); q.im.instanceMatrix.needsUpdate = true; this.moving.delete(n); continue; }
      const soft = q.a === 'bush' || q.a === 'corn', reach = q.a === 'corn' ? 0.75 : soft ? 0.34 : 0.15, a = Math.sin(w.t * (soft ? 17 : 11) + 0.9) * Math.exp(-w.t * (soft ? 3.4 : 2.1)) * w.k * reach;
      const f = q.a === 'bush' ? 1 - Math.abs(a) * 0.55 : 1, wide = 1 / Math.sqrt(f);
      SW.foot.set(...q.p); SW.turn.setFromAxisAngle(SW.axis.set(w.z, 0, -w.x), a); SW.size.set(wide, f, wide);
      SW.m.compose(SW.foot, SW.turn, SW.size).multiply(SW.back.makeTranslation(-SW.foot.x, -SW.foot.y, -SW.foot.z)).multiply(q.m); q.im.setMatrixAt(q.i, SW.m); q.im.instanceMatrix.needsUpdate = true;
    }
  }
  private stationsHeist() {
    const m = this.m, put = (n: string, p: V3, yaw: number, s = 1) => { const g = make(n, { fine: true }); g.position.set(...p); g.rotation.y = yaw; g.scale.setScalar(s); this.root.add(g); return g; };
    const tuer = (p: V3, h: number): V3 => [p[0], p[1] + h, p[2] - 0.5]; // die Karte nennt den Boden vor der Tür, das Modell sitzt mittig im Mauerbogen auf Podesthöhe
    this.vault = put('tresor', tuer(m.vault.p, 1.42), m.vault.yaw - Math.PI, 1.05); this.vault2 = put('tresor2', tuer(m.vault2.p, 1.32), m.vault2.yaw - Math.PI, 0.92);
    const g = this.ground; this.lever = put('hebel', [m.lever.p[0], g.floor(m.lever.p[0], m.lever.p[2]), m.lever.p[2]], Math.PI * 0.85); this.divert = put('weiche', [m.diverter.p[0], g.floor(m.diverter.p[0], m.diverter.p[2]), m.diverter.p[2]], 0);
  }
  // ---------------------------------------------------------------- Rinnen
  private boards(d: PieceDef, half: 0 | 1 | 2) {
    const out: Teil[] = [], rnd = new Rng(d.id.split('').reduce((a, c) => a * 31 + c.charCodeAt(0), 7) >>> 0), X = V(1, 0, 0), Y = V(0, 1, 0), Z = V(0, 0, 1);
    for (const b of pieceBoxes(d)) {
      const q = new THREE.Quaternion(...b.q), L = b.h[2] * 2, at = (x: number, y: number, z: number) => V(x, y, z).applyQuaternion(q).add(V(...b.p)), leg = (g: THREE.BufferGeometry, p: THREE.Vector3, up: THREE.Vector3, l: THREE.Vector3, rot = Q()) => out.push({ g, m: mat4(p, q.clone().multiply(rot).multiply(legt(up, l))) });
      const z0 = half === 2 ? 0 : -L / 2, z1 = half === 1 ? 0 : L / 2, len = z1 - z0, zm = (z0 + z1) / 2, s = b.part === 'left' ? -1 : 1, O = V(s, 0, 0); // vorn ist -z
      if (d.mat === 'earth') { if (b.part === 'floor') out.push({ g: plank(b.h[0] * 2 + 0.1, 0.16, len, 'soil', 0.85, 0.4), m: mat4(at(0, -0.02, zm), q) }); else out.push({ g: aufwurf(len, 0.34, b.h[1] * 2.3, 'soil', rnd), m: mat4(at(s * 0.2, -b.h[1] - 0.08, zm), q) }); continue; }
      if (d.mat === 'concrete' || d.mat === 'pipe') { // Fertigteile aus Beton, gestossen und verklammert; Blechrutsche mit Bördelkante und Rippen
        const bl = d.mat === 'pipe', n = Math.max(1, Math.round(len / (bl ? 1.9 : 2.3))), l = len / n; for (let i = 0; i < n; i++) { const z = z0 + (i + 0.5) * l, w = b.part === 'floor' || b.part === 'roof' || b.part === 'end' ? b.h[0] * 2 + 0.03 : b.h[1] * 2 + 0.03, up = b.part === 'floor' || b.part === 'roof' ? Y : b.part === 'end' ? Z : O; if (b.part === 'end') { leg(brett(b.h[1] * 2, 0.12, w, bl ? 'steel' : 'concrete', rnd, { schief: [0, 0] }), at(0, 0, 0), Z, X); break; } leg(brett(w, bl ? 0.07 : 0.13, l - (bl ? 0.004 : 0.03), bl ? 'steel' : 'concrete', rnd, { schief: [0, 0], fase: bl ? 0.012 : 0.02, ao: b.part === 'floor' ? 0.85 : 1 }), at(b.part === 'floor' || b.part === 'roof' ? 0 : -s * (bl ? 0.015 : -0.015), b.part === 'floor' ? (bl ? 0.015 : -0.015) : 0, z), up, Z);
          if (b.part === 'left' || b.part === 'right') { leg(brett(b.h[1] * 2 + 0.1, 0.05, bl ? 0.09 : 0.16, 'iron', rnd, { schief: [0, 0], fase: 0.01 }), at(s * (bl ? 0.045 : 0.1), 0, z0 + i * l + (i ? 0 : 0.1)), O, Z); if (bl) { const u = at(s * 0.02, b.h[1] + 0.01, z - l / 2), v = at(s * 0.02, b.h[1] + 0.01, z + l / 2); out.push(rod(u, v, 0.045, 'steel', 7)); } } }
        continue; }
      if (b.part === 'floor') { const n = Math.max(1, Math.round(len / 0.42)), e = b.h[0] - 0.14; for (let i = 0; i < n; i++) { const w = len / n; leg(brett(w * rnd.range(0.93, 0.985), 0.07, b.h[0] * 2 + rnd.range(-0.02, 0.12), rnd.next() < 0.18 ? 'holzgrau' : i % 2 ? 'plank' : 'plank2', rnd, { nagel: [-e, e], ao: 0.95, biss: rnd.next() < 0.12 ? [[rnd.next() < 0.5 ? 0.02 : 0.98, 1, 0.11]] : [] }), at(rnd.range(-0.02, 0.02), 0.015 + rnd.range(-0.008, 0.003), z0 + (i + 0.5) * w), Y, X, Q(rnd.range(-0.015, 0.015), rnd.range(-0.03, 0.03), 0)); } for (const o of [-1, 1]) leg(brett(0.1, 0.12, len, 'rail', rnd, { fase: 0.014 }), at(o * (b.h[0] - 0.2), -0.082, zm), Y, Z); }
      else if (b.part === 'end') { for (let i = 0; i < 3; i++) leg(brett((b.h[1] * 2) / 3 - 0.012, 0.06, b.h[0] * 2 + rnd.range(-0.04, 0.12), i % 2 ? 'plank' : 'plank2', rnd, { nagel: [-b.h[0] + 0.12, b.h[0] - 0.12], biss: i === 2 ? [[rnd.range(0.3, 0.7), rnd.next() < 0.5 ? 1 : -1, 0.09]] : [] }), at(rnd.range(-0.03, 0.03), -b.h[1] + ((i + 0.5) * b.h[1] * 2) / 3, -0.02), Z, X, Q(0, 0, rnd.range(-0.03, 0.03))); for (const o of [-1, 1]) leg(brett(0.1, 0.08, b.h[1] * 2 + 0.14, 'rail', rnd), at(o * (b.h[0] - 0.12), 0, -0.09), Z.clone().negate(), Y); }
      else { const rows = b.h[1] > 0.36 ? 2 : 1, hh = (b.h[1] * 2) / rows, nP = Math.max(2, Math.round(len / 1.5) + 1), pz = Array.from({ length: nP }, (_, i) => z0 + 0.2 + ((len - 0.4) * i) / (nP - 1)); // Seitenbretter innen bündig, Pfosten aussen, oben schräg abgesägt oder angenagt
        for (let i = 0; i < rows; i++) leg(brett(hh - 0.012, 0.07, len + rnd.range(0.02, 0.16), d.mat === 'board' ? (i ? 'plank2' : 'plank') : ['plank2', 'plank', 'holzgrau'][(i + rnd.int(2)) % 3], rnd, { nagel: pz.map((z) => z - zm), dreh: rnd.range(-0.05, 0.05), biss: i === rows - 1 && rnd.next() < 0.5 ? [[rnd.range(0.2, 0.8), -s, rnd.range(0.08, 0.14)]] : [] }), at(-s * 0.015 + rnd.range(-0.006, 0.006), -b.h[1] + (i + 0.5) * hh, zm), O, Z, Q(rnd.range(-0.008, 0.008), rnd.range(-0.005, 0.005), 0));
        for (const z of pz) leg(brett(0.11, 0.08, b.h[1] * 2 + 0.24, 'rail', rnd, { schief: [0, rnd.range(-0.04, 0.04)] }), at(s * 0.062, 0.0, z), O, Y, Q(rnd.range(-0.03, 0.03), 0, 0)); }
    }
    return out;
  }
  /** Stützen aus dünnen Stämmen, oben mit Seil an ein Querholz gebunden, hohe Paare mit Strebe */
  private legsFor(d: PieceDef) {
    if (!d.floor || d.mat === 'earth' || d.mat === 'pipe') return null; const out: Teil[] = [], a = V(...d.a), b = V(...d.b), L = a.distanceTo(b), f = b.clone().sub(a).normalize(), r = V(-f.z, 0, f.x).normalize(), n = Math.max(1, Math.round(L / 2.4)), rnd = new Rng(Math.round(Math.abs(a.x * 91 + a.z * 37 + b.y * 13) * 10) + 5), g = f.clone().setY(0).normalize();
    for (let i = 0; i <= n; i++) { if (i === n && L < 3) continue; const p = a.clone().addScaledVector(f, clamp((i * L) / n, 0.35, L - 0.35)); const ends: THREE.Vector3[] = []; for (const s of [-1, 1]) { const t = p.clone().addScaledVector(r, s * (d.w / 2 - 0.05)); t.y -= 0.2; const e = t.clone().addScaledVector(r, s * 0.18); e.y = this.m.height(e.x, e.z) - 0.25; if (t.y - e.y < 0.3) continue; e.addScaledVector(g, rnd.range(-0.08, 0.08)); out.push(stamm(e, t, 0.11, 0.085, 'trunk', rnd, 7)); if (t.y - e.y > 0.8) out.push(bund(t.clone().lerp(e, 0.12 / (t.y - e.y) + 0.02), t.clone().sub(e), 0.098, rnd)); ends.push(t, e); }
      if (ends.length) out.push(von(p.clone().addScaledVector(r, -d.w / 2 - 0.16).setY(p.y - 0.2), p.clone().addScaledVector(r, d.w / 2 + 0.16).setY(p.y - 0.2), V(0, 1, 0), 0.12, 0.1, 'rail', rnd, { biss: rnd.next() < 0.4 ? [[0.03, 1, 0.08]] : [] }));
      if (ends.length === 4 && ends[0].y - ends[1].y > 1.3) out.push(von(ends[0].clone().lerp(ends[1], 0.2).addScaledVector(g, 0.12), ends[2].clone().lerp(ends[3], 0.8).addScaledVector(g, 0.12), g, 0.13, 0.045, 'plank2', rnd)); }
    return out.length ? mesh(merge(out)) : null;
  }
  private piece(d: PieceDef): PieceVis {
    const root = new THREE.Group(), v: PieceVis = { def: d, root, halves: [], ghost: null, legs: this.legsFor(d), stub: null, state: -1, pop: 1 }; this.root.add(root);
    const support = d.slot?.kind === 'support';
    if (support) { const a = V(...d.a), b = V(...d.b), m = a.clone().add(b).multiplyScalar(0.5), f = b.clone().sub(a).normalize(), r = V(-f.z, 0, f.x), g = f.clone().setY(0).normalize(), l: Teil[] = [], rnd = new Rng(77); for (const s of [-1, 1]) { const e = m.clone().addScaledVector(r, s * 0.95), t = m.clone().addScaledVector(r, s * 0.35).setY(m.y - 0.2); e.y = this.m.height(e.x, e.z) - 0.2; l.push(stamm(e, t, 0.15, 0.12, 'trunk', rnd, 9), bund(t.clone().lerp(e, 0.14), t.clone().sub(e), 0.135, rnd)); } l.push(von(m.clone().addScaledVector(r, -0.95).setY(m.y - 0.17), m.clone().addScaledVector(r, 0.95).setY(m.y - 0.17), V(0, 1, 0), 0.26, 0.14, 'plank2', rnd, { biss: [[0.03, 1, 0.12], [0.97, -1, 0.1]], nagel: [-0.4, 0.4] }), von(m.clone().addScaledVector(r, -0.62).setY(m.y - 0.75).addScaledVector(g, 0.16), m.clone().addScaledVector(r, 0.62).setY(m.y - 0.7).addScaledVector(g, 0.16), g, 0.15, 0.05, 'plank', rnd, { nagel: [-0.5, 0.5] })); const o = mesh(merge(l)); root.add(o); v.halves = [o]; }
    else if (d.weak) for (const h of [1, 2] as const) { const g = new THREE.Group(), e = h === 1 ? d.b : d.a; g.position.set(...e); const o = mesh(merge(this.boards(d, h)), true, { fine: true }); o.position.set(-e[0], -e[1], -e[2]); g.add(o); root.add(g); v.halves.push(g); }
    else { const l = this.boards(d, 0); if (l.length) { const o = mesh(merge(l), true, { fine: true }); root.add(o); v.halves = [o]; } }
    if (d.slot && v.halves[0]) { const gh = new THREE.Mesh(d.weak ? merge(this.boards(d, 0)) : (v.halves[0] as THREE.Mesh).geometry.clone(), uber({ ghost: true })); const a = (gh.geometry.getAttribute('am') as THREE.BufferAttribute).clone(); for (let i = 0; i < a.count; i++) { a.setX(i, 255); a.setY(i, MAT.ghost); } gh.geometry.setAttribute('am', a); gh.renderOrder = 3; root.add(gh); v.ghost = gh; if (d.slot.kind === 'wall' && d.slot.route === 'A' && d.slot.needed) { const l: { g: THREE.BufferGeometry; m?: THREE.Matrix4 }[] = [], f = V(...d.b).sub(V(...d.a)).normalize(), r = V(-f.z, 0, f.x).normalize(); for (const e of [d.a, d.b]) { const p = V(...e).addScaledVector(r, d.w / 2); l.push({ g: brett(0.26, 0.07, 0.3, 'plank2', new Rng(9), { biss: [[0.9, 1, 0.15], [0.95, -1, 0.12]] }), m: mat4(p.clone().setY(p.y + 0.14).addScaledVector(f, e === d.a ? 0.1 : -0.1), legt(r, f.clone().multiplyScalar(e === d.a ? 1 : -1))) }); } v.stub = mesh(merge(l)); root.add(v.stub); } }
    if (v.legs) root.add(v.legs); return v;
  }
  ghostOf(d: PieceDef) { const g = merge(this.boards(d, 0)), a = g.getAttribute('am') as THREE.BufferAttribute; for (let i = 0; i < a.count; i++) { a.setX(i, 255); a.setY(i, MAT.ghost); } const o = new THREE.Mesh(g, uber({ ghost: true })); o.renderOrder = 3; return o; }
  private freePiece(d: PieceDef) { const g = new THREE.Group(), l = this.boards(d, 0); if (l.length) g.add(mesh(merge(l), true)); const e = this.legsFor(d); if (e) g.add(e); this.root.add(g); return g; }

  /** Kegel wegfegen: hoch, viel Drehung, bleibt liegen */
  fling(i: number, v: THREE.Vector3) { const o = this.cones[i]; if (!o || o.userData.off) return; o.userData.off = true; o.visible = true; this.air.push({ o, v: V(v.x * 0.9 + (i % 2 ? 1.6 : -1.6), 3.6 + v.length() * 0.22, v.z * 0.9 + (i % 3) - 1), w: V(7 + (i % 3) * 3, 4, i % 2 ? 9 : -9), y: o.position.y, t: 0 }); }
  private flying(dt: number) { for (let i = this.air.length - 1; i >= 0; i--) { const a = this.air[i]; a.t += dt; a.v.y -= 15 * dt; a.o.position.addScaledVector(a.v, dt); a.o.rotation.x += a.w.x * dt; a.o.rotation.z += a.w.z * dt; const f = this.ground.floor(a.o.position.x, a.o.position.z, a.o.position.y + 1) + 0.16; if (a.o.position.y < f) { a.o.position.y = f; a.v.multiplyScalar(0.5); a.v.y = Math.abs(a.v.y) * 0.7; a.w.multiplyScalar(0.55); if (a.t > 0.5 && a.v.length() < 1.2) { a.o.rotation.set(Math.PI / 2, a.o.rotation.y, 0); this.air.splice(i, 1); } } } }
  // ---------------------------------------------------------------- laufend
  update(v: View, dt: number, t: number, cam: THREE.Vector3, truck: THREE.Vector3, wind: number) {
    this.lod(cam); this.swaying(dt);
    const act = v.phase === 'prep' || v.phase === 'flow';
    for (const [id, p] of this.pieces) {
      const link = p.def.link, s = v.slots[link ?? id], st = s ? (link && s[0] === 2 ? 0 : s[0]) : 1, built = st === 1; if (st !== p.state) { if (p.state >= 0 && built) p.pop = 0; p.state = st; }
      p.pop = Math.min(1, p.pop + dt * 3.2); const pop = p.pop >= 1 ? 1 : 1 + Math.sin(p.pop * 9) * (1 - p.pop) * 0.22 - (1 - p.pop) ** 3; const hold = !!s && !built && s[3] === 1;
      for (const h of p.halves) { h.visible = built || (st === 2 && p.halves.length === 2); }
      if (p.halves.length === 1 && p.def.slot) { const h = p.halves[0]; h.scale.setScalar(1); if (pop !== 1) { const m = p.def; h.position.set(0, (pop - 1) * 0.8, 0); void m; } else h.position.set(0, 0, 0); }
      if (p.halves.length === 2) { const bend = s?.[2] ?? 0, f = V(...p.def.b).sub(V(...p.def.a)).normalize(), ax = V(-f.z, 0, f.x), sh = built && bend > 0.02 ? Math.sin(t * 38) * bend * 0.022 : 0, wob = v.coinState === 'roll' && built && v.slots[p.def.weak!]?.[0] !== 1 ? Math.sin(t * 26) * 0.02 : 0, an = st === 2 ? 1.05 : bend * 0.16 + sh + wob; p.halves[0].quaternion.setFromAxisAngle(ax, an); p.halves[1].quaternion.setFromAxisAngle(ax, -an); }
      if (p.legs) p.legs.visible = built || p.def.floor === true && !p.def.slot; if (p.stub) p.stub.visible = !built;
      if (p.ghost) { const need = act && !built && !hold && p.def.slot!.route === v.route && (p.def.slot!.needed || st === 2); p.ghost.visible = need; if (need) p.ghost.scale.setScalar(1), (p.ghost as THREE.Mesh).position.y = 0.03 + Math.sin(t * 3.4) * 0.03; }
    }
    const keep = new Set<string>(); for (const d of v.free) { keep.add(d.id); if (!this.free.has(d.id)) this.free.set(d.id, this.freePiece(d)); } for (const [id, o] of this.free) if (!keep.has(id)) { this.root.remove(o); this.free.delete(id); }
    for (const [id, n] of Object.entries(v.sources)) { const g = n >= 1, l = this.obs.get(id); if (!l) continue; for (const o of l) o.visible = !g; for (const o of this.stubs.get(id) ?? []) o.visible = g; }
    if (this.vault) { this.vault.parts.tuer.rotation.y = -ease(v.vaultOpen) * 2.05; const bulge = v.phase === 'flow' && v.vaultOpen < 1 ? 1 + Math.sin(t * 60) * 0.02 : 1; this.vault.parts.tuer.scale.set(bulge, bulge, v.phase === 'prep' ? 1 + Math.max(0, Math.sin(t * 1.7)) ** 6 * 0.25 : 1); }
    if (this.vault2) this.vault2.parts.tuer.rotation.y = -ease(v.vault2Open) * 2.05;
    if (this.lever) this.lever.parts.arm.rotation.x = THREE.MathUtils.damp(this.lever.parts.arm.rotation.x, v.phase === 'prep' ? -0.55 : 0.6, 9, dt); if (this.divert) this.divert.parts.arm.rotation.y = THREE.MathUtils.damp(this.divert.parts.arm.rotation.y, v.route === 'A' ? 0.65 : Math.PI - 0.5, 9, dt);
    const mill = v.upgrades.includes('mill'); if (this.wheel) this.wheel.rotation.x -= mill ? dt * 0.62 : 0; if (this.water) { this.water.visible = mill; this.water.position.y = Math.sin(t * 1.3) * 0.02; }
    if (this.bridge) { this.bridgeK = THREE.MathUtils.damp(this.bridgeK, mill ? 1 : 0, 2, dt); this.setBridge(this.bridgeK > 0.995 ? 1 : this.bridgeK); }
    if (this.mascot) { const d = this.mascot.position.distanceTo(truck), k = clamp(1 - d / 16, 0, 1) * clamp(wind / 8, 0, 1); this.mascot.userData.spin = ((this.mascot.userData.spin as number) ?? 0) * (1 - dt * 0.6) + k * dt * 26; const m = this.mascot; m.parts.arme.rotation.y += (m.userData.spin as number) * dt; m.rotation.z = Math.sin(t * 1.6) * 0.05 + Math.sin(t * 11) * 0.02 * clamp(m.userData.spin as number, 0, 6); m.scale.y = m.scale.x * (1 + Math.sin(t * 2.2) * 0.02); }
    if (this.crow) { const d = this.crow.position.distanceTo(truck), h = this.crow.parts.hut; if (d < 9 && !this.crowHat.done) { this.crowHat = { t: 0, done: true }; } if (this.crowHat.t >= 0) { this.crowHat.t += dt; const k = this.crowHat.t; h.position.y = Math.max(0.1, 2.42 + 5 * k - 5.2 * k * k); h.position.x = -k * 1.7; if (h.position.y > 0.11) h.rotation.z = k * 6; else if (k > 1) this.crowHat.t = -1; } }
    this.flags.forEach((f, i) => { f.rotation.y = Math.sin(t * 2 + i) * 0.3; f.scale.x = 1 + Math.sin(t * 7 + i) * 0.06; }); if (this.sign) this.sign.rotation.y = v.sign; for (const b of this.blocks.children) b.visible = v.phase === 'drive' || v.phase === 'end' ? v.block > 0 || b.visible : false; this.flying(dt); for (const i of v.down) if (this.cones[i] && !this.cones[i].userData.off) { const o = this.cones[i]; o.userData.off = true; o.rotation.x = Math.PI / 2; o.position.y += 0.16; }
    this.grass?.update(cam); U.uTime.value = t;
  }
  /** Ferne Dinge bekommen die grobe Fassung. Gewechselt wird erst dort, wo ein Rasterfeld nur noch wenige Bildpunkte misst. */
  private far(o: THREE.Object3D, size = 1) {
    o.updateMatrixWorld(true); o.traverse((x) => { const m = x as THREE.Mesh; if (!m.isMesh || !m.geometry.index || m.geometry.index.count < 900) return; const im = m as THREE.InstancedMesh, s = (im.isInstancedMesh ? im.boundingSphere! : m.geometry.boundingSphere!).clone(); if (!im.isInstancedMesh) s.applyMatrix4(m.matrixWorld); const f = coarse(m.geometry); if (f.geo !== m.geometry) this.lods.push({ m, near: m.geometry, far: f.geo, s, on: false, d: Math.max(16, Math.min(150, f.cell * size * this.lodD)) }); });
  }
  private lods: { m: THREE.Mesh; near: THREE.BufferGeometry; far: THREE.BufferGeometry; s: THREE.Sphere; on: boolean; d: number }[] = []; private lodI = 0;
  private lod(c: THREE.Vector3) { const n = this.lods.length, per = Math.min(n, this.lodI ? Math.ceil(n / 10) : n); for (let i = 0; i < per; i++) { const l = this.lods[this.lodI++ % n], d = l.s.distanceToPoint(c), on = l.on ? d > l.d - 4 : d > l.d; if (on !== l.on) { l.on = on; l.m.geometry = on ? l.far : l.near; } } for (const s of this.small) { const d = s.boundingSphere!.distanceToPoint(c); s.visible = d < (s.visible ? this.smallD + 6 : this.smallD); } }
  private lodD = 95; private small: THREE.InstancedMesh[] = []; private smallD = 150;
  dispose() { this.root.removeFromParent(); this.root.traverse((o) => { if (o instanceof THREE.InstancedMesh) o.dispose(); }); }
}
const ease = (t: number) => { t = clamp(t, 0, 1); return t * t * (3 - 2 * t) + Math.sin(t * Math.PI) * 0.06; };

/** Grasbüschel in Kacheln um die Kamera: nah dicht, fern wenige grössere */
class Grass {
  root = new THREE.Group(); tiles = new Map<string, { near: THREE.InstancedMesh[]; far: THREE.InstancedMesh[] }>(); tuft: THREE.BufferGeometry; big: THREE.BufferGeometry; flo: THREE.BufferGeometry; T = 12; R: number; N: number; dens: number;
  constructor(readonly g: Ground, q: number) {
    this.R = q > 1 ? 58 : 40; this.N = q > 1 ? 30 : 20; this.dens = q > 1 ? 4.2 : 3.1; const rnd = new Rng(12);
    const make = (blades: number, hs: number, spread: number, seg: number) => {
      const P: number[] = [], N: number[] = [], A: number[] = [], I: number[] = [];
      for (let i = 0; i < blades; i++) { const a = i * 2.4 + rnd.range(-0.3, 0.3), r = rnd.range(0, spread), h = rnd.range(0.55, 1) * hs, b = rnd.range(0.25, 0.6) * h, w = 0.03 * (1 + hs), cx = Math.cos(a) * r, cz = Math.sin(a) * r, k = P.length / 3; for (let j = 0; j < seg; j++) { const f = j / seg, ww = w * (1 - f * 0.5), ox = cx + Math.cos(a) * b * f * f, oz = cz + Math.sin(a) * b * f * f; for (const s of [-1, 1]) { P.push(ox - Math.sin(a) * ww * s, h * f, oz + Math.cos(a) * ww * s); N.push(Math.cos(a) * 0.28, 0.93, Math.sin(a) * 0.28); A.push(Math.round(255 * (0.62 + f * 0.38)), MAT.grass); } } P.push(cx + Math.cos(a) * b, h, cz + Math.sin(a) * b); N.push(0, 1, 0); A.push(255, MAT.grass); for (let j = 0; j < seg - 1; j++) I.push(k + j * 2, k + j * 2 + 1, k + j * 2 + 2, k + j * 2 + 2, k + j * 2 + 1, k + j * 2 + 3); I.push(k + seg * 2 - 2, k + seg * 2 - 1, k + seg * 2); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(N), 3)); g.setAttribute('am', new THREE.BufferAttribute(new Uint8Array(A), 2)); g.setIndex(I); g.computeBoundingSphere(); return g;
    };
    this.tuft = make(7, 0.27, 0.19, 2); this.big = make(10, 0.40, 0.28, 2);
    this.flo = merge([{ g: paint(new THREE.SphereGeometry(0.05, 7, 5), 'flower'), m: mat4([0, 0.27, 0], Q(), V(1, 0.7, 1)) }, rod(V(0, 0, 0), V(0, 0.26, 0), 0.008, 'leaf3', 4)]);
  }
  private inst(g: THREE.BufferGeometry, l: THREE.Matrix4[]) { if (!l.length) return []; const im = new THREE.InstancedMesh(g, uber({ sway: true, vary: true, double: true }), l.length); l.forEach((m, q) => im.setMatrixAt(q, m)); im.receiveShadow = true; im.computeBoundingSphere(); this.root.add(im); return [im]; }
  private build(i: number, j: number) {
    const T = this.T, rnd = new Rng(((i * 73856093) ^ (j * 19349663)) >>> 0), n = Math.round(T * T * this.dens), a: THREE.Matrix4[] = [], b: THREE.Matrix4[] = [], f: THREE.Matrix4[] = [];
    for (let k = 0; k < n; k++) {
      const x = (i + rnd.next()) * T, z = (j + rnd.next()) * T, s = this.g.at(x, z), r = rnd.next(), c = noise2(x * 0.16, z * 0.16) * 0.7 + noise2(x * 0.5, z * 0.5) * 0.3; if (s.g < 0.2 + r * 0.5 || c < -0.55 + r * 0.25) continue; // lichte Stellen
      if (this.g.m.id === 'home' && Math.abs(x) < 3.3 && Math.abs(z + 13) < 2.7) continue; // im Tresor wächst nichts
      if (r > 0.975 && c > 0) { f.push(mat4([x, s.y - 0.02, z], Q(0, r * 50, 0), rnd.range(0.8, 1.5))); continue; } const y = Q(rnd.range(-0.12, 0.12), rnd.range(0, 6.28), rnd.range(-0.12, 0.12)), sc = rnd.range(0.7, 1.25) * (1 + c * 0.55);
      if (k % 6 === 0) b.push(mat4([x, s.y - 0.03, z], y, sc * 1.1)); else a.push(mat4([x, s.y - 0.03, z], y, sc));
    }
    return { near: this.inst(this.tuft, a), far: [...this.inst(this.big, b), ...this.inst(this.flo, f)] };
  }
  update(c: THREE.Vector3, all = false) {
    const T = this.T, ci = Math.floor(c.x / T), cj = Math.floor(c.z / T), n = Math.ceil(this.R / T); let budget = all || !this.tiles.size ? 999 : 2;
    for (let r = 0; r <= n; r++) for (let i = -r; i <= r; i++) for (let j = -r; j <= r; j++) { if (Math.max(Math.abs(i), Math.abs(j)) !== r || budget <= 0) continue; const k = `${ci + i}|${cj + j}`; if (this.tiles.has(k) || Math.hypot(i, j) * T > this.R) continue; this.tiles.set(k, this.build(ci + i, cj + j)); budget--; }
    for (const [k, l] of this.tiles) { const [a, b] = k.split('|').map(Number), d = Math.hypot((a + 0.5) * T - c.x, (b + 0.5) * T - c.z); for (const m of l.near) m.visible = d < this.N + T * 0.5; if (d > this.R + 24) { for (const m of [...l.near, ...l.far]) { m.removeFromParent(); m.dispose(); } this.tiles.delete(k); } }
  }
}
