import * as THREE from 'three';
import { FreeCoins } from './coins';
import type { Loose } from './load';
import { merge } from './models';
import { MAT, paint, uber } from './uber';

interface P { p: THREE.Vector3; v: THREE.Vector3; r: THREE.Vector3; w: THREE.Vector3; t: number; life: number; s: number; grow: number; g: number; floor: number; rest: number }
const D = new THREE.Object3D(), rnd = (a: number, b: number) => a + (b - a) * Math.random();
class Pool {
  l: P[] = []; mesh: THREE.InstancedMesh;
  constructor(geo: THREE.BufferGeometry, readonly max: number, readonly bounce: number, shadow = true) { this.mesh = new THREE.InstancedMesh(geo, uber({ vary: true }), max); this.mesh.castShadow = shadow; this.mesh.receiveShadow = shadow; this.mesh.frustumCulled = false; this.mesh.count = 0; }
  add(p: THREE.Vector3, v: THREE.Vector3, o: Partial<P> = {}) { if (this.l.length >= this.max) this.l.shift(); this.l.push({ p: p.clone(), v: v.clone(), r: new THREE.Vector3(rnd(0, 6), rnd(0, 6), rnd(0, 6)), w: new THREE.Vector3(rnd(-9, 9), rnd(-9, 9), rnd(-9, 9)), t: 0, life: 1, s: 1, grow: 0, g: 0, floor: -99, rest: 0, ...o }); }
  step(dt: number, ground: (x: number, z: number, y: number) => number) {
    let k = 0; this.l = this.l.filter((q) => (q.t += dt) < q.life);
    for (const q of this.l) {
      if (q.rest < 0.25) {
        q.v.y -= q.g * dt; if (!q.g) q.v.multiplyScalar(1 - Math.min(1, dt * 2.6)); q.p.addScaledVector(q.v, dt);
        if (this.bounce && q.v.y < 0) { if (q.floor < -90 || Math.abs(q.v.x) + Math.abs(q.v.z) > 0.5) q.floor = ground(q.p.x, q.p.z, q.p.y); if (q.p.y < q.floor + 0.05 * q.s) { q.p.y = q.floor + 0.05 * q.s; q.v.y *= -this.bounce; q.v.x *= 0.62; q.v.z *= 0.62; q.w.multiplyScalar(0.55); if (Math.abs(q.v.y) < 0.9) { q.rest += dt; q.v.y = 0; q.r.x += (0 - Math.sin(q.r.x)) * 0.3; q.r.z += (0 - Math.sin(q.r.z)) * 0.3; } } }
        q.r.addScaledVector(q.w, dt);
      }
      const e = q.t / q.life, sc = q.grow ? q.s * (0.35 + Math.sin(Math.min(1, e * 1.05) * Math.PI) * q.grow) : q.s * Math.min(1, (1 - e) * 6); D.position.copy(q.p); D.rotation.set(q.r.x, q.r.y, q.r.z); D.scale.setScalar(Math.max(0.001, sc)); D.updateMatrix(); this.mesh.setMatrixAt(k++, D.matrix);
    }
    this.mesh.count = k; this.mesh.visible = k > 0; if (k) this.mesh.instanceMatrix.needsUpdate = true;
  }
}
const leafGeo = (m: string) => { const g = new THREE.SphereGeometry(0.1, 7, 5); g.scale(1, 0.16, 0.55); return paint(g, m); };
/** Staubballen aus mehreren weichen Kugeln, die Schattenseite unten */
const puffGeo = (m: string) => merge([[0, 0, 0, 0.36], [0.26, 0.05, 0.08, 0.25], [-0.24, 0.02, 0.12, 0.27], [0.04, 0.22, -0.06, 0.26], [0, -0.04, -0.27, 0.24], [-0.08, -0.12, 0.24, 0.22]].map(([x, y, z, r]) => { const g = new THREE.SphereGeometry(r, 14, 10); g.translate(x, y, z); return { g: paint(g, m, (_x, q) => Math.min(1, 0.86 + q * 0.35)) }; }));

