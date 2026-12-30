import * as THREE from 'three';
import { clamp, lerp, smooth } from '../core/math';
import type { Tool } from '../sim/types';
import AUGEN from './augen.json';
import bonesRaw from './bones.json';
import { MODELS, make, type Inst } from './models';
import { MAT, paint, uber } from './uber';

/** Elternteil, Lage, bei der Hand dazu ihre Ruhedrehung: x vom Unterarm weg, y zum Daumen, z zum Handrücken */
const BONES = bonesRaw as unknown as Record<string, [string, number, number, number, number?, number?, number?, number?]>, NAMES = Object.keys(BONES);
export type BeaverMode = 'foot' | 'surf' | 'slide' | 'drive' | 'ride' | 'hang';
export interface BeaverState { stow?: boolean;
  p: THREE.Vector3; q?: THREE.Quaternion; yaw: number; v: THREE.Vector3; mode: BeaverMode; ground: boolean; dt: number;
  tool?: Tool; board?: boolean; use?: number; gnaw?: boolean; kelle?: boolean; seal?: boolean; look?: THREE.Vector3 | null; mood?: number;
  /** Fahrt: Querkraft und Längskraft in g, Lenkung */
  gx?: number; gz?: number; steer?: number; rev?: boolean; suck?: number; aim?: number; brace?: number; horn?: boolean; wide?: boolean; plan?: number; side?: -1 | 1; mark?: number;
}
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), X = V(1), Y = V(0, 1), Z = V(0, 0, 1);
const t0 = V(), t1 = V(), t2 = V(), t3 = V(), q0 = new THREE.Quaternion(), q1 = new THREE.Quaternion(), e0 = new THREE.Euler(), MM = new THREE.Matrix4();
const FUR = [[], ['fur', 'furl'], ['fur', 'furl'], ['fur', 'furl']];
const geos: THREE.BufferGeometry[] = [], SCHATTEN = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), AUGE = new THREE.Vector3();
/** Fellfarbe des Temperaments in seine Skulptur eintragen. temper + 4: Fernfassung, auch für den Schatten */
function geoFor(k: number) {
  if (geos[k]) return geos[k]; const temper = k % 4;
  const g = MODELS[`biber${temper}${k > 3 ? '_fern' : ''}`][0].geo.clone(), a = (g.getAttribute('am') as THREE.BufferAttribute).clone(), m = new Map<number, number>();
  for (const n of FUR[temper]) m.set(MAT[n], MAT[n + temper]);
  for (let i = 0; i < a.count; i++) { const r = m.get(a.getY(i)); if (r !== undefined) a.setY(i, r); }
  g.setAttribute('am', a); return (geos[k] = g);
}
class Spring { x = 0; v = 0; constructor(public k: number, public c: number) {} step(to: number, dt: number) { this.v += ((to - this.x) * this.k - this.v * this.c) * dt; this.x += this.v * dt; return this.x; } }
export type Emote = 'stamp' | 'crumple' | 'gloves' | 'clap' | 'nervous' | 'calm' | 'plug' | 'nose' | 'cheer' | 'shock' | 'hop' | 'mirror' | 'beep' | 'shrug' | 'salute' | 'spin' | 'hit' | 'flip' | 'sip' | 'tape' | 'inspect' | 'buckle' | 'haken';
const DUR: Record<Emote, number> = { stamp: 1.5, crumple: 1.6, gloves: 1.5, clap: 1.6, nervous: 1.8, calm: 1.4, plug: 1.6, nose: 1.5, cheer: 2.4, shock: 1.0, hop: 0.7, mirror: 1.7, beep: 2.2, shrug: 1.2, salute: 1.1, spin: 1.0, hit: 0.7, flip: 1.1, sip: 2.2, tape: 2.0, inspect: 2.6, buckle: 1.9, haken: 4.2 };
/** Statur und Gang je Temperament: Breite, Höhe, Kopf, Hüpfen, Wanken, Rückenlage, Schrittfolge */
const BUILD = [{ w: 0.93, h: 1.09, head: 0.96, bob: 0.6, sway: 0.65, back: 0.08, step: 1.05 }, { w: 1.06, h: 0.93, head: 1.07, bob: 1.8, sway: 1.1, back: 0, step: 1.12 }, { w: 1.12, h: 0.97, head: 1.0, bob: 0.75, sway: 1.7, back: 0.03, step: 0.86 }, { w: 0.98, h: 0.98, head: 1.04, bob: 1.1, sway: 0.95, back: -0.13, step: 1.0 }];
const IDLE: Emote[] = ['gloves', 'clap', 'sip', 'tape'];
/** Mitte der Faust im Raum des Handknochens: durch diesen Punkt läuft jeder Stiel, längs der Achse y */
const PALM = { L: V(-0.106, 0, -0.024), R: V(0.106, 0, -0.024) };
/** Gegenstände (aim) sind um diesen Punkt ausgerichtet. Er kommt in die Faust zu liegen, wie auch immer die Hand steht */
const HALT = { L: V(-0.076, -0.05, -0.015), R: V(0.076, -0.05, -0.015) };
/** Armrichtung, von der aus Gegenstände ohne eigene Stielachse in der Hand liegen: Arm waagrecht zur Seite */
const SEITLICH = { L: V(-0.2408, -0.0057, -0.06).normalize(), R: V(0.2408, -0.0057, -0.06).normalize() };
/** Finger im Ruhestand: Prokurist halb gerundet, Klatscher gespreizt, Gleichmut lose, Pfropf klamm */
const FINGER = [0.34, 0.06, 0.48, 0.62];
type Held = 'back' | 'hand' | 'board' | 'away';
/** Ein grosses Werkzeug hat immer einen Platz: Schlaufe am Rücken, Hand, unter den Füssen oder am Fahrzeug. Dazwischen wandert es in einem Bogen. */
interface Tooling { o: THREE.Object3D; at: Held; t: number; p0: THREE.Vector3; q0: THREE.Quaternion; s0: number; p: THREE.Vector3; q: THREE.Quaternion; s: number; back: THREE.Vector3; backQ: THREE.Quaternion; mid: number }
const SWAP = 0.2;

