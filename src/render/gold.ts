import * as THREE from 'three';
import { Rng } from '../core/rng';
import { make, solid, type Inst } from './models';
import { uber } from './uber';
import type { PileView } from '../sim/types';

const D = new THREE.Object3D(), Q = new THREE.Quaternion(), A = new THREE.Vector3();
/** Der Goldstrom: jede Wertgruppe der Simulation ist ein kleiner Schwarm Münzen. */
export class Flow {
  mesh: THREE.InstancedMesh; per: number; off: { p: THREE.Vector3; q: THREE.Quaternion; a: THREE.Vector3; s: number }[] = []; last = new Map<number, { x: number; y: number; z: number; d: number }>();
  constructor(quality: number) {
    this.per = quality > 1 ? 8 : quality > 0 ? 6 : 4; const n = 520 * this.per; this.mesh = new THREE.InstancedMesh(solid('muenze_mini'), uber({ vary: true }), n); this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false; this.mesh.count = 0;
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
/** Haufen auf der Strasse. Grösse folgt dem Betrag, ein Ring zeigt die Restzeit. */
export class Piles {
  root = new THREE.Group(); m = new Map<number, { g: Inst; ring: THREE.Mesh; s: number; y: number }>(); ringMat = new THREE.MeshBasicMaterial({ color: '#E8402F', transparent: true, opacity: 0.9, depthWrite: false });
  update(l: PileView[], dt: number) {
    const keep = new Set<number>(); for (const p of l) {
      keep.add(p.id); let e = this.m.get(p.id); if (!e) { const g = make('haufen', { fine: true }), ring = new THREE.Mesh(new THREE.BufferGeometry(), this.ringMat); ring.renderOrder = 4; this.root.add(g, ring); e = { g, ring, s: 0.2, y: p.p[1] }; this.m.set(p.id, e); }
      const fall = Math.abs(p.p[1] - e.y) / Math.max(dt, 0.004) > 1.2 && !p.pulled; e.y = p.p[1]; e.g.visible = !fall || p.age > 1.6; if (!e.g.visible) e.s = 0.3; const want = Math.min(2.1, 0.62 + Math.cbrt(p.value / 1000) * 0.62); e.s += (want - e.s) * Math.min(1, dt * 9); const sq = p.pulled ? 0.75 : 1; e.g.position.set(...p.p); e.g.position.y -= 0.08; e.g.scale.set(e.s * (2 - sq), e.s * sq, e.s * (2 - sq)); e.g.rotation.y = p.id;
      const left = Math.max(0, 1 - p.age / 8); e.ring.geometry.dispose(); e.ring.geometry = new THREE.RingGeometry(e.s * 0.86, e.s * 0.86 + 0.11, 40, 1, Math.PI / 2, -Math.PI * 2 * left); e.ring.material = this.ringMat; e.ring.position.set(p.p[0], p.p[1] + 0.02, p.p[2]); e.ring.rotation.x = -Math.PI / 2; e.ring.visible = e.g.visible && p.age > 0.5;
    }
    for (const [id, e] of this.m) if (!keep.has(id)) { this.root.remove(e.g, e.ring); e.ring.geometry.dispose(); this.m.delete(id); }
  }
}
