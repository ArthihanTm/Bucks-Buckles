import * as THREE from 'three';
import { SIDEBOARDS, VEHICLES, type UpgradeId } from '../config';
import { clamp } from '../core/math';
import { Rng } from '../core/rng';
import { CELLS, FULL, NX, NZ, SACK_Z, sacksFor, unpack } from '../sim/cargo';
import { RAPIER } from '../sim/phys';
import { coinMesh } from './coins';

/** Massstab der Münze im Bild, Halbmesser und halbe Dicke in Metern */
export const COIN = { s: 0.9, r: 0.153, h: 0.047 };
const PACK = 0.6, VOL = Math.PI * COIN.r ** 2 * COIN.h * 2 / PACK, STEP = 1 / 60;
interface C { b: RAPIER.RigidBody; c: RAPIER.Collider; p: THREE.Vector3; q: THREE.Quaternion; p0: THREE.Vector3; q0: THREE.Quaternion; rest: THREE.Vector3; live: boolean; calm: number; age: number; grip: number; cover: number; dim: number; seed: number; gone: number; to?: THREE.Vector3; dirty: boolean }
export interface Loose { p: THREE.Vector3; q: THREE.Quaternion; v: THREE.Vector3 }
const D = new THREE.Object3D(), T = new THREE.Vector3(), X = (v: THREE.Vector3) => ({ x: v.x, y: v.y, z: v.z });

/**
 * Die lose Ladung im Bild: feste Scheiben, die in der Ladefläche liegen, rutschen, kippen und sich verkeilen.
 * Rein optisch. Wie viel Geld an Bord ist und auf welcher Seite es liegt, entscheidet allein src/sim/cargo.ts.
 * Ruhende Münzen sind fest und kosten nichts. Erst wenn die Fliehkraft ihre eigene Haftung übersteigt, eine Erschütterung
 * sie trifft oder die Nachbarin unter ihnen wegrutscht, werden sie zu Starrkörpern, bis die Reibung sie wieder anhält.
 */
