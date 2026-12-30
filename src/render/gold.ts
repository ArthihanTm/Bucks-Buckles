import * as THREE from 'three';
import { clamp } from '../core/math';
import { Rng } from '../core/rng';
import { coinMesh } from './coins';
import haufen from './haufen.json';
import { make, type Inst } from './models';
import type { PileView } from '../sim/types';

const D = new THREE.Object3D(), Q = new THREE.Quaternion(), A = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), FLAT = new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2);
/** Der Goldstrom: jede Wertgruppe der Simulation ist ein kleiner Schwarm Münzen. */
export class Flow {
  mesh: THREE.InstancedMesh; near: THREE.InstancedMesh; reach: number; per: number; off: { p: THREE.Vector3; q: THREE.Quaternion; a: THREE.Vector3; s: number }[] = []; last = new Map<number, { x: number; y: number; z: number; d: number }>();
  constructor(quality: number) {
    this.per = quality > 1 ? 8 : quality > 0 ? 6 : 4; const n = 520 * this.per; this.mesh = coinMesh('muenze_mini', n);
    this.near = coinMesh('muenze_mittel', [110, 420, 800][Math.min(2, quality)]); this.reach = [5, 13, 17][Math.min(2, quality)] ** 2; this.mesh.add(this.near); // mit Rillen, was im Blickfeld der Mannschaft liegt
    const r = new Rng(4); for (let i = 0; i < 97; i++) { const a = r.range(0, 6.28), d = Math.sqrt(r.next()) * 0.34; this.off.push({ p: new THREE.Vector3(Math.cos(a) * d, r.range(-0.12, 0.2), Math.sin(a) * d), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-0.9, 0.9), r.range(0, 6.3), r.range(-0.9, 0.9))), a: new THREE.Vector3(r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)).normalize(), s: r.range(0.86, 1.08) }); }
  }
  /** gold: [id, x, y, z, …]. eye: Kamera */
  update(gold: number[], eye: THREE.Vector3) {
    let k = 0, c = 0; const most = this.near.instanceMatrix.count; const now = new Map<number, { x: number; y: number; z: number; d: number }>(), n = Math.min(520, gold.length / 4);
    for (let g = 0; g < n; g++) {
      const id = gold[g * 4], x = gold[g * 4 + 1], y = gold[g * 4 + 2], z = gold[g * 4 + 3], l = this.last.get(id), step = l ? Math.hypot(x - l.x, y - l.y, z - l.z) : 0, d = (l?.d ?? 0) + Math.min(step, 0.5); now.set(id, { x, y, z, d }); const close = (x - eye.x) ** 2 + (y - eye.y) ** 2 + (z - eye.z) ** 2 < this.reach;
      for (let i = 0; i < this.per; i++) { const o = this.off[(id * 5 + i * 13) % 97]; D.position.set(x + o.p.x, y + o.p.y + Math.abs(Math.sin(d * 2.4 + i * 1.7)) * 0.07, z + o.p.z); D.quaternion.copy(Q.setFromAxisAngle(o.a, d * 2.6 + i)).multiply(o.q); D.scale.setScalar(o.s); D.updateMatrix(); if (close && c < most) this.near.setMatrixAt(c++, D.matrix); else this.mesh.setMatrixAt(k++, D.matrix); }
    }
    this.near.count = c; this.near.visible = c > 0; if (c) this.near.instanceMatrix.needsUpdate = true;
    this.last = now; this.mesh.count = k; this.mesh.visible = k + c > 0; if (k) this.mesh.instanceMatrix.needsUpdate = true;
  }
}
/** Einzelne Probemünze mit Spur */
export class Coin {
  g: Inst; trail: THREE.InstancedMesh; pts: THREE.Vector3[] = []; t = 0; rest = 0;
  constructor() { this.g = make('muenze_fein', { fine: true }); this.g.scale.setScalar(1.25); this.trail = new THREE.InstancedMesh(new THREE.SphereGeometry(0.045, 8, 6), new THREE.MeshBasicMaterial({ color: '#FFC23A', transparent: true, opacity: 0.75, depthWrite: false }), 70); this.trail.frustumCulled = false; this.trail.count = 0; }
  update(p: [number, number, number] | null, state: string, dt: number) {
    this.g.visible = !!p; if (!p) { this.pts.length = 0; this.trail.count = 0; return; }
    A.set(...p); const v = A.distanceTo(this.g.position) / Math.max(dt, 0.001); this.t += dt * Math.min(v, 14) * 1.2; this.g.position.copy(A);
    if (state === 'miss') { this.g.rotation.set(0.12, this.t, 0.1); } else this.g.rotation.set(this.t * 3, this.t * 0.7, state === 'air' ? this.t * 4 : 1.2);
    if (state === 'roll' && (!this.pts.length || this.pts[this.pts.length - 1].distanceTo(A) > 0.32)) { this.pts.push(A.clone()); if (this.pts.length > 70) this.pts.shift(); } if (state === 'air') this.pts.length = 0;
    this.pts.forEach((q, i) => { D.position.copy(q); D.quaternion.identity(); D.scale.setScalar(0.35 + (0.9 * i) / this.pts.length); D.updateMatrix(); this.trail.setMatrixAt(i, D.matrix); }); this.trail.count = this.pts.length; this.trail.instanceMatrix.needsUpdate = true;
  }
}
/** Haufen auf der Strasse: so viele Münzen, wie der Betrag hergibt. Die Lagen stammen aus echtem Fallen (tools/haufen.ts), verdeckte Münzen sind dunkler. Ein Ring zeigt die Restzeit. */
const SLOTS = (haufen as number[][]).map(([x, y, z, a, b, c, d], i) => ({ x, y, z, q: new THREE.Quaternion(a, b, c, d), s: (i * 0.618) % 1, over: (haufen as number[][]).flatMap((o, j) => (j > i && o[1] > y && Math.hypot(o[0] - x, o[2] - z) < 0.2 ? [j] : [])) }));
export class Piles {
  root = new THREE.Group(); mesh = coinMesh('muenze_mittel', 420); m = new Map<number, { ring: THREE.Mesh; s: number; y: number; q: THREE.Quaternion; lay: THREE.Quaternion }>(); ringMat = new THREE.MeshBasicMaterial({ color: '#E8402F', transparent: true, opacity: 0.9, depthWrite: false });
  constructor() { this.root.add(this.mesh); }
  /** per: so viele Dollar ist eine Münze im Bild wert. ground: Bodenhöhe, der Haufen legt sich an die Fahrbahn an. */
  update(l: PileView[], dt: number, per: number, ground: (x: number, z: number, y: number) => number) {
    const keep = new Set<number>(); let k = 0; for (const p of l) {
      keep.add(p.id); let e = this.m.get(p.id); if (!e) { const ring = new THREE.Mesh(new THREE.BufferGeometry(), this.ringMat); ring.renderOrder = 4; this.root.add(ring); e = { ring, s: 0.2, y: p.p[1], q: new THREE.Quaternion().setFromAxisAngle(A.set(0, 1, 0), p.id * 1.7), lay: new THREE.Quaternion() }; this.m.set(p.id, e); }
      const fall = Math.abs(p.p[1] - e.y) / Math.max(dt, 0.004) > 1.2 && !p.pulled; e.y = p.p[1]; const on = !fall || p.age > 1.6; if (!on) e.s = 0.25; if (e.s < 0.9) { const [x, y, z] = p.p, f = (dx: number, dz: number) => clamp(ground(x + dx, z + dz, y + 0.5) - ground(x - dx, z - dz, y + 0.5), -0.5, 0.5); e.lay.setFromUnitVectors(Y, A.set(-f(0.5, 0), 1, -f(0, 0.5)).normalize()); e.q.setFromAxisAngle(Y, p.id * 1.7).premultiply(e.lay); } e.s += (1 - e.s) * Math.min(1, dt * 9); const n = Math.min(90, Math.max(7, Math.round((p.value / per) * 1.5))), R = Math.max(...SLOTS.slice(0, n).map((q) => Math.hypot(q.x, q.z))) + 0.16;
      if (on) for (let i = 0; i < n && k < 420; i++) { const s = SLOTS[i]; A.set(s.x * e.s, s.y * (p.pulled ? 0.8 : 1) * e.s, s.z * e.s).applyQuaternion(e.q); D.position.set(p.p[0] + A.x, p.p[1] + A.y - 0.01, p.p[2] + A.z); D.quaternion.copy(e.q).multiply(s.q); D.scale.setScalar(0.9 * Math.min(1, e.s * 1.3)); D.updateMatrix(); this.mesh.setMatrixAt(k, D.matrix); this.mesh.geometry.getAttribute('inst').setXY(k++, clamp(1 - s.over.filter((j) => j < n).length * 0.16, 0.4, 1), s.s); }
      const left = Math.max(0, 1 - p.age / 8), W = Math.max(0.55, R); e.ring.geometry.dispose(); e.ring.geometry = new THREE.RingGeometry(W + 0.05, W + 0.16, 40, 1, Math.PI / 2, -Math.PI * 2 * left); e.ring.material = this.ringMat; e.ring.position.set(p.p[0], p.p[1] + 0.02, p.p[2]); e.ring.quaternion.copy(e.lay).multiply(FLAT); e.ring.visible = on && p.age > 0.5;
    }
    this.mesh.count = k; this.mesh.visible = k > 0; if (k) this.mesh.instanceMatrix.needsUpdate = this.mesh.geometry.getAttribute('inst').needsUpdate = true;
    for (const [id, e] of this.m) if (!keep.has(id)) { this.root.remove(e.ring); e.ring.geometry.dispose(); this.m.delete(id); }
  }
}
