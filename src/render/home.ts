import * as THREE from 'three';
import { clamp, smooth } from '../core/math';
import type { MapDef } from '../sim/maps/types';
import type { Result, View } from '../sim/types';
import type { Land } from './land';
import { mat4, plank } from './land';
import { coinMesh } from './coins';
import { make, merge, type Inst } from './models';
import type { Stage } from './stage';
import { Beaver, type Emote } from './beaver';
import { uber } from './uber';

export type SceneKind = 'ankunft' | 'perfekt' | 'dollar' | null;
export interface HomeInfo { balance: number; earned: number; statue: boolean; smallest: number; van: boolean; vehicle: string; mill: boolean; clean: number }
/** Glas: Rand deckt, Mitte bleibt offen, damit man die letzte Münze liegen sieht */
const pane = () => new THREE.ShaderMaterial({ transparent: true, depthWrite: false, side: THREE.DoubleSide, vertexShader: 'varying vec3 vN, vV; void main() { vec4 m = modelViewMatrix * vec4(position, 1.); vN = normalMatrix * normal; vV = -m.xyz; gl_Position = projectionMatrix * m; }',
  fragmentShader: `varying vec3 vN, vV; void main() { vec3 n = normalize(vN), v = normalize(vV); if (!gl_FrontFacing) n = -n; float r = pow(1. - abs(dot(n, v)), 1.8), s = smoothstep(.955, .985, dot(n, normalize(vec3(-.5, .35, .8)))); gl_FragColor = vec4(mix(vec3(.42, .68, .74), vec3(.93, 1., 1.), r * .6 + s), clamp(.13 + r * .72 + s * .75, 0., .94));
#include <tonemapping_fragment>
#include <colorspace_fragment>
}` });
/** Wer wann wie reagiert: Sekunde, Biber, Geste */
const CUES: Record<Exclude<SceneKind, null>, [number, 0 | 1, Emote][]> = {
  ankunft: [[0.5, 1, 'clap'], [1.2, 0, 'salute'], [2.6, 1, 'clap'], [4.2, 0, 'gloves']],
  perfekt: [[0.2, 0, 'gloves'], [0.3, 1, 'nervous'], [2.52, 0, 'cheer'], [2.6, 1, 'clap'], [3.55, 0, 'shock'], [3.62, 1, 'shock'], [4.9, 0, 'shrug']],
  dollar: [[0.3, 1, 'clap'], [2.0, 1, 'salute'], [2.9, 1, 'shock'], [4.4, 1, 'shrug']],
};
/** Das Ersparte: ordentlich gestapelte Münzsäulen, die von der Mitte nach aussen wachsen. Jede siebzehnte Münze liegt schief. */
class Savings {
  root = new THREE.Group(); private mesh = coinMesh('muenze_mittel', 240); private slot: { x: number; y: number; z: number; q: THREE.Quaternion }[] = []; private key = -1;
  constructor() {
    const S = 1.35, W = 0.335 * S, H = 0.106 * S, l: { x: number; y: number; z: number; k: number }[] = []; for (let i = -5; i <= 5; i++) for (let j = -4; j <= 4; j++) { const x = (i + (j & 1) * 0.5) * W * 1.03, z = j * W * 0.9, d = Math.hypot(x, z * 1.2); if (d < 2) for (let y = 0; y < 14; y++) l.push({ x: x + Math.sin(i * 5.1 + j * 3.7 + y * 2.3) * 0.02, y: (y + 0.5) * H, z: z + Math.cos(i * 2.7 + j * 6.1 + y * 1.9) * 0.02, k: d + y * H * 1.15 + ((i * 7 + j * 13) % 5) * 0.05 }); }
    l.sort((a, b) => a.k - b.k); this.slot = l.slice(0, 240).map((p, i) => ({ ...p, q: new THREE.Quaternion().setFromEuler(new THREE.Euler(i % 17 ? 0 : 0.22, i * 2.4, i % 17 ? 0 : 0.16)) })); this.root.add(this.mesh);
  }
  /** n Münzen liegen, goal kommen noch: die obersten fallen gerade */
  show(n: number, goal: number) {
    n = Math.min(n, this.slot.length); const k = Math.round(n * 4); if (k === this.key) return; this.key = k; const a = this.mesh.geometry.getAttribute('inst') as THREE.InstancedBufferAttribute, c = Math.ceil(n), s = new THREE.Vector3(1.35, 1.35, 1.35), p = new THREE.Vector3(), m = new THREE.Matrix4();
    for (let i = 0; i < c; i++) { const o = this.slot[i], up = Math.max(0, i - n + 9) / 9; p.set(o.x, o.y + (n < Math.min(goal, this.slot.length) - 0.5 ? up * up * 1.1 : 0), o.z); this.mesh.setMatrixAt(i, m.compose(p, o.q, s)); a.setX(i, 0.62 + 0.38 * Math.min(1, o.y / 0.5 + 0.2)); }
    this.mesh.count = c; this.root.visible = c > 0; this.mesh.instanceMatrix.needsUpdate = a.needsUpdate = true;
  }
}
/** Versteck: Gebäude, Stationen und Szenen nach dem Überfall. Jede Szene ist mit einer Taste überspringbar. */
export class HomeScene {
  root = new THREE.Group(); safe: Inst; haus: Inst; bau: Inst; statue: Inst; pile = new Savings(); parked: THREE.Group | null = null; board: Inst; glas: Inst; urk: Inst; coin: Inst; lift: Inst; bahre: Inst; zettel = new THREE.Group(); rolle: THREE.Mesh; who: Beaver[] = []; at = 0; info: HomeInfo | null = null; kind: SceneKind = null; t = 0; doorK = 0; clang = false; landed = false; solo = true; fill = 0; sound: ((k: string) => void) | null = null;
  constructor(readonly m: MapDef, readonly land: Land) {
    const put = (n: string, x: number, z: number, yaw = 0, s = 1, up = 0) => { const g = make(n, { fine: true }); g.position.set(x, m.height(x, z) + up, z); g.rotation.y = yaw; g.scale.setScalar(s); this.root.add(g); return g; };
    this.safe = put('grosstresor', 0, -13); this.haus = put('schiefhaus', -13, -13, 0.12); this.bau = put('biberbau', -13, -14, 0.2, 1.05, -0.1); this.board = put('kartenbrett', -6.2, -7.2, 0.18, 1.05); this.statue = put('statue', -20.5, -3.4, 0.8, 1.25); this.pile.root.position.set(0, m.height(0, -13.4) + 0.19, -13.4); this.root.add(this.pile.root);
    this.glas = put('glas', 1.6, -7.8, 0, 1.15, 0.72); this.coin = put('muenze_fein', 1.6, -7.8, 0, 1.6); this.urk = put('urkunde', 3.05, -10.6, 0, 1.2, 3.1); this.lift = put('stapler', 9, -6, Math.PI / 2, 1.1); this.bahre = put('trage', 9, -6, 0, 1.1);
    const stand = new THREE.Mesh(merge([{ g: plank(0.9, 0.12, 0.7, 'plank'), m: mat4([0, 0.66, 0]) }, { g: plank(0.12, 0.66, 0.5, 'rail'), m: mat4([-0.3, 0.33, 0]) }, { g: plank(0.12, 0.66, 0.5, 'rail'), m: mat4([0.3, 0.33, 0]) }]), uber({ fine: true })); stand.castShadow = stand.receiveShadow = true; stand.position.set(1.6, m.height(1.6, -7.8), -7.8); this.root.add(stand);
    for (const p of Object.values(this.glas.parts)) p.traverse((o) => { const q = o as THREE.Mesh; if (q.isMesh) { q.material = pane(); q.castShadow = false; q.renderOrder = 2; } });
    // Quittung über einen Dollar: 4,4 m lang, Zeile für Zeile bedruckt
    const lines: { g: THREE.BufferGeometry; m: THREE.Matrix4 }[] = [{ g: plank(0.62, 0.02, 4.4, 'paper', 1, 0.3), m: mat4([0, 0, 2.2]) }]; for (let k = 0; k < 17; k++) { const w = 0.2 + ((k * 7) % 5) * 0.05; lines.push({ g: plank(w, 0.012, 0.045, 'ink', 1, 0.3), m: mat4([-0.23 + w / 2, 0.014, 0.25 + k * 0.24]) }, { g: plank(0.09, 0.012, 0.045, 'ink', 1, 0.3), m: mat4([0.2, 0.014, 0.25 + k * 0.24]) }); }
    const strip = new THREE.Mesh(merge(lines), uber({ fine: true })); strip.receiveShadow = true; this.rolle = new THREE.Mesh(plank(0.62, 0.17, 0.17, 'paper', 1, 0.9), uber({ fine: true })); this.rolle.castShadow = true; this.zettel.add(strip); this.root.add(this.zettel, this.rolle); this.rolle.visible = false;
    for (const o of [this.bau, this.statue, this.pile.root, this.coin, this.lift, this.bahre, this.zettel]) o.visible = false; this.urk.visible = false;
  }
  set(i: HomeInfo) {
    this.info = i; this.haus.visible = !i.statue; this.bau.visible = this.statue.visible = i.statue; this.fill = i.balance <= 0 ? 0 : Math.max(1, i.balance / 300);
    if (this.parked) this.root.remove(this.parked); this.parked = null; if (i.van) { const n = i.vehicle === 'van' ? 'pickup' : 'van', g = make(n, { fine: true }); for (const k of ['gurt1', 'gurt2', 'bordwand']) if (g.parts[k]) g.parts[k].visible = false; const r = n === 'van' ? 'rad_van' : 'rad', wx = n === 'van' ? 1.05 : 1.15, wz = n === 'van' ? 1.55 : 1.95, wy = n === 'van' ? 0.48 : 0.52; for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const w = make(r); w.position.set(sx * wx, wy, sz * wz); w.rotation.y = sx > 0 ? 0 : Math.PI; g.add(w); } g.position.set(20, this.m.height(20, -2.5), -2.5); g.rotation.y = 0.5; this.root.add(g); this.parked = g; }
  }
  play(k: SceneKind, solo = true, tempers: number[] = [0]) {
    this.kind = k; this.t = 0; this.solo = solo; this.clang = this.landed = false; this.at = 0; for (const b of this.who) this.root.remove(b.root); this.who = [];
    if (k) { const a = tempers[0] ?? 0, c = tempers[1] ?? (a === 1 ? 3 : 1); this.who = [a, c].map((x) => { const b = new Beaver(x); this.root.add(b.root); return b; }); }
  }
  private actors(k: Exclude<SceneKind, null>, dt: number, car: Inst, dx: number) {
    const [A, B] = this.who; if (!A || !B) return; for (const [s, n, e] of CUES[k]) if (this.at <= s && this.t > s && this.t < s + 1.5) this.who[n].play(e, true); this.at = this.t;
    const P = (x: number, z: number) => new THREE.Vector3(x, this.m.height(x, z), z), face = (p: THREE.Vector3, q: THREE.Vector3) => Math.atan2(-(q.x - p.x), -(q.z - p.z)), still = new THREE.Vector3(), stand = (b: Beaver, p: THREE.Vector3, look: THREE.Vector3, turn = look) => b.update({ p, yaw: face(p, turn), v: still, mode: 'foot', ground: true, dt, look });
    if (k === 'dollar') {
      const v = new THREE.Vector3(dx, 0, 0), g = car.position.clone();
      if (this.solo) { car.updateMatrixWorld(true); A.update({ p: car.localToWorld(new THREE.Vector3(0, 0.98, 0.1)), q: car.getWorldQuaternion(new THREE.Quaternion()), yaw: Math.PI / 2, v, mode: 'drive', ground: true, dt, gx: 0, gz: 0, steer: Math.sin(this.t * 5) * 0.3 }); stand(B, P(-0.95, -7.9), this.t < 2.7 ? this.coin.position : this.zettel.position, new THREE.Vector3(1.6, 0, -4.6)); }
      else { A.update({ p: P(g.x - 1.75, g.z), yaw: Math.PI / 2, v, mode: 'foot', ground: true, dt }); B.update({ p: P(g.x + 1.75, g.z), yaw: Math.PI / 2, v, mode: 'foot', ground: true, dt, look: this.coin.position }); }
    } else if (k === 'perfekt') { const l = this.t < 2.75 ? this.coin.position : this.urk.position; stand(A, P(0.3, -7.9), l, new THREE.Vector3(1.9, 0, -6.2)); stand(B, P(-1.35, -8.3), l, new THREE.Vector3(1.2, 0, -6.4)); }
    else { const l = new THREE.Vector3(0, 0.6, -13); stand(A, P(0.45, -8.6), l, new THREE.Vector3(-0.6, 0, -10.5)); stand(B, P(-1.4, -8.9), l, new THREE.Vector3(0.2, 0, -10.5)); }
  }
  private lx = 11;
  skip() { if (this.kind) this.t = Math.max(this.t, 6); }
  static kindOf(r: Result): SceneKind { return r.kind !== 'paid' ? null : r.paid === 1 ? 'dollar' : r.clean ? 'perfekt' : 'ankunft'; }
  update(_v: View, dt: number, t: number, s: Stage) {
    this.t += dt; const k = this.kind, i = this.info, open = k ? smooth(0.4, 1.2, this.t) : i && i.balance > 0 ? 0.55 : 0.12; this.doorK += (open - this.doorK) * Math.min(1, dt * 5); this.safe.parts.tuer.rotation.y = -this.doorK * 2.0;
    const grow = k ? smooth(0.7, 1.5, this.t) : 1, f = this.fill * grow; this.pile.show(f, this.fill);
    const y0 = this.m.height(1.6, -7.8) + 0.72; this.glas.visible = !!i && i.earned > 0;
    // perfekte Flucht: letzte Münze ins Glas, danach fällt die Urkunde
    const pf = k === 'perfekt'; if (pf) { const u = clamp((this.t - 1.6) / 0.9, 0, 1); this.coin.visible = this.t > 1.6; this.coin.position.set(1.6, u < 1 ? y0 + 2.4 * (1 - u * u) + 0.2 : y0 + 0.12, -7.8); this.coin.rotation.set(u < 1 ? t * 9 : Math.PI / 2, 0, 0); if (u >= 1 && !this.clang) { this.clang = true; this.sound?.('glas'); } const q = clamp((this.t - 3.1) / 0.42, 0, 1), y = this.m.height(3.05, -10.6); this.urk.visible = this.t > 0.4; const sw = this.t < 3.1 ? Math.sin(this.t * 9) * 0.03 + (this.t > 2.6 ? 0.25 : 0) : 0; this.urk.rotation.set(-q * 1.35, 0, sw + q * 0.35); this.urk.position.set(3.05 + q * 0.3, y + 3.1 - (3.1 - 0.12) * q * q, -10.55 + q * 0.9); if (q >= 1 && !this.landed) { this.landed = true; this.sound?.('urkunde'); s.fx.dust([this.urk.position.x, this.urk.position.y, this.urk.position.z], 6, 0.5); } } else { this.urk.visible = !!i && i.earned > 0 && !k; this.urk.position.set(3.05, this.m.height(3.05, -10.6) + 3.1, -10.6); this.urk.rotation.set(0, 0, 0.14); if (k !== 'dollar') { this.coin.visible = !!i && i.clean > 0; this.coin.position.set(1.6, y0 + 0.12, -7.8); this.coin.rotation.set(Math.PI / 2, 0, 0.4); } }
    // genau ein Dollar: viel zu grosses Transportmittel, Quittung bis zur Tür
    const dl = k === 'dollar', car = this.solo ? this.lift : this.bahre; this.lift.visible = dl && this.solo; this.bahre.visible = dl && !this.solo; this.zettel.visible = this.rolle.visible = dl && this.t > 2.6; let dx = 0; if (dl) { const u = smooth(0.2, 2.4, this.t), x = 11 - u * (this.solo ? 9.2 : 10.3), z = -6.4, y = this.m.height(x, z); car.position.set(x, y + (this.solo ? 0 : 0.12) + Math.abs(Math.sin(this.t * 7)) * 0.03 * (1 - u), z); dx = dt > 0 && u < 1 && u > 0 ? (x - this.lx) / dt : 0; this.lx = x; car.rotation.y = Math.PI / 2; this.coin.visible = true; this.coin.position.set(x - (this.solo ? 1.3 : 0), y + (this.solo ? 0.24 : 0.72), z); this.coin.rotation.set(Math.PI / 2, 0, 0); const r = smooth(2.6, 4.2, this.t); const zx = 1.0, zz = -5.5, zy = this.m.height(-0.6, -4.6) + 0.05, w = -1.3; this.zettel.position.set(zx, zy, zz); this.zettel.rotation.y = w; this.zettel.scale.set(1, 1, Math.max(0.02, r)); this.rolle.position.set(zx + Math.sin(w) * 4.4 * r, zy + 0.09, zz + Math.cos(w) * 4.4 * r); this.rolle.rotation.set(r * 26, w, 0, 'YXZ'); }
    if (k) this.actors(k, dt, car, dx);
  }
}
