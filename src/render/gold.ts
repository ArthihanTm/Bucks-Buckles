import * as THREE from 'three';
import { Rng } from '../core/rng';
import { coinMesh } from './coins';
import { make, type Inst } from './models';
import type { PileView } from '../sim/types';

const D = new THREE.Object3D(), Q = new THREE.Quaternion(), A = new THREE.Vector3();
/** Der Goldstrom: jede Wertgruppe der Simulation ist ein kleiner Schwarm Münzen. */
export class Flow {
  mesh: THREE.InstancedMesh; per: number; off: { p: THREE.Vector3; q: THREE.Quaternion; a: THREE.Vector3; s: number }[] = []; last = new Map<number, { x: number; y: number; z: number; d: number }>();
  constructor(quality: number) {
    this.per = quality > 1 ? 8 : quality > 0 ? 6 : 4; const n = 520 * this.per; this.mesh = coinMesh('muenze_mini', n);
    const r = new Rng(4); for (let i = 0; i < 97; i++) { const a = r.range(0, 6.28), d = Math.sqrt(r.next()) * 0.34; this.off.push({ p: new THREE.Vector3(Math.cos(a) * d, r.range(-0.12, 0.2), Math.sin(a) * d), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-0.9, 0.9), r.range(0, 6.3), r.range(-0.9, 0.9))), a: new THREE.Vector3(r.range(-1, 1), r.range(-1, 1), r.range(-1, 1)).normalize(), s: r.range(0.86, 1.08) }); }
  }
  /** gold: [id, x, y, z, …] */
  update(gold: number[]) {
    let k = 0; const now = new Map<number, { x: number; y: number; z: number; d: number }>(), n = Math.min(520, gold.length / 4);
    for (let g = 0; g < n; g++) {
      const id = gold[g * 4], x = gold[g * 4 + 1], y = gold[g * 4 + 2], z = gold[g * 4 + 3], l = this.last.get(id), step = l ? Math.hypot(x - l.x, y - l.y, z - l.z) : 0, d = (l?.d ?? 0) + Math.min(step, 0.5); now.set(id, { x, y, z, d });
      for (let i = 0; i < this.per; i++) { const o = this.off[(id * 5 + i * 13) % 97]; D.position.set(x + o.p.x, y + o.p.y + Math.abs(Math.sin(d * 2.4 + i * 1.7)) * 0.07, z + o.p.z); D.quaternion.copy(Q.setFromAxisAngle(o.a, d * 2.6 + i)).multiply(o.q); D.scale.setScalar(o.s); D.updateMatrix(); this.mesh.setMatrixAt(k++, D.matrix); }
    }
    this.last = now; this.mesh.count = k; this.mesh.visible = k > 0; if (k) this.mesh.instanceMatrix.needsUpdate = true;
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
/** Haufen auf der Strasse: so viele Münzen, wie der Betrag hergibt. Ein Ring zeigt die Restzeit. */
const SLOTS = (() => { const r = new Rng(9), l: { x: number; y: number; z: number; q: THREE.Quaternion; s: number }[] = []; let k = 0; for (let lay = 0; k < 90; lay++) for (let i = 0; i < Math.max(3, 34 - lay * 9); i++, k++) { const a = i * 2.4 + lay, d = Math.sqrt((i + 0.5) / 34) * 0.98; l.push({ x: Math.cos(a) * d, z: Math.sin(a) * d, y: 0.05 + lay * 0.085 + r.range(0, 0.02), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(r.range(-1, 1) * (lay ? 0.28 : 0.1), r.range(0, 6.3), r.range(-1, 1) * (lay ? 0.28 : 0.1))), s: r.next() }); } return l.sort((p, q) => Math.hypot(p.x, p.z) + p.y * 2.3 - Math.hypot(q.x, q.z) - q.y * 2.3); })();
export class Piles {
  root = new THREE.Group(); mesh = coinMesh('muenze_mittel', 420); m = new Map<number, { ring: THREE.Mesh; s: number; y: number; q: THREE.Quaternion }>(); ringMat = new THREE.MeshBasicMaterial({ color: '#E8402F', transparent: true, opacity: 0.9, depthWrite: false });
  constructor() { this.root.add(this.mesh); }
  /** per: so viele Dollar ist eine Münze im Bild wert */
  update(l: PileView[], dt: number, per: number) {
    const keep = new Set<number>(); let k = 0; for (const p of l) {
      keep.add(p.id); let e = this.m.get(p.id); if (!e) { const ring = new THREE.Mesh(new THREE.BufferGeometry(), this.ringMat); ring.renderOrder = 4; this.root.add(ring); e = { ring, s: 0.2, y: p.p[1], q: new THREE.Quaternion().setFromAxisAngle(A.set(0, 1, 0), p.id * 1.7) }; this.m.set(p.id, e); }
      const fall = Math.abs(p.p[1] - e.y) / Math.max(dt, 0.004) > 1.2 && !p.pulled; e.y = p.p[1]; const on = !fall || p.age > 1.6; if (!on) e.s = 0.25; e.s += (1 - e.s) * Math.min(1, dt * 9); const n = Math.min(90, Math.max(5, Math.round(p.value / per))), R = Math.max(...SLOTS.slice(0, n).map((q) => Math.hypot(q.x, q.z))) + 0.16;
      if (on) for (let i = 0; i < n && k < 420; i++) { const s = SLOTS[i]; A.set(s.x * e.s, s.y * (p.pulled ? 0.7 : 1) * e.s, s.z * e.s).applyQuaternion(e.q); D.position.set(p.p[0] + A.x, p.p[1] + A.y - 0.06, p.p[2] + A.z); D.quaternion.copy(e.q).multiply(s.q); D.scale.setScalar(0.9 * Math.min(1, e.s * 1.3)); D.updateMatrix(); this.mesh.setMatrixAt(k, D.matrix); this.mesh.geometry.getAttribute('inst').setXY(k++, 1, s.s); }
      const left = Math.max(0, 1 - p.age / 8), W = Math.max(0.55, R); e.ring.geometry.dispose(); e.ring.geometry = new THREE.RingGeometry(W + 0.05, W + 0.16, 40, 1, Math.PI / 2, -Math.PI * 2 * left); e.ring.material = this.ringMat; e.ring.position.set(p.p[0], p.p[1] + 0.02, p.p[2]); e.ring.rotation.x = -Math.PI / 2; e.ring.visible = on && p.age > 0.5;
    }
    this.mesh.count = k; this.mesh.visible = k > 0; if (k) this.mesh.instanceMatrix.needsUpdate = this.mesh.geometry.getAttribute('inst').needsUpdate = true;
    for (const [id, e] of this.m) if (!keep.has(id)) { this.root.remove(e.ring); e.ring.geometry.dispose(); this.m.delete(id); }
  }
}