/** Biber: eine Haut, 31 Knochen bis in Finger und Daumen. Schwanz, Backen, Zähne und Helm laufen als Federn nach. */
export class Beaver {
  root = new THREE.Group(); b: Record<string, THREE.Bone> = {}; mesh: THREE.SkinnedMesh; rest: Record<string, THREE.Vector3> = {}; restQ: Record<string, THREE.Quaternion> = {}; faust = { L: 0, R: 0 }; halt = { L: new THREE.Group(), R: new THREE.Group() };
  items: Record<string, THREE.Object3D> = {};
  ph = 0; t = Math.random() * 9; blink = 2; tip = V(); tipV = V(); hv = V(); hp = V(); first = true; vy = 0;
  sq = new Spring(260, 13); lean = new Spring(90, 13); roll = new Spring(90, 11); teethX = new Spring(210, 5.5); cheek = new Spring(260, 7); helm = new Spring(150, 7); spin = 0; yaw = 0; idle = 0; swat = 0; fly = 0;
  big: Record<string, Tooling> = {}; sm = { x: 0, z: 0, y: 0, L: V(), R: V() }; prev: Record<string, THREE.Quaternion> = {}; dig = 9; useWas = 0; fid = 3 + Math.random() * 3; soil: THREE.Mesh | null = null;
  emo: { n: Emote; t: number } | null = null; pop = 0; planY = 0; handGoal = { L: V(), R: V() }; flap = 0;
  constructor(public temper = 0, shadow = true) {
    const bones = NAMES.map((n) => { const b = new THREE.Bone(); b.name = n; this.b[n] = b; return b; });
    for (const n of NAMES) {
      const [up, x, y, z, qx = 0, qy = 0, qz = 0, qw = 1] = BONES[n], a = AUGEN[temper], p = /^(pup|lid)/.test(n) ? V(Math.sign(x) * a[0], a[1], a[2]) : V(x, y, z), q = new THREE.Quaternion(qx, qy, qz, qw); this.rest[n] = p.clone(); this.restQ[n] = q.clone();
      if (up) { const inv = this.restQ[up].clone().invert(); p.sub(this.rest[up]).applyQuaternion(inv); q.premultiply(inv); this.b[up].add(this.b[n]); } this.b[n].position.copy(p); this.b[n].quaternion.copy(q);
    }
    this.mesh = new THREE.SkinnedMesh(geoFor(temper), uber({ fine: true, fell: true })); this.mesh.add(this.b.hips); this.mesh.bind(new THREE.Skeleton(bones));
    const nah = geoFor(temper), weit = geoFor(temper + 4); this.mesh.onBeforeRender = (_r, _s, cam) => { this.mesh.geometry = AUGE.setFromMatrixPosition(cam.matrixWorld).distanceToSquared(this.root.position) < 64 ? nah : weit; };
    if (shadow) { const s = new THREE.SkinnedMesh(weit, SCHATTEN); s.bind(this.mesh.skeleton, this.mesh.bindMatrix); s.castShadow = true; s.frustumCulled = false; this.mesh.add(s); }
    this.mesh.receiveShadow = shadow; this.mesh.frustumCulled = false; this.root.add(this.mesh); this.root.rotation.order = 'YXZ';
    for (const [n, x, lean, z, mid] of [['schaufel', 0.0, -0.62, 0.335, 0.02], ['kelle', 0.0, 0.74, 0.395, 0.13]] as const) { const o = make(n); this.root.add(o); this.big[n] = { o, at: 'back', t: 9, p0: V(), q0: new THREE.Quaternion(), s0: 1, p: V(), q: new THREE.Quaternion(), s: 1, back: V(x, 0.10 + (n === 'kelle' ? [0.06, 0, -0.08, 0][temper] : 0), z), backQ: new THREE.Quaternion().setFromAxisAngle(Z, lean * (n === 'kelle' ? [0.95, -1, 1.5, -1.2][temper] : temper % 2 ? -1 : 1)), mid }; }
    this.belt(); this.b.handL.add(this.halt.L); this.b.handR.add(this.halt.R);
    { const o = make('erde'); o.visible = false; this.big.schaufel.o.add(o); o.position.set(0, 0.7, 0.03); this.soil = o as unknown as THREE.Mesh; }
    for (const [n, bone] of ([['krawatte', 'spine'], ['gehoer', 'head'], ['becher', 'hips'], ['rolle', 'hips']] as const).filter((_, i) => i === temper)) { const o = make(n); this.b[bone].add(o); const R = this.rest[bone]; o.position.set(-R.x, -R.y, -R.z); }
    if (temper === 0) { const o = make('bleistift'); this.b.head.add(o); o.position.copy(this.rest.head).negate(); }
    this.item('klemmbrett', 'handL'); this.item('plan', 'handL'); this.item('stempel', 'handR'); this.item('tasse', 'handR'); this.item('sauger', 'handR'); this.item('sauger_breit', 'handR'); this.item('pfeil', 'handR');
  }
  /** Sicherheitsgurt mit viel zu grosser Schnalle: vom Bügel über die Schulter, quer über die Weste */
  private strap: { up: THREE.Mesh; across: THREE.Mesh; lock: THREE.Object3D } | null = null; private clicked = 0;
  private belt() {
    if (!MODELS.schnalle) return; const c = new THREE.CatmullRomCurve3([V(-0.19, 0.29, 0.10), V(-0.195, 0.30, -0.07), V(-0.14, 0.20, -0.215), V(0.02, 0.04, -0.325), V(0.17, -0.07, -0.285), V(0.275, -0.115, -0.17), V(0.318, -0.13, 0.02)]), g = paint(new THREE.TubeGeometry(c, 26, 0.034, 6, false), 'belt');
    const across = new THREE.Mesh(g, uber()), up = new THREE.Mesh(paint(new THREE.BoxGeometry(0.105, 1, 0.03).translate(0, 0.5, 0) as unknown as THREE.BufferGeometry, 'belt'), uber()), lock = make('schnalle', { fine: true }); for (const m of [across, up]) { m.castShadow = true; m.visible = false; } lock.visible = false; this.b.spine.add(across, up, lock); this.strap = { up, across, lock };
  }
  private item(n: string, bone: string) { if (!MODELS[n]) return; const o = make(n); o.visible = false; this.items[n] = o; this.halt[bone === 'handL' ? 'L' : 'R'].add(o); }
  play(n: Emote, force = false) { if (this.emo && !force && this.emo.t < DUR[this.emo.n] * 0.6) return; this.emo = { n, t: 0 }; }
  squash(v: number) { this.sq.v -= v; }
  /** Hand an einen Punkt im Körperraum führen. Der Arm dehnt sich wie Gummi, der Unterarm nimmt die Länge auf, das Handgelenk die Drehung.
   *  tool: Lage des Gegenstands. Die Faust legt sich um dessen Achse y, und zwar aus der Richtung des Unterarms. stoff: Gegenstand ohne eigene Lage, er liegt wie am ausgestreckten Arm.
   *  faust: 1 führt die Faustmitte statt des Handgelenks an den Punkt, mit Gegenstand gilt der Punkt für dessen Halter. dreh: Handfläche um den Unterarm drehen (+ nach innen). */
  private hand(s: 'L' | 'R', goal: THREE.Vector3, o: { tool?: THREE.Quaternion; stoff?: boolean; faust?: number; dreh?: number } = {}) {
    const sp = this.b.spine, arm = this.b['arm' + s], h = this.b['hand' + s], sg = s === 'L' ? -1 : 1, ziel = sp.worldToLocal(t0.copy(goal).applyMatrix4(this.root.matrixWorld)).sub(arm.position).clone(), ruhe = V().copy(this.rest['hand' + s]).sub(this.rest['arm' + s]).normalize(), dir = V(), W = new THREE.Quaternion(), lage = new THREE.Quaternion();
    const ding = !!(o.tool || o.stoff), f = o.faust ?? (ding ? 1 : 0); let L = 0; for (let i = 0; i < (f ? 3 : 1); i++) {
      dir.copy(ziel); if (i && f) { dir.addScaledVector(t1.copy(PALM[s]).applyQuaternion(lage), -f); if (o.faust === undefined) dir.add(t1.copy(HALT[s]).applyQuaternion(W)); }
      L = clamp(dir.length(), 0.1, 0.66); dir.normalize(); arm.quaternion.setFromUnitVectors(ruhe, dir); lage.copy(arm.quaternion).multiply(this.restQ['hand' + s]);
      if (o.tool) W.copy(sp.getWorldQuaternion(q0)).invert().multiply(this.root.getWorldQuaternion(q1)).multiply(o.tool); else if (o.stoff) { q0.setFromUnitVectors(SEITLICH[s], dir); W.copy(q0).multiply(q1.set(0, 0, 0, 1).slerp(q0.clone().invert(), 0.35)); }
      if (ding) { const y = V(0, 1, 0).applyQuaternion(W), x = V().copy(dir); if (y.dot(t1.set(0, 1, 0).applyQuaternion(lage)) < 0) y.negate(); x.addScaledVector(y, -x.dot(y)); if (x.lengthSq() < 0.09) { x.set(sg, 0, 0).applyQuaternion(lage); x.addScaledVector(y, -x.dot(y)); } x.normalize().multiplyScalar(sg); lage.setFromRotationMatrix(MM.makeBasis(x, y, V().crossVectors(x, y))); }
      else if (o.dreh) lage.premultiply(q0.setFromAxisAngle(dir, sg * o.dreh));
    }
    h.position.copy(ruhe).multiplyScalar(L); this.b['fore' + s].position.copy(h.position); h.quaternion.copy(arm.quaternion).invert().multiply(lage);
    if (ding) { const H = this.halt[s]; H.quaternion.copy(lage).invert().multiply(W); H.position.copy(PALM[s]).sub(t1.copy(HALT[s]).applyQuaternion(H.quaternion)); }
  }
  /** Alle grossen Werkzeuge an ihren Platz bringen, nach den Armen, im Raum der Figur */
  private stow(dt: number, want: Record<string, Held>, toolQ: THREE.Quaternion | undefined, grip: number) {
    const inv = this.root.matrixWorld.clone().invert(), m = new THREE.Matrix4(), sc = V();
    for (const [n, g] of Object.entries(this.big)) {
      const at = want[n]; if (at !== g.at) { g.at = at; g.t = this.first ? 9 : 0; g.p0.copy(g.p); g.q0.copy(g.q); g.s0 = g.s; } g.t += dt; let s = 1;
      if (at === 'hand') { this.b.handR.updateWorldMatrix(true, false); g.q.copy(toolQ ?? q1.identity()); g.p.copy(PALM.R).applyMatrix4(this.b.handR.matrixWorld).applyMatrix4(inv).sub(t1.set(0, grip, 0).applyQuaternion(g.q)); }
      else if (at === 'board') { g.q.setFromEuler(e0.set(Math.PI / 2, 0, -Math.PI / 2, 'XYZ')).premultiply(q1.setFromAxisAngle(Z, -0.16)); g.p.set(-0.68, 0.2, 0.0); }
      else { this.b.spine.updateWorldMatrix(true, false); m.multiplyMatrices(inv, this.b.spine.matrixWorld); m.decompose(t0, q0, sc); g.q.copy(q0).multiply(g.backQ); g.p.copy(g.back).applyMatrix4(m).sub(t1.set(0, g.mid, 0).applyQuaternion(g.q)); if (at === 'away') s = 0.001; }
      const k = Math.min(1, g.t / SWAP), e = k * k * (3 - 2 * k); g.s = s; if (e < 1) { const p = t2.copy(g.p0).lerp(g.p, e); p.x += Math.sin(e * Math.PI) * 0.16; p.y += Math.sin(e * Math.PI) * 0.14; g.o.position.copy(p); g.o.quaternion.slerpQuaternions(g.q0, g.q, e); g.s = lerp(g.s0, s, e); g.p.copy(p); g.q.copy(g.o.quaternion); } else { g.o.position.copy(g.p); g.o.quaternion.copy(g.q); }
      g.o.scale.setScalar(g.s); g.o.visible = g.s > 0.02;
    }
  }
  private show(n: string, on: boolean) { const o = this.items[n]; if (o) o.visible = on; }
  private aim(n: string, x: number, y: number, z: number, px = 0, py = 0, pz = 0) { const o = this.items[n]; if (!o) return; o.rotation.set(x, y, z); o.position.set(px, py, pz); }