export class Load {
  root = new THREE.Group(); mesh: THREE.InstancedMesh; low: THREE.InstancedMesh; w: RAPIER.World; l: C[] = []; bed; rim: number; max: number; r = new Rng(77); acc = 0; sacks = 0; sackC: RAPIER.Collider[] = []; base: RAPIER.RigidBody[] = []; bh: number[] = new Array(CELLS).fill(0); hs: number[] = new Array(CELLS).fill(0);
  /** Stoss von aussen: 0 bis 1 */
  bump = 0; from = new THREE.Vector3(0, 2.1, 1.3); moving = 0; tilt = 0; full: number; private attr: THREE.InstancedBufferAttribute; private key = ''; private slot: { x: number; y: number; z: number; q: THREE.Quaternion }[] = []; private owed = 0; private tick = 0; private lowKey = '';
  constructor(readonly kind: 'pickup' | 'van', ups: UpgradeId[], quality: number) {
    const b = (this.bed = VEHICLES[kind].bed); this.rim = b.rim + (kind === 'pickup' && ups.includes('sideboards') ? SIDEBOARDS.rimExtra : 0); this.max = quality > 1 ? 230 : quality > 0 ? 165 : 95;
    const H = this.rim - b.floor, W = b.x * 2, L = b.z1 - b.z0; this.full = Math.round((FULL * H * W * L) / VOL);
    this.w = new RAPIER.World({ x: 0, y: -9.81, z: 0 }); this.w.timestep = STEP; this.w.integrationParameters.numSolverIterations = 3;
    const box = (x: number, y: number, z: number, hx: number, hy: number, hz: number, rot?: THREE.Euler) => { const q = new THREE.Quaternion(); if (rot) q.setFromEuler(rot); return this.w.createCollider(RAPIER.ColliderDesc.cuboid(hx, hy, hz).setTranslation(x, y, z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }).setFriction(0.55).setRestitution(0.1)); };
    const zc = (b.z0 + b.z1) / 2; box(0, b.floor - 0.2, zc, b.x + 0.4, 0.2, L / 2 + 0.4);
    for (const s of [-1, 1]) { box(s * (b.x + 0.2), b.floor + H / 2, zc, 0.2, H / 2, L / 2 + 0.4); box(0, b.floor + H / 2 + 0.2, zc + s * (L / 2 + 0.2), b.x + 0.4, H / 2 + 0.2, 0.2);
      // Über der Bordkante eine schräge Führung: eine Münze darf auf der Kante liegen, aber nicht daneben in der Luft hängen. Hinaus geht es allein über take().
      box(s * (b.x + 0.23), this.rim + 0.52, zc, 0.2, 0.7, L / 2 + 0.6, new THREE.Euler(0, 0, s * 0.3)); box(0, this.rim + 0.52, zc + s * (L / 2 + 0.23), b.x + 0.6, 0.7, 0.2, new THREE.Euler(-s * 0.3, 0, 0)); }
    if (kind === 'pickup') for (const s of [-1, 1]) this.w.createCollider(RAPIER.ColliderDesc.ball(0.6).setTranslation(s * 1.46, b.floor - 0.1, 1.95).setFriction(0.5)); // Radkästen
    const m = coinMesh('muenze_mittel', this.max + 40, true, quality ? 'muenze' : '', quality > 1 ? 14 : 7); this.mesh = m; this.attr = m.geometry.getAttribute('inst') as THREE.InstancedBufferAttribute; this.low = coinMesh('muenze_grob', CELLS * 5, false);
    const r = new Rng(31); for (let i = 0; i < CELLS * 5; i++) this.slot.push({ x: ((i % NX) + 0.5 + r.range(-0.42, 0.42)) * (W / NX) - b.x, z: (Math.floor((i % CELLS) / NX) + 0.5 + r.range(-0.42, 0.42)) * (L / NZ) + b.z0, y: Math.floor(i / CELLS) * 0.045 - 0.13, q: new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-0.3, 0.3), r.range(0, 6.3), r.range(-0.3, 0.3))) });
    this.root.add(this.mesh, this.low);
  }
  dispose() { this.w.free(); }

  private spawn(x: number, y: number, z: number, v?: THREE.Vector3, flat = 0.5): C {
    const r = this.r, q = new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-flat, flat), r.range(0, 6.3), r.range(-flat, flat))), loose = r.next() < 0.14;
    const b = this.w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(x, y, z).setRotation({ x: q.x, y: q.y, z: q.z, w: q.w }).setLinearDamping(0.25).setAngularDamping(1.1)); if (v) b.setLinvel(X(v), true);
    const c = this.w.createCollider(RAPIER.ColliderDesc.cylinder(COIN.h * 0.94, COIN.r).setDensity(6).setFriction(loose ? 0.2 : r.range(0.42, 0.62)).setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min).setRestitution(0.12), b);
    const o: C = { b, c, p: new THREE.Vector3(x, y, z), q, p0: new THREE.Vector3(x, y, z), q0: q.clone(), rest: new THREE.Vector3(x, y, z), live: true, calm: 0, age: 0, grip: loose ? r.range(0.2, 0.3) : r.range(0.42, 0.72), cover: 0, dim: 1, seed: r.next(), gone: 0, dirty: true }; this.l.push(o); return o;
  }
  private drop(i: number) { this.w.removeRigidBody(this.l[i].b); this.l.splice(i, 1); this.key = ''; }
  private wake(o: C) { if (o.live) return; o.live = true; o.calm = o.age = 0; o.b.setBodyType(RAPIER.RigidBodyType.Dynamic, true); }
  private still(o: C) { o.live = false; o.b.setLinvel({ x: 0, y: 0, z: 0 }, false); o.b.setAngvel({ x: 0, y: 0, z: 0 }, false); o.b.setBodyType(RAPIER.RigidBodyType.Fixed, false); o.rest.copy(o.p); o.p0.copy(o.p); o.q0.copy(o.q); o.dirty = true; this.shade(o); }
  /** Wie viele liegen darüber? Bestimmt Halt und Verschattung */
  private shade(o: C) { let n = 0; for (const c of this.l) if (c !== o && c.p.y > o.p.y + 0.035 && c.p.y < o.p.y + 0.5) { const dx = c.p.x - o.p.x, dz = c.p.z - o.p.z; if (dx * dx + dz * dz < 0.045) n++; } o.cover = n; }
  /** Rutscht eine Münze weg, verlieren die über ihr liegenden den Halt: so läuft eine kleine Lawine los */
  private undermine(o: C) { for (const c of this.l) if (!c.live && !c.gone && c.p.y > o.rest.y + 0.02 && c.p.y < o.rest.y + 0.22) { const dx = c.p.x - o.rest.x, dz = c.p.z - o.rest.z; if (dx * dx + dz * dz < 0.075) this.wake(c); } }
  private step(g: THREE.Vector3) {
    this.w.gravity = X(g); const tilt = this.tilt, dirx = g.x, dirz = g.z, dl = Math.hypot(dirx, dirz) || 1; let n = 0; this.tick++;
    for (const o of this.l) {
      if (o.gone) continue; if (!o.live) { const hold = o.grip + Math.min(3, o.cover) * 0.09; if (tilt > hold && this.r.next() < STEP * (3 + 26 * (tilt - hold))) { this.wake(o); o.b.setLinvel({ x: (dirx / dl) * 0.22, y: 0.05, z: (dirz / dl) * 0.22 }, true); } continue; }
      n++; o.p0.copy(o.p); o.q0.copy(o.q);
    }
    if (this.bump > 0.05) { const k = this.bump; for (const o of this.l) if (!o.gone && this.r.next() < (o.cover ? 0.25 : 0.8) * k) { this.wake(o); const v = o.b.linvel(); o.b.setLinvel({ x: v.x + this.r.range(-0.7, 0.7) * k, y: v.y + this.r.range(0.4, 2.3) * k, z: v.z + this.r.range(-0.7, 0.7) * k }, true); o.b.setAngvel({ x: this.r.range(-7, 7) * k, y: this.r.range(-2, 2) * k, z: this.r.range(-7, 7) * k }, true); n++; } this.bump = 0; }
    this.moving = n; if (!n) return; this.w.step(); const b = this.bed, zc = (b.z0 + b.z1) / 2;
    for (const o of this.l) if (o.live && !o.gone) {
      const t = o.b.translation(), r = o.b.rotation(), v = o.b.linvel(), a = o.b.angvel(); o.p.set(t.x, t.y, t.z); o.q.set(r.x, r.y, r.z, r.w); o.dirty = true; o.age += STEP; const s = Math.hypot(v.x, v.y, v.z), w = Math.hypot(a.x, a.y, a.z);
      if (s > 7) { const f = 7 / s; o.b.setLinvel({ x: v.x * f, y: v.y * f, z: v.z * f }, true); }
      if (t.y < b.floor - 0.25 || Math.abs(t.x) > b.x + 0.5 || t.z < b.z0 - 0.5 || t.z > b.z1 + 0.5 || t.y > this.rim + 3) { o.b.setTranslation({ x: this.r.range(-0.6, 0.6), y: this.rim + 0.3, z: zc + this.r.range(-0.7, 0.7) }, true); o.b.setLinvel({ x: 0, y: 0, z: 0 }, true); }
      if (o.rest.y > -5 && o.p.distanceToSquared(o.rest) > 0.0016) { this.undermine(o); o.rest.y = -9; }
      o.calm = s < 0.09 && w < 1.0 ? o.calm + STEP : 0; const hold = o.grip + Math.min(3, o.cover) * 0.09; if ((o.calm > 0.22 || (o.age > 3.5 && s < 0.3)) && tilt < hold + 0.04) this.still(o);
    }
  }
  /** Säcke brauchen Platz */
  private sack(n: number) { if (n === this.sacks) return; this.sacks = n; for (const c of this.sackC) this.w.removeCollider(c, false); this.sackC = []; const x = this.kind === 'pickup' ? 0.74 : 0.62; for (let i = 0; i < n; i++) this.sackC.push(this.w.createCollider(RAPIER.ColliderDesc.cylinder(0.4, 0.33).setTranslation(x, this.bed.floor + 0.4, SACK_Z(this.bed)[i]).setFriction(0.6))); }
  private inSack(x: number, z: number) { const sx = this.kind === 'pickup' ? 0.74 : 0.62; for (let i = 0; i < this.sacks; i++) if (Math.hypot(x - sx, z - SACK_Z(this.bed)[i]) < 0.42) return true; return false; }
  /** Viele auf einmal: nach den Füllhöhen der Simulation stapeln und ausserhalb des Bildes setzen lassen */
  private fill(n: number) {
    const b = this.bed, dx = (b.x * 2) / NX, dz = (b.z1 - b.z0) / NZ, W = this.hs.map((h, i) => (this.shutCell(i) ? 0 : h + 0.001)), sum = W.reduce((a, c) => a + c, 0), lay = new Array(CELLS).fill(0);
    for (let k = 0; k < n; k++) { let u = this.r.next() * sum, i = 0; while (i < CELLS - 1 && (u -= W[i]) > 0) i++; const x = -b.x + ((i % NX) + 0.5) * dx + this.r.range(-0.1, 0.1), z = b.z0 + (Math.floor(i / NX) + 0.5) * dz + this.r.range(-0.1, 0.1); this.spawn(clamp(x, -b.x + 0.17, b.x - 0.17), b.floor + this.bh[i] + 0.06 + lay[i]++ * 0.1 + this.r.range(0, 0.03), clamp(z, b.z0 + 0.17, b.z1 - 0.17), undefined, 0.35); }
    const g = new THREE.Vector3(0, -9.81, 0), t = this.tilt; this.tilt = 0; for (let k = 0; k < 110 && (k < 20 || this.moving > 6); k++) this.step(g); this.tilt = t; for (const o of this.l) { if (o.live) this.still(o); o.dim = -1; }
  }
  private shutCell(i: number) { const b = this.bed; return this.inSack(-b.x + ((i % NX) + 0.5) * ((b.x * 2) / NX), b.z0 + (Math.floor(i / NX) + 0.5) * ((b.z1 - b.z0) / NZ)); }
  /** n Münzen an der Kante freigeben, sie fliegen im Weltraum weiter */
  take(n: number, side: number): Loose[] {
    const s = [...this.l].filter((o) => !o.gone).sort((a, b) => b.p.x * side + b.p.y * 1.7 - a.p.x * side - a.p.y * 1.7).slice(0, n), m = this.root.matrixWorld, wq = this.root.getWorldQuaternion(new THREE.Quaternion()); this.owed += s.length;
    return s.map((o) => { this.undermine(o); const v = o.b.linvel(), r = { p: o.p.clone().applyMatrix4(m), q: o.q.clone().premultiply(wq), v: new THREE.Vector3(v.x, v.y, v.z).applyQuaternion(wq) }; this.drop(this.l.indexOf(o)); return r; });
  }
  /** Untere Lage: unter der beweglichen Schicht liegt fest gepackt, was über die Anzahl beweglicher Münzen hinausgeht */
  private under(total: number) {
    const rest = Math.max(0, total - this.max), b = this.bed, area = ((b.x * 2) / NX) * ((b.z1 - b.z0) / NZ), want = (rest * VOL) / area; let lo = 0, hi = 2; for (let k = 0; k < 18; k++) { const d = (lo + hi) / 2, s = this.hs.reduce((a, h) => a + Math.max(0, h - d), 0); if (s > want) lo = d; else hi = d; }
    let change = false; for (let i = 0; i < CELLS; i++) { const t = rest ? Math.max(0, this.hs[i] - lo) : 0, old = this.bh[i]; if (Math.abs(t - old) > 0.015 || (t === 0 && old > 0)) { this.bh[i] = t; change = true; } }
    if (!change) return; if (!this.base.length) for (let i = 0; i < CELLS; i++) { const y = b.floor - 0.8, o = this.w.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(-b.x + ((i % NX) + 0.5) * ((b.x * 2) / NX), y, b.z0 + (Math.floor(i / NX) + 0.5) * ((b.z1 - b.z0) / NZ))); this.w.createCollider(RAPIER.ColliderDesc.cuboid(b.x / NX, 0.8, (b.z1 - b.z0) / NZ / 2).setFriction(0.6), o); this.base.push(o); }
    this.base.forEach((o, i) => { const t = o.translation(); o.setTranslation({ x: t.x, y: b.floor - 0.8 + this.bh[i], z: t.z }, false); });
    for (const o of this.l) if (!o.live) { const i = clamp(Math.floor((o.p.x + b.x) / ((b.x * 2) / NX)), 0, NX - 1) + NX * clamp(Math.floor((o.p.z - b.z0) / ((b.z1 - b.z0) / NZ)), 0, NZ - 1); if (o.p.y < b.floor + this.bh[i] + 0.02 || o.cover === 0) { if (o.p.y < b.floor + this.bh[i] + 0.04) o.b.setTranslation({ x: o.p.x, y: b.floor + this.bh[i] + 0.06, z: o.p.z }, true); this.wake(o); } }
    let k = 0; const at = this.low.geometry.getAttribute('inst') as THREE.InstancedBufferAttribute; for (const [n, s] of this.slot.entries()) { const h = this.bh[n % CELLS]; if (h < 0.03) continue; const y = b.floor + h + s.y; if (y < b.floor) continue; D.position.set(s.x, y, s.z); D.quaternion.copy(s.q); D.scale.setScalar(COIN.s); D.updateMatrix(); this.low.setMatrixAt(k, D.matrix); at.setXY(k++, s.y > 0 ? 0.62 : 0.42, (n * 0.618) % 1); } this.low.count = k; this.low.instanceMatrix.needsUpdate = at.needsUpdate = true;
  }
  /** g: wirksame Schwerkraft im Fahrzeugraum */
  update(loose: number, strapped: number, max: number, h: string, g: THREE.Vector3, dt: number) {
    if (h !== this.key) { this.key = h; this.hs = unpack(h); } const total = loose > 0 ? Math.max(3, Math.round((loose / max) * this.full)) : 0, want = Math.min(total, this.max), sk = sacksFor(strapped); this.tilt = Math.hypot(g.x, g.z) / Math.max(4, -g.y);
    const lk = `${total}|${total > this.max ? h : ''}`; if (lk !== this.lowKey) { this.lowKey = lk; this.under(total); }
    let have = 0; for (const o of this.l) if (!o.gone) have++;
    if (sk > this.sacks) { const at = SACK_Z(this.bed), x = this.kind === 'pickup' ? 0.74 : 0.62; for (let s = this.sacks; s < sk; s++) for (const o of this.l) if (!o.gone && Math.hypot(o.p.x - x, o.p.z - at[s]) < 0.46) { o.gone = 0.001; o.to = new THREE.Vector3(x, this.bed.floor + 0.62, at[s]); o.c.setEnabled(false); have--; } }
    this.sack(sk);
    if (want - have > 25) { this.fill(want - have); have = want; this.owed = 0; }
    while (have < want) { this.spawn(clamp(this.from.x + this.r.range(-0.22, 0.22), -this.bed.x + 0.2, this.bed.x - 0.2), Math.max(this.from.y, this.rim + 0.1) + this.r.range(0, 0.35), clamp(this.from.z + this.r.range(-0.22, 0.22), this.bed.z0 + 0.2, this.bed.z1 - 0.2), T.set(this.r.range(-0.5, 0.5), -1.6, this.r.range(-0.5, 0.5)), 1.5); have++; }
    if (have > want) { const x = this.kind === 'pickup' ? 0.74 : 0.62, z = SACK_Z(this.bed)[0]; const s = this.l.filter((o) => !o.gone).sort((a, b) => b.p.y - a.p.y); for (let k = 0; k < have - want; k++) { const o = s[k]; o.gone = 0.001; if (sk) o.to = new THREE.Vector3(x, this.bed.floor + 0.62, z); o.c.setEnabled(false); this.undermine(o); } }
    this.acc = Math.min(this.acc + dt, STEP * 3); while (this.acc >= STEP) { this.acc -= STEP; this.step(g); }
    const a = this.acc / STEP; let up = false; for (let i = this.l.length - 1; i >= 0; i--) { const o = this.l[i]; if (o.gone) { o.gone += dt / 0.28; o.dirty = true; if (o.gone >= 1) this.drop(i); } }
    if (this.tick % 15 === 0) for (const o of this.l) if (o.live) this.shade(o);
    if (this.mesh.count !== this.l.length) { this.mesh.count = this.l.length; for (const o of this.l) o.dirty = true; }
    this.l.forEach((o, i) => { const dim = clamp(1 - o.cover * 0.17, 0.4, 1); if (o.dim < 0) { o.dim = dim; o.dirty = true; } else if (Math.abs(dim - o.dim) > 0.02) { o.dim += (dim - o.dim) * Math.min(1, dt * 7); o.dirty = true; } if (!o.dirty) return; if (o.live) { D.position.lerpVectors(o.p0, o.p, a); D.quaternion.slerpQuaternions(o.q0, o.q, a); } else { D.position.copy(o.p); D.quaternion.copy(o.q); o.dirty = false; } let s = COIN.s; if (o.gone) { const k = o.gone; if (o.to) D.position.lerp(o.to, k * k).y += Math.sin(k * Math.PI) * 0.35; s *= 1 - k * k; } D.scale.setScalar(s); D.updateMatrix(); this.mesh.setMatrixAt(i, D.matrix); this.attr.setXY(i, o.dim, o.seed); up = true; });
    if (up) this.mesh.instanceMatrix.needsUpdate = this.attr.needsUpdate = true; this.root.visible = this.l.length > 0;
  }
}