export class Fx {
  root = new THREE.Group(); puff = new Pool(puffGeo('dust'), 170, 0, false); coin = new FreeCoins(320); chip = new Pool(paint(new THREE.CapsuleGeometry(0.045, 0.24, 2, 6), 'bite'), 110, 0.3); leaf = new Pool(paint(new THREE.SphereGeometry(0.09, 6, 4).scale(1, 0.25, 0.6), 'straw'), 90, 0.05, false); foliage = [new Pool(leafGeo('leaf2'), 120, 0.1, false), new Pool(leafGeo('leaf3'), 120, 0.1, false)]; clod = new Pool(paint(new THREE.IcosahedronGeometry(0.085, 1), 'soil'), 90, 0.18); drop = new Pool(paint(new THREE.SphereGeometry(0.07, 7, 5), 'spray'), 60, 0, false);
  constructor(readonly ground: (x: number, z: number, y: number) => number) { for (const q of [this.puff, this.coin, this.chip, this.leaf, this.clod, ...this.foliage, this.drop]) this.root.add(q.mesh); }
  private v = new THREE.Vector3(); private q = new THREE.Vector3();
  dust(p: THREE.Vector3 | [number, number, number], n = 3, s = 0.5, v = 1, up = 0.8) { for (let i = 0; i < n; i++) { this.q.set(rnd(-0.3, 0.3), rnd(0, 0.15), rnd(-0.3, 0.3)); Array.isArray(p) ? this.q.add(this.v.set(...p)) : this.q.add(p); this.puff.add(this.q, this.v.set(rnd(-v, v), rnd(0.2, 1) * up, rnd(-v, v)), { s: rnd(0.5, 1.1) * s, life: rnd(0.45, 0.95), grow: 0.7, w: new THREE.Vector3(rnd(-1, 1), rnd(-1, 1), rnd(-1, 1)) }); } }
  coins(p: THREE.Vector3 | [number, number, number], n: number, v: THREE.Vector3, spread = 1.6, life = 8) { for (let i = 0; i < n; i++) { this.q.set(rnd(-0.4, 0.4), rnd(-0.2, 0.4), rnd(-0.4, 0.4)); Array.isArray(p) ? this.q.add(this.v.set(...p)) : this.q.add(p); this.v.set(rnd(-spread, spread), rnd(0, spread * 1.5), rnd(-spread, spread)).add(v); this.coin.add(this.q, this.v, { life: life * rnd(0.75, 1.1) }); } }
  /** Münzen, die eben noch auf der Ladefläche lagen */
  shed(l: Loose[], v: THREE.Vector3, life = 7.5) { for (const c of l) { this.v.set(rnd(-0.9, 0.9), rnd(-0.3, 1.1), rnd(-0.9, 0.9)).add(v).add(c.v); this.coin.add(c.p, this.v, { q: c.q, life: life * rnd(0.8, 1.1) }); } }
  chips(p: [number, number, number], n = 8, s = 1) { for (let i = 0; i < n; i++) this.chip.add(this.q.set(p[0] + rnd(-0.4, 0.4), p[1] + rnd(0, 0.7), p[2] + rnd(-0.4, 0.4)), this.v.set(rnd(-2.6, 2.6), rnd(1.5, 4.5), rnd(-2.6, 2.6)), { g: 12, life: rnd(1.4, 2.6), s: s * rnd(0.7, 1.5) }); }
  /** Laub: löst sich, taumelt langsam zu Boden */
  leaves(p: [number, number, number], n: number, r: number, kind = 0) { for (let i = 0; i < n; i++) this.foliage[kind].add(this.q.set(p[0] + rnd(-r, r), p[1] + rnd(-r * 0.4, r * 0.5), p[2] + rnd(-r, r)), this.v.set(rnd(-1.6, 1.6), rnd(0.2, 2.2), rnd(-1.6, 1.6)), { g: 3.2, life: rnd(1.4, 2.8), s: rnd(0.6, 1.3) }); }
  /** Erdklumpen fliegen über die Schulter */
  clods(p: [number, number, number], n = 8) { for (let i = 0; i < n; i++) this.clod.add(this.q.set(p[0] + rnd(-0.25, 0.25), p[1] + rnd(0, 0.3), p[2] + rnd(-0.25, 0.25)), this.v.set(rnd(-2.2, 2.2), rnd(2.2, 5), rnd(-2.2, 2.2)), { g: 13, life: rnd(1.6, 3), s: rnd(0.5, 1.5) }); }
  straw(p: [number, number, number], n = 3) { for (let i = 0; i < n; i++) this.leaf.add(this.q.set(p[0] + rnd(-1, 1), p[1] + rnd(0.2, 1.4), p[2] + rnd(-1, 1)), this.v.set(rnd(-2, 2), rnd(1, 3.5), rnd(-2, 2)), { g: 6, life: rnd(1, 2), s: rnd(0.8, 1.6) }); }
  splash(p: [number, number, number], n = 8) { for (let i = 0; i < n; i++) this.drop.add(this.q.set(...p), this.v.set(rnd(-2, 2), rnd(2, 4), rnd(-2, 2)), { g: 10, life: rnd(0.5, 0.9) }); }
  /** Deko-Münzen in der Nähe fliegen zurück an Bord */
  suck(p: [number, number, number], to: THREE.Vector3, r = 3) { let n = 0; for (const c of this.coin.l) if (c.p.distanceTo(this.q.set(...p)) < r && n < 40) { c.mode = 'air'; c.t = Math.max(c.t, c.life - 0.45); c.g = 0; c.v.copy(to).sub(c.p).multiplyScalar(2.6).add(this.v.set(0, 3, 0)); c.floor = -999; n++; } return n; }
  step(dt: number) { for (const q of [this.puff, this.coin, this.chip, this.leaf, this.clod, ...this.foliage, this.drop]) q.step(dt, this.ground); }
  clear() { for (const q of [this.puff, this.coin, this.chip, this.leaf, this.clod, ...this.foliage, this.drop]) q.l = []; }
}
void MAT;