  update(s: BeaverState) {
    const dt = Math.min(s.dt, 0.05), b = this.b, R = this.rest; this.t += dt; const T = this.t; if (dt <= 0) return;
    for (const n of ['hips', 'spine', 'head', 'legL', 'legR', 'footL', 'footR', 'teeth', 'helmet']) { b[n].rotation.set(0, 0, 0); const [up] = BONES[n]; b[n].position.copy(R[n]); if (up) b[n].position.sub(R[up]); }
    const sp = Math.hypot(s.v.x, s.v.z), amp = clamp(sp / 4.6, 0, 1) * (s.ground ? 1 : 0.25), drive = s.mode === 'drive', ride = s.mode === 'ride', hang = s.mode === 'hang', seat = drive || ride || hang;
    const em = this.emo; if (em) { em.t += dt; if (em.t > DUR[em.n]) this.emo = null; }
    const E = (n: Emote, a = 0.2, z = 0.3) => (em && em.n === n ? smooth(0, a, em.t) * (1 - smooth(DUR[n] - z, DUR[n], em.t)) : 0), et = em?.t ?? 0;
    // Beschleunigung im Körperraum
    if (this.first) { this.hv.copy(s.v); this.yaw = s.yaw; }
    const ax = (s.v.x - this.hv.x) / dt, az = (s.v.z - this.hv.z) / dt, ay = (s.v.y - this.hv.y) / dt; this.hv.copy(s.v);
    const cy = Math.cos(s.yaw), sy = Math.sin(s.yaw), af = clamp(-ax * sy - az * cy, -40, 40), as = clamp(ax * cy - az * sy, -40, 40); this.yaw = s.yaw;
    if (!seat && s.ground && this.vy < -3) this.squash(-this.vy * 0.45); this.vy = s.v.y;
    const gx = s.gx ?? 0, gz = s.gz ?? 0;
    this.idle = sp < 0.3 && !(s.use ?? 0) && s.mode === 'foot' ? this.idle + dt : 0;
    // Wurzel
    this.root.position.copy(s.p); let rx = 0, rz = 0, ryaw = s.yaw;
    const B = BUILD[this.temper], q = clamp(1 + this.sq.step(0, dt), 0.62, 1.32), wide = 1 / Math.sqrt(q);
    this.mesh.scale.set(wide * B.w, q * B.h, wide * B.w); b.head.scale.setScalar(B.head);
    // Gang: kurze Beine, viel Watscheln
    this.ph += dt * (sp > 0.25 ? 3.6 + sp * 2.7 : 0) * B.step; const S = Math.sin(this.ph), C = Math.cos(this.ph);
    const breathe = Math.sin(T * 2.1) * 0.008;
    b.hips.position.y += Math.abs(C) * 0.05 * amp * B.bob + breathe; b.hips.rotation.z = S * 0.13 * amp * B.sway; b.hips.rotation.y = S * 0.16 * amp;
    b.spine.rotation.z = -S * 0.1 * amp * B.sway; b.head.rotation.z = -S * 0.04 * amp * B.sway; b.spine.rotation.y = -S * 0.12 * amp * B.sway;
    const L = this.lean.step(clamp(af * 0.018 + sp * 0.028, -0.4, 0.5), dt), W = this.roll.step(clamp(-as * 0.012, -0.35, 0.35), dt);
    b.spine.rotation.x = -L * 0.75; b.hips.rotation.x = -L * 0.35; b.head.rotation.x = L * 0.7; b.spine.rotation.z += W * 0.6;
    for (const [f, k] of [['L', S], ['R', -S]] as const) { b['leg' + f].rotation.x = k * 1.0 * amp; b['foot' + f].rotation.x = -k * 0.55 * amp - (s.ground ? 0 : 0.5); b['leg' + f].position.y += Math.max(0, f === 'L' ? C : -C) * 0.05 * amp; if (!s.ground && !seat) b['leg' + f].rotation.x = f === 'L' ? 0.6 : -0.5; }
    const hl = this.handGoal.L, hr = this.handGoal.R; let toolQ: THREE.Quaternion | undefined, toolQL: THREE.Quaternion | undefined;
    hl.set(-0.45, 0.37, -0.08); hr.set(0.45, 0.37, -0.08); hl.z -= -S * 0.16 * amp; hr.z -= S * 0.16 * amp; hl.y += Math.abs(S) * 0.05 * amp; hr.y += Math.abs(S) * 0.05 * amp;
    // Armhaltung je Temperament: stramm, flatternd, schlenkernd, besorgt vor der Brust
    if (s.mode === 'foot') { const T0 = this.temper; if (T0 === 0) { hl.set(-0.43, 0.33, 0.02 + S * 0.1 * amp); hr.set(0.43, 0.33, 0.02 - S * 0.1 * amp); } else if (T0 === 1) { const f = Math.sin(T * 13) * 0.05 * (0.3 + amp); hl.set(-0.47, 0.50 + f, -0.14 + S * 0.12 * amp); hr.set(0.47, 0.50 - f, -0.14 - S * 0.12 * amp); } else if (T0 === 2) { hl.set(-0.48, 0.31 + Math.abs(S) * 0.03, S * 0.2 * amp); hr.set(0.48, 0.31 + Math.abs(S) * 0.03, -S * 0.2 * amp); } else { hl.set(-0.22, 0.47 + S * 0.03 * amp, -0.36); hr.set(0.22, 0.47 - S * 0.03 * amp, -0.36); } }
    if (!s.ground && !seat) { hl.set(-0.5, 0.86, -0.02); hr.set(0.5, 0.86, -0.02); }
    let lid = [0.26, 0, 0.46, 0.22][this.temper], browY = 0, browR = 0, lookX = 0, lookY = 0, dizzy = 0;
    const mood = s.mood ?? 0; browR += mood < 0 ? 0.35 * -mood : 0; browY += mood > 0 ? 0.03 * mood : -0.012 * -mood;
    // Werkzeug
    const use = s.use ?? 0, work = s.mode === 'foot' && !em; const tool = s.tool;
    this.swat = Math.max(0, this.swat - dt / 0.38);
    const seal = !!s.seal, kUp = s.mode === 'foot' && (s.kelle || seal || this.swat > 0);
    for (const n of Object.keys(this.items)) this.items[n].visible = false;
    const Q = (x: number, y: number, z: number) => new THREE.Quaternion().setFromEuler(e0.set(x, y, z, 'YXZ')), Dir = (x: number, y: number, z: number, roll = 0) => { const d = V(x, y, z).normalize(), q = new THREE.Quaternion().setFromUnitVectors(Y, d); return q.multiply(new THREE.Quaternion().setFromAxisAngle(Y, roll)); };
    let grip = -0.05, both = 0; const held: Record<string, Held> = { kelle: 'back', schaufel: 'back' }; if (kUp || s.mode === 'surf' || E('plug') > 0 || (ride && !!s.brace)) held.kelle = 'hand'; else if (seat || s.stow) held.kelle = 'away'; if (seat || s.stow) held.schaufel = 'away'; if (s.mode === 'surf') held.schaufel = 'board';
    this.dig += dt; if (use > this.useWas + 0.3 && tool === 'schaufel') this.dig = 0; this.useWas = use; if (this.soil) this.soil.visible = this.dig > 0.1 && this.dig < 0.27;
    if (work && kUp) {
      if (this.swat > 0) { const w = 1 - this.swat, a = lerp(1.5, -1.5, smooth(0, 0.7, w)); hr.set(Math.sin(a) * 0.45, 0.45, -Math.cos(a) * 0.42 - 0.05); toolQ = Q(-1.35, -a, 0); hl.set(-0.3, 0.55, -0.2); b.spine.rotation.y = -a * 0.35; }
      else { const w = seal ? Math.sin(T * 31) * 0.014 : 0; hr.set(0.10 + w, 0.34, -0.44); hl.set(-0.16 + w, 0.60, -0.46); toolQ = Q(-0.16, 0, 0); grip = 0.02; if (seal) { b.spine.rotation.x -= 0.24; b.hips.rotation.x -= 0.15; b.legL.rotation.x = -0.5; b.legR.rotation.x = -0.35 + Math.sin(T * 9) * 0.12; lid = Math.max(lid, 0.55); browR = 0.4; b.head.rotation.x += 0.1; b.head.rotation.y = 0.35; } }
    } else if (work && s.gnaw && use > 0) { const g = Math.sin(T * 34); b.spine.rotation.x -= 0.42; b.hips.rotation.x -= 0.2; b.head.rotation.x += 0.1 + g * 0.10; b.teeth.position.y += g * 0.02; b.teeth.position.z -= 0.05; hl.set(-0.26, 0.46, -0.5); hr.set(0.26, 0.46, -0.5); lid = 0.55; browR = 0.3; this.cheek.v += g * 0.6; }
    else if (work && s.board) { hl.set(-0.24, 0.42, -0.42); hr.set(0.24, 0.42, -0.42); if (use > 0) { const h = Math.sin(use * Math.PI); hl.y += h * 0.1; hr.y += h * 0.18; b.spine.rotation.x -= h * 0.3; } }
    else if (work && tool === 'schaufel') { // tragen, bereithalten, stechen, hebeln, werfen
      held.schaufel = 'hand'; const D0 = this.dig, key = (a: number[], c: number[], f: number) => a.map((v, i) => lerp(v, c[i], f)); let P: number[];
      const ready = [0.42, 0.66, -0.12, -0.48, -0.50, -0.72], stab = [0.40, 0.70, -0.20, -0.42, -0.74, -0.53], pry = [0.44, 0.42, -0.06, -0.46, -0.12, -0.88], toss = [0.10, 0.50, -0.46, 0.80, 0.50, -0.34], carry = [0.33, 0.56, -0.26, 0.12, 0.80, 0.60];
      if (D0 < 0.42) { P = D0 < 0.08 ? key(ready, stab, D0 / 0.08) : D0 < 0.2 ? key(stab, pry, smooth(0.08, 0.2, D0)) : D0 < 0.32 ? key(pry, toss, smooth(0.2, 0.3, D0)) : key(toss, ready, smooth(0.32, 0.42, D0)); const push = 1 - Math.abs(D0 / 0.42 - 0.25) * 1.6; b.spine.rotation.x -= Math.max(0, push) * 0.38; b.hips.position.y -= Math.max(0, push) * 0.05; b.spine.rotation.y += (P[3] > 0 ? -0.5 : 0.12) * smooth(0.12, 0.3, D0) * (1 - smooth(0.32, 0.42, D0)); lid = 0.5; browR = 0.3; }
      else P = key(ready, carry, smooth(0.5, 2.2, sp));
      hr.set(P[0], P[1], P[2]); toolQ = Dir(P[3], P[4], P[5], Math.PI); grip = -0.24; both = 1 - smooth(0.6, 1.6, sp) * (D0 < 0.42 ? 0 : 1);
    }
    // Bauplan: im Stand vor der Nase, zuerst verkehrt herum
    const plan = clamp(s.plan ?? 0, 0, 1), pw = Math.max(plan, E('stamp'), E('crumple'), E('flip')); this.pop = lerp(this.pop, pw > 0.05 && !kUp ? 1 : 0, 1 - Math.exp(-dt * 12));
    if (this.pop > 0.05 && !seat && this.items.plan) {
      const p = this.items.plan; p.visible = true; p.scale.setScalar(Math.max(0.01, this.pop)); hl.set(-0.22, 0.48, -0.53); toolQL = Q(0.25, 0.0, 0); const cr = E('crumple', 0.25, 0.2);
      if (!E('stamp')) hr.set(0.24, 0.48, -0.53); p.position.set(0.23, 0.02, -0.05); p.rotation.set(-0.42 + cr * 1.5, Math.PI, this.planY); p.scale.y = this.pop * (1 - cr * 0.72); p.scale.x = this.pop * (1 - cr * 0.25);
      b.head.rotation.x -= 0.2 * this.pop; lookY -= 0.5; if (E('flip')) { const f = smooth(0.25, 0.75, et); this.planY = Math.PI * (1 - f); b.head.rotation.z += Math.sin(f * Math.PI) * 0.3; }
    }
    // Fahrzeug
    if (drive || ride) {
      b.hips.position.y -= 0.06; b.legL.rotation.x = 1.25; b.legR.rotation.x = 1.25; b.footL.rotation.x = -0.4; b.footR.rotation.x = -0.4;
      const lat = clamp(gx, -1.2, 1.2), lon = clamp(gz, -1.2, 1.2); // gx > 0: Körper wird nach rechts gedrückt
      b.spine.rotation.z = -lat * 0.32; b.head.rotation.z = lat * 0.12; b.spine.rotation.x = -lon * 0.42; b.head.rotation.x = lon * 0.25 + Math.sin(T * 13) * 0.012;
      if (drive) { const w = (s.steer ?? 0); hl.set(-0.16 - Math.sin(w * 1.9) * 0.05, 0.50 + Math.sin(-w * 1.9) * 0.14, -0.56); hr.copy(hl).setX(0.17).setY(0.50 + Math.sin(w * 1.9) * 0.14); lookX = clamp(w * 1.4, -1, 1); b.head.rotation.y = -clamp(w, -0.6, 0.6) * 0.5; const busy = Math.abs(w) > 0.24 || Math.abs(lat) > 0.45 || s.horn || (s.suck ?? 0) > 0; this.flap = lerp(this.flap, busy ? 1 : 0, 1 - Math.exp(-dt * 7)); if (!(s.suck ?? 0)) { t2.set(0.42, 0.62 + Math.sin(T * 1.3) * 0.02, -0.28); hr.lerp(t2, 1 - this.flap); } this.show('tasse', this.flap < 0.8 && !em); this.aim('tasse', 0, 0, -lat * 0.4, 0.02, -0.02, -0.08); if (s.rev) { b.head.rotation.y = 0.9; b.spine.rotation.y = 0.35; } }
      else { hl.set(-0.3, 0.42, -0.3); hr.set(0.3, 0.42, -0.3); }
      if ((s.suck ?? 0) > 0.02) { const n = s.wide ? 'sauger_breit' : 'sauger', a = s.aim || 1; this.show(n, true); const w = Math.sin(T * 27) * 0.03; hr.set(a * 0.42, 0.66 + w, 0.12); if (!drive) hl.set(a * 0.34, 0.6 - w, -0.1); toolQ = Q(-0.55 + w * 2, -a * 1.75, 0); this.aim(n, 0, 0, 0, 0, 0, 0); b.head.rotation.y = -a * 0.7; b.spine.rotation.y = -a * 0.35; }
      if (ride && s.brace) { hr.set(s.brace * 0.5, 0.55, 0.1); hl.set(s.brace * 0.42, 0.7, -0.05); toolQ = Q(0.2, s.brace * -1.57, 0); b.spine.rotation.z = -s.brace * 0.35; browR = 0.4; }
      if (ride && s.mark) { this.show('pfeil', true); hr.set(0.44, 0.98, -0.16); toolQ = Q(-0.1, s.mark > 0 ? 0 : Math.PI, 0); b.spine.rotation.z -= 0.18; }
    }
    if (hang) { // Haltegriff: aufrecht, schräg, waagrecht an den Zähnen
      const side = s.side ?? -1, out = clamp((gx * side - 0.14) / 0.5, 0, 1), f = out * out * (3 - 2 * out), wob = Math.sin(T * 9) * 0.06 * f;
      ryaw = s.yaw + Math.PI + side * 0.35 * (1 - f); rz = side * -(-0.08 + f * 1.45 + wob); // schaut nach hinten auf die Beute
      rx = f * -0.35 + clamp(gz, -1, 1) * -0.25;
      b.head.rotation.x = f * 0.75; b.head.rotation.z = 0; lid = lerp(lid, -0.1, f); browY += 0.03 * f;
      b.legL.rotation.x = f * Math.sin(T * 17) * 0.9; b.legR.rotation.x = f * Math.sin(T * 17 + 2.2) * 0.9; b.legL.rotation.z = -f * 0.4; b.legR.rotation.z = f * 0.4;
      hl.set(-0.2, 1.24, -0.16).lerp(t2.set(-0.55, 0.62 + Math.sin(T * 15) * 0.1, 0.05), side < 0 ? f : f * 0.2); hr.set(0.2, 1.24, -0.16).lerp(t2.set(0.55, 0.62 + Math.cos(T * 15) * 0.1, 0.05), side > 0 ? f : f * 0.9);
      this.show('sauger', (s.suck ?? 0) > 0.02 && !s.wide); this.show('sauger_breit', (s.suck ?? 0) > 0.02 && !!s.wide); if ((s.suck ?? 0) > 0.02) { hr.set(side * 0.5, 0.66, 0.1); toolQ = Q(-0.6, -side * 1.6, 0); }
      if (s.mark) { this.show('pfeil', true); hr.set(0.5, 0.95, -0.1); toolQ = Q(-0.1, s.mark > 0 ? 0 : Math.PI, 0); }
    }
    if (s.mode === 'surf') { // ernste Miene, seitlicher Stand, Kelle als Ruder
      this.root.position.y += 0.07; ryaw = s.yaw + 1.15; rz = clamp(-as * 0.03, -0.35, 0.35) + Math.sin(T * 5) * 0.05; b.hips.position.y -= 0.05; b.legL.rotation.z = -0.45; b.legR.rotation.z = 0.45; b.head.rotation.y = -1.0; hl.set(-0.58, 0.72 + Math.sin(T * 5) * 0.06, -0.05); hr.set(0.5, 0.42, 0.24); toolQ = Dir(0.45, -0.72, 0.55); grip = 0.0; lid = 0.5; browR = 0.28; if (this.spin > 0) { this.spin -= dt; ryaw += this.spin * 14; }
    }
    if (s.mode === 'slide') { rx = -1.45; this.root.position.y += 0.34; hl.set(-0.3, 1.15, -0.1); hr.set(0.3, 1.15, -0.1); b.legL.rotation.x = Math.sin(T * 22) * 0.5 - 0.2; b.legR.rotation.x = -Math.sin(T * 22) * 0.5 - 0.2; b.head.rotation.x = 0.9; lid = -0.1; browY = 0.04; }
    // Posen für besondere Momente. Die Beine gehören weiterhin dem Spieler.
    let w = E('stamp', 0.12); if (w) { const p = smooth(0.35, 0.5, et) * (1 - smooth(0.62, 0.8, et)); this.show('stempel', true); hr.lerp(t2.set(0.04, 0.80 - p * 0.24, -0.56 - p * 0.05), w); this.aim('stempel', Math.PI, 0, 0, 0, -0.02, -0.04); if (et > 0.5 && et - dt <= 0.5) this.squash(1.6); browR = 0.3; lid = 0.35; b.head.rotation.x += 0.12 * p; }
    w = E('crumple'); if (w) { b.head.rotation.x += 0.35 * w; lid = lerp(lid, -0.15, w); browY += 0.045 * w; lookY += 0.8; }
    w = E('gloves', 0.15); if (w) { const p = Math.sin(clamp((et - 0.3) * 7, 0, Math.PI * 2)); const o = et < 0.75; (o ? hl : hr).lerp(t2.set(o ? -0.12 : 0.12, 0.66, -0.4), w); (o ? hr : hl).lerp(t2.set(o ? 0.03 : -0.03, 0.56 - p * 0.08, -0.42), w); b.head.rotation.x += 0.18 * w; lid = 0.42; }
    w = Math.max(E('clap', 0.12), E('nervous', 0.12)); if (w) { const f = em!.n === 'clap' ? 17 : 27, c = Math.abs(Math.sin(et * f)); hl.lerp(t2.set(-0.06 - c * 0.2, 0.72, -0.36), w); hr.lerp(t2.set(0.06 + c * 0.2, 0.72, -0.36), w); if (em!.n === 'nervous') { lookX = Math.sin(et * 6); browY += 0.03; lid = -0.05; } else b.hips.position.y += Math.abs(Math.sin(et * 8.5)) * 0.05 * w; }
    w = E('plug', 0.2); if (w) { ryaw += Math.PI * w; b.spine.rotation.x -= 0.3 * w; b.head.rotation.y = 0.8 * w; }
    w = E('nose', 0.1, 0.5); if (w && !hang) { b.spine.rotation.x -= 1.0 * w; b.head.rotation.x -= 0.25 * w; b.legL.rotation.x = Math.sin(T * 25) * 0.5 * w + 1.25 * (1 - w); b.legR.rotation.x = -Math.sin(T * 25) * 0.5 * w + 1.25 * (1 - w); lid = 1; }
    w = E('cheer', 0.1); if (w) { const j = Math.abs(Math.sin(et * 7.5)); hl.lerp(t2.set(-0.42, 1.1 + j * 0.1, -0.1), w); hr.lerp(t2.set(0.42, 1.1 + j * 0.1, -0.1), w); if (!seat) this.root.position.y += j * 0.22 * w; browY += 0.04; lid = -0.05; b.head.rotation.x += 0.2 * w; }
    w = E('shock', 0.06); if (w) { hl.lerp(t2.set(-0.24, 0.92, -0.22), w); hr.lerp(t2.set(0.24, 0.92, -0.22), w); lid = -0.2; browY += 0.055 * w; }
    w = E('hit', 0.04); if (w) { lid = 0.9; browR = 0.3; }
    w = E('mirror', 0.2); if (w && drive) { hr.lerp(t2.set(0.30, 0.92 + smooth(0.5, 0.9, et) * 0.08, -0.52), w); b.head.rotation.y = -0.45 * w; b.head.rotation.x += 0.16 * w; lookY = 0.6; if (et > 1) lid = 0.5; }
    w = E('shrug', 0.2); if (w) { hl.lerp(t2.set(-0.52, 0.62, -0.12), w); hr.lerp(t2.set(0.52, 0.62, -0.12), w); b.head.rotation.z = 0.25 * w; lid = 0.4; browY += 0.03; }
    w = E('salute', 0.12); if (w) { hr.lerp(t2.set(0.2, 1.02, -0.22), w); lid = 0.4; }
    w = E('sip', 0.25, 0.4); if (w && !seat) { this.show('tasse', true); const u = smooth(0.4, 0.8, et) * (1 - smooth(1.4, 1.7, et)); hr.lerp(t2.set(0.20 - u * 0.21, 0.52 + u * 0.27, -0.42 + u * 0.02), w); toolQ = Q(u * 0.6, 0.3, 0); this.aim('tasse', 0, 0, 0, 0.09, -0.02, -0.05); b.head.rotation.x += u * 0.28; lid = lerp(lid, 1, u); browY += 0.02 * u; }
    w = E('tape', 0.2, 0.3); if (w && !seat) { b.spine.rotation.y += 0.85 * w; b.head.rotation.y = 0.75 * w; hr.lerp(t2.set(0.34, 0.44 + Math.abs(Math.sin(et * 11)) * 0.1, 0.34), w); lookX = 1; browR = 0.35 * w; lid = 0.2; }
    w = E('inspect', 0.2, 0.3); if (w && !seat) { this.show('klemmbrett', true); hl.lerp(t2.set(-0.18, 0.56, -0.44), w); toolQL = Q(0.45, Math.PI, 0); this.aim('klemmbrett', 0, 0, 0, -0.235, 0.03, -0.02); hr.lerp(t2.set(0.10 + Math.sin(et * 15) * 0.05, 0.64 - (et % 0.8) * 0.06, -0.50), w); b.head.rotation.x -= 0.22 * w; const n = Math.max(0, Math.sin(et * 5)); b.head.rotation.x += n * 0.12; lid = 0.42; browR = 0.22; }
    // Anschnallen: beide Pfoten ziehen die Schnalle vom Bügel über den Kopf, Klick, zweimal prüfend zerren, nicken
    w = E('buckle', 0.12, 0.35); if (w && (drive || ride)) { const k = smooth(0.42, 0.72, et), z = et > 0.85 && et < 1.4 ? Math.abs(Math.sin((et - 0.85) * 11.4)) : 0; t2.set(-0.11, lerp(1.18, 0.50, k) + z * 0.05, lerp(-0.02, -0.52, Math.sin(k * Math.PI * 0.5)) - z * 0.07); if (et < 1.45) { hl.lerp(t2, w); hr.lerp(t2.setX(0.13), w); } else hr.lerp(t2.set(0.30, 0.98 + Math.abs(Math.sin((et - 1.45) * 14)) * 0.07, -0.05), w); b.head.rotation.x += (0.30 * (1 - k) - 0.24 * k * (1 - smooth(1.35, 1.5, et))) * w; lid = lerp(lid, 0.45, w); browR = 0.3 * w; }
    // Prüfer: hakt mit dem Rücken zum Schaden ab, dreht den Kopf, hakt noch einmal ab
    w = E('haken', 0.15, 0.35); if (w && !seat) { this.show('klemmbrett', true); const turn = smooth(1.7, 2.1, et) * (1 - smooth(2.9, 3.2, et)), tick = (a: number) => Math.sin(clamp((et - a) / 0.32, 0, 1) * Math.PI); hl.lerp(t2.set(-0.18, 0.56, -0.44), w); toolQL = Q(0.45, Math.PI, 0); this.aim('klemmbrett', 0, 0, 0, -0.235, 0.03, -0.02); const h = Math.max(tick(0.75), tick(3.3)); hr.lerp(t2.set(0.06 + h * 0.16, 0.60 + h * 0.16 + Math.sin(et * 15) * 0.012, -0.50), w); b.head.rotation.x -= 0.22 * w * (1 - turn); b.head.rotation.y = 1.25 * turn; b.spine.rotation.y += 0.35 * turn; lookX = -turn; lid = lerp(0.42, -0.1, turn); browY += 0.035 * turn; browR = 0.24 * (1 - turn); }
    w = E('hop', 0.05); if (w) { lid = -0.1; browY += 0.03; }
    w = E('calm', 0.1); if (w) lid = 0.62;
    // Prokurist steht zu aufrecht, Klatscher federt
    if (this.idle > 0 && !em && s.mode === 'foot' && !this.pop) { this.fid -= dt; if (this.fid < 0) { this.fid = 5 + Math.random() * 5; this.play(this.temper === 0 && Math.random() < 0.55 ? 'inspect' : IDLE[this.temper]); } } else this.fid = Math.max(this.fid, 2.2);
    if (s.mode === 'foot') b.spine.rotation.x += B.back; if (s.mode === 'foot' && this.temper === 1 && sp < 0.2) b.hips.position.y += Math.abs(Math.sin(T * 4.2)) * 0.012;
    // Überblenden: kein Gelenk springt beim Wechsel zwischen Gehen, Graben, Surfen und Einsteigen
    const kb = this.first ? 1 : 1 - Math.exp(-dt * 24), kh = this.first ? 1 : 1 - Math.exp(-dt * 30), M = this.sm; for (const n of ['hips', 'spine', 'legL', 'legR', 'footL', 'footR']) { const p = (this.prev[n] ??= b[n].quaternion.clone()); if (this.first) p.copy(b[n].quaternion); p.slerp(b[n].quaternion, kb); b[n].quaternion.copy(p); }
    M.x += (rx - M.x) * kb; M.z += (rz - M.z) * kb; M.y += (Math.atan2(Math.sin(ryaw - s.yaw - M.y), Math.cos(ryaw - s.yaw - M.y))) * kb; rx = M.x; rz = M.z; ryaw = s.yaw + M.y;
    for (const g of Object.values(this.big)) if (g.t < SWAP && (g.at === 'hand' || g.at === 'back') && !seat) hr.lerp(t2.set(0.27, 0.72, 0.20), Math.sin((1 - g.t / SWAP) * (g.at === 'hand' ? 1 : 0.6) * Math.PI * 0.5)); // Griff über die Schulter
    if (this.first) { M.L.copy(hl); M.R.copy(hr); } M.L.lerp(hl, kh); M.R.lerp(hr, kh); hl.copy(M.L); hr.copy(M.R);
    this.root.rotation.set(rx, ryaw, rz); if (s.q) { q0.setFromEuler(e0.set(rx, ryaw - s.yaw, rz, 'YXZ')); this.root.quaternion.copy(s.q).multiply(q0); }
    this.root.updateMatrixWorld(true);
    const I = this.items, an = (...n: string[]) => n.some((k) => I[k]?.visible), lose = em && ['cheer', 'shock', 'clap', 'nervous', 'shrug', 'salute', 'hop'].includes(em.n) ? 0.05 : -1, greif = !!s.board || (work && !!s.gnaw && use > 0) || (hang && this.fly < 0.6);
    const stoffR = an('tasse', 'stempel') || !!s.board, dreh = em && (em.n === 'clap' || em.n === 'nervous') ? 1.25 : em && (em.n === 'shock' || em.n === 'nose') ? 0.7 : 0;
    this.hand('R', hr, { tool: toolQ, stoff: stoffR, dreh });
    if (both > 0.02 && toolQ) { this.b.handR.updateWorldMatrix(true, false); t2.copy(PALM.R).applyMatrix4(this.b.handR.matrixWorld); this.root.worldToLocal(t2); hl.lerp(V(0, 0.5, 0).applyQuaternion(toolQ).add(t2), both); this.hand('L', hl, { tool: both > 0.5 ? toolQ : undefined, faust: both }); } else this.hand('L', hl, { tool: toolQL, stoff: !!s.board, dreh });
    // Finger: greifen, was gehalten wird, sonst die Handhaltung des Temperaments
    for (const f of ['L', 'R'] as const) {
      const halt = f === 'R' ? !!toolQ || stoffR || drive || greif || an('plan') : both > 0.5 || !!toolQL || drive || greif, ziel = halt ? 1 : lose >= 0 ? lose : FINGER[this.temper] + (seat ? 0.2 : 0), c = (this.faust[f] = this.first ? ziel : lerp(this.faust[f], ziel, 1 - Math.exp(-dt * 16))), sg = f === 'L' ? -1 : 1;
      b['grip' + f].rotation.y = sg * c * 1.30; b['tip' + f].rotation.y = sg * c * 1.45; b['thumb' + f].rotation.set(-c * 0.75, sg * c * 0.35, 0);
    }
    if (hang) { // Zähne (gestreckt) oder Pfoten bleiben am Griff
      const side = s.side ?? -1, out = clamp((gx * side - 0.14) / 0.5, 0, 1); this.fly = out; this.root.updateMatrixWorld(true); b.teeth.getWorldPosition(t2); t2.y -= 0; t2.sub(s.p); // s.p ist hier der Griff
      this.root.position.sub(t2.multiplyScalar(out)); if (out < 1) { const g = t1.set(0, -1.36, 0.12).applyQuaternion(s.q ?? this.root.quaternion).multiplyScalar(1 - out); this.root.position.add(g); }
      this.root.updateMatrixWorld(true);
    }
    this.stow(dt, held, toolQ, grip);
    if (this.strap) { // Gurtband spannt sich vom Bügel bis zur Schnalle, danach bis zur Schulter
      const st = this.strap, on = drive || ride, et2 = em && em.n === 'buckle' ? em.t : 9; this.clicked = on ? this.clicked || et2 < 9 ? (et2 > 0.72 ? 1 : 0.5) : 1 : 0; const pull = this.clicked === 0.5, vis = this.clicked > 0; st.up.visible = st.lock.visible = vis; st.across.visible = vis && !pull;
      if (vis) { const k = pull ? smooth(0.42, 0.72, et2) : 1, z = et2 > 0.85 && et2 < 1.4 ? Math.abs(Math.sin((et2 - 0.85) * 11.4)) : 0, big = 1 + 0.5 * (1 - k); b.spine.updateWorldMatrix(true, false); t2.set(0.0, lerp(0.86, 0.09, k) + z * 0.04, lerp(0.02, -0.385, Math.sin(k * Math.PI * 0.5)) - z * 0.05); st.lock.position.copy(t2); st.lock.scale.setScalar(big * smooth(0, 0.12, et2)); st.lock.rotation.set(lerp(0.5, -0.1, k), 0, -0.22);
        const from = b.spine.worldToLocal(this.root.localToWorld(t1.set(-0.26, 0.74, 0.40))), to = pull ? t2 : t0.set(-0.203, 0.31, 0.06), d = t3.copy(to).sub(from); st.up.position.copy(from); st.up.scale.set(1, d.length(), 1); st.up.quaternion.setFromUnitVectors(Y, d.normalize()); if (et2 > 0.72 && et2 - dt <= 0.72) this.squash(1.4); }
    }
    // Schwanz als Pendel im Raum
    b.tail1.rotation.set(0, 0, 0); b.tail2.rotation.set(0, 0, 0); b.hips.updateMatrixWorld(true);
    const base = b.tail1.getWorldPosition(t0), want = (hang ? t1.set(-(s.side ?? -1) * 0.5 * (1 - this.fly), -0.12 - this.fly * 0.2, 0.30 + this.fly * 0.34) : drive || ride ? t1.set(0, -0.30, 0.16) : t1.set(0, 0.10, 0.60)).applyMatrix4(b.tail1.matrixWorld);
    const wag = this.idle > 2.5 ? Math.sin(T * 2.4) * 0.09 : 0; want.x += Math.cos(s.yaw) * wag; want.z -= Math.sin(s.yaw) * wag;
    if (this.first || this.tip.distanceTo(want) > 2.2) { this.tip.copy(want); this.tipV.copy(s.v); }
    for (let i = 0; i < 2; i++) { const h = dt / 2; t2.copy(want).sub(this.tip).multiplyScalar(190).addScaledVector(this.tipV, -9.5).addScaledVector(s.v, 9.5 * (seat ? 1 : 0.55)); this.tipV.addScaledVector(t2, h); this.tip.addScaledVector(this.tipV, h); }
    const loc = b.tail1.worldToLocal(t2.copy(this.tip)); void base; const ty = clamp(Math.atan2(loc.x, Math.max(0.05, loc.z)), -1.25, 1.25), tp = clamp(-Math.atan2(loc.y, Math.hypot(loc.x, loc.z)), -1.4, s.mode === 'foot' ? 0.2 : 1.5); b.tail1.scale.setScalar(drive || ride ? 0.72 : 1);
    const plugT = E('plug', 0.2); b.tail1.rotation.set(tp * 0.75 - plugT * 0.5, ty * 0.7, 0, 'YXZ'); b.tail2.rotation.set(tp * 0.55 - plugT * 0.6 - amp * 0.12, ty * 0.75, -ty * 0.3, 'YXZ');
    // Kopfkleinteile
    const hg = seat ? gz * 9 : af * 0.35, hsd = seat ? gx * 9 : as * 0.3;
    b.teeth.rotation.x = clamp(this.teethX.step(clamp(hg * 0.05 + ay * 0.004, -0.5, 0.5), dt), -0.6, 0.6); const ch = this.cheek.step(clamp(ay * 0.004 + hsd * 0.02, -0.35, 0.35), dt); for (const f of ['L', 'R']) { const c = b['cheek' + f], sg = f === 'L' ? -1 : 1; const press = seat ? clamp(gx * sg * 0.45, -0.1, 0.45) : 0; c.scale.set(1 - press + ch * sg * 0.4, 1 + press * 0.6 + ch, 1 + press * 0.4); }
    b.helmet.rotation.z = this.helm.step(clamp(-hsd * 0.05, -0.5, 0.5), dt) + [0, 0.07, -0.05, 0.1][this.temper]; b.helmet.rotation.x = clamp(-hg * 0.03, -0.3, 0.3); if (hang && this.fly > 0.05) { b.helmet.position.y += this.fly * (0.17 + Math.sin(T * 14) * 0.02); b.helmet.position.z += this.fly * 0.05; b.helmet.rotation.x += this.fly * (0.5 + Math.sin(T * 11) * 0.12); } else if (!hang) this.fly = 0; b.helmet.position.y += Math.max(0, -this.sq.x) * 0.25 + Math.max(0, clamp(-ay * 0.002, 0, 0.12));
    // Blick, Lider, Brauen
    this.blink -= dt; if (this.blink < 0) this.blink = 1.6 + Math.random() * 3.6; const bl = this.blink < 0.13 ? Math.sin((this.blink / 0.13) * Math.PI) : 0;
    if (s.look && !em) { b.head.updateMatrixWorld(true); const l = b.head.worldToLocal(t2.copy(s.look)); const yy = Math.atan2(-l.x, -l.z), pp = Math.atan2(l.y - 0.25, Math.hypot(l.x, l.z)); if (Math.abs(yy) < 2.1) { const g = clamp(yy, -0.75, 0.75); b.head.rotation.y += g * 0.6; b.head.rotation.x += clamp(pp, -0.5, 0.5) * 0.5; lookX = clamp(-yy, -1, 1); lookY = clamp(pp * 1.4, -1, 1); } }
    else if (Math.abs(lookX) < 0.01) { lookX = Math.sin(T * 0.7) > 0.6 ? 0.5 : Math.sin(T * 0.53) < -0.7 ? -0.5 : 0; }
    for (const f of ['L', 'R']) { const sg = f === 'L' ? -1 : 1, pu = b['pup' + f], up = 'head'; pu.rotation.set(0.10 + clamp(lookY, -1, 1) * 0.36, -lookX * 0.44 - dizzy * 9, 0); const l = clamp(Math.max(lid, bl), -0.2, 1), k = lid < 0 ? 1 + Math.max(lid, -0.2) * 2.1 : em && (em.n === 'cheer' || em.n === 'clap') ? 1.14 : 1; pu.scale.set(k, k, k * k); pu.position.copy(R['pup' + f]).sub(R.head).add(t2.set(0, 0, -AUGEN[this.temper][3] * (1 - k * k)).applyEuler(pu.rotation)); /* die Pupille wächst auf dem Augapfel, nicht durch ihn hindurch */ b['lid' + f].rotation.set(1.28 - l * 2.02, 0, 0); const br = b['brow' + f], o = BONES['brow' + f]; br.position.set(o[1] - R[up].x, o[2] - R[up].y + clamp(browY, -0.03, 0.045) * (browY > 0 ? 0.3 : 0.8) - Math.max(l, 0) * 0.014, o[3] - R[up].z); br.rotation.set(0, 0, sg * browR - sg * (browY > 0.02 ? 0.16 : 0)); }
    this.first = false;
  }
}
void X; void Y; void Z; void (0 as unknown as Inst);
