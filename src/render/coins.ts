import * as THREE from 'three';
import { solid } from './models';
import { uber } from './uber';

const DISC = new THREE.CylinderGeometry(0.168, 0.168, 0.1, 10), DARK = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false }), AT = new THREE.Vector3(), EYE = new THREE.Vector3();
/** Münzen als Instanzen. inst: Verschattung durch Nachbarn und eine feste Zufallszahl je Münze, damit die Färbung beim Rutschen nicht wandert. */
export function coinMesh(model: string, n: number, shadow = true, close = '', reach = 5.5) {
  const a = new THREE.InstancedBufferAttribute(new Float32Array(n * 2).fill(1), 2); a.setUsage(THREE.DynamicDrawUsage); for (let i = 0; i < n; i++) a.setY(i, (i * 0.618) % 1);
  const shape = (name: string) => { const src = solid(name), g = new THREE.BufferGeometry(); for (const k of ['position', 'normal', 'am']) g.setAttribute(k, src.getAttribute(k)); g.setIndex(src.index); g.boundingSphere = src.boundingSphere; g.setAttribute('inst', a); return g; }, g = shape(model);
  const m = new THREE.InstancedMesh(g, uber({ coin: true, fine: true }), n); m.instanceMatrix.setUsage(THREE.DynamicDrawUsage); m.receiveShadow = true; m.frustumCulled = false; m.count = 0;
  if (close) { const fine = shape(close); m.onBeforeRender = (_r, _s, cam) => { m.geometry = AT.setFromMatrixPosition(m.matrixWorld).distanceTo(EYE.setFromMatrixPosition(cam.matrixWorld)) < reach ? fine : g; }; } // Prägung bis ins Letzte nur aus der Nähe
  // Schatten wirft eine schlichte Scheibe: gleiche Lage, ein Fünfzigstel der Dreiecke
  if (shadow) { const s = new THREE.InstancedMesh(DISC, DARK, n); s.instanceMatrix = m.instanceMatrix; s.castShadow = true; s.frustumCulled = false; Object.defineProperty(s, 'count', { get: () => m.count }); m.add(s); }
  return m;
}

interface F { p: THREE.Vector3; v: THREE.Vector3; q: THREE.Quaternion; w: THREE.Vector3; t: number; life: number; s: number; g: number; floor: number; mode: 'air' | 'roll' | 'spin' | 'rest'; hop: number; turn: number; k: number; seed: number; up: THREE.Vector3 }
const D = new THREE.Object3D(), Q = new THREE.Quaternion(), A = new THREE.Vector3(), B = new THREE.Vector3(), Y = new THREE.Vector3(0, 1, 0), R = 0.153, H = 0.047, rnd = (a: number, b: number) => a + (b - a) * Math.random();
/** Freie Münzen auf der Strasse: fallen, prallen ab, laufen auf der Kante aus und kreiseln sich flach. Reine Zierde, der Betrag liegt in den Haufen der Simulation. */
export class FreeCoins {
  l: F[] = []; mesh: THREE.InstancedMesh; attr: THREE.InstancedBufferAttribute;
  constructor(readonly max: number) { this.mesh = coinMesh('muenze_mittel', max); this.attr = this.mesh.geometry.getAttribute('inst') as THREE.InstancedBufferAttribute; }
  add(p: THREE.Vector3, v: THREE.Vector3, o: Partial<F> = {}) { if (this.l.length >= this.max) this.l.shift(); this.l.push({ p: p.clone(), v: v.clone(), q: new THREE.Quaternion().setFromEuler(new THREE.Euler(rnd(0, 6), rnd(0, 6), rnd(0, 6))), w: new THREE.Vector3(rnd(-9, 9), rnd(-4, 4), rnd(-9, 9)), t: 0, life: 8, s: 1, g: 14, floor: -99, mode: 'air', hop: 0, turn: rnd(-1.6, 1.6), k: 0, seed: Math.random(), up: Y.clone(), ...o }); }
  step(dt: number, ground: (x: number, z: number, y: number) => number) {
    this.l = this.l.filter((c) => (c.t += dt) < c.life); let i = 0; for (const c of this.l) {
      if (c.mode === 'air') this.fly(c, dt, ground); else if (c.mode === 'roll') this.roll(c, dt, ground); else if (c.mode === 'spin') this.settle(c, dt);
      const e = Math.min(1, ((c.life - c.t) / c.life) * 8); D.position.copy(c.p); D.quaternion.copy(c.q); D.scale.setScalar(Math.max(0.001, c.s * 0.9 * e)); D.updateMatrix(); this.mesh.setMatrixAt(i, D.matrix); this.attr.setXY(i++, 1, c.seed);
    }
    this.mesh.count = i; this.mesh.visible = i > 0; if (i) this.mesh.instanceMatrix.needsUpdate = this.attr.needsUpdate = true;
  }
  private turnBy(c: F, w: THREE.Vector3, dt: number) { const s = w.length() * dt; if (s > 1e-5) c.q.premultiply(Q.setFromAxisAngle(A.copy(w).normalize(), s)).normalize(); }
  private fly(c: F, dt: number, ground: (x: number, z: number, y: number) => number) {
    c.v.y -= c.g * dt; if (!c.g) c.v.multiplyScalar(1 - Math.min(1, dt * 2.6)); c.p.addScaledVector(c.v, dt); this.turnBy(c, c.w, dt); if (c.v.y > 0 || c.floor === -999) return;
    c.floor = ground(c.p.x, c.p.z, c.p.y); const n = B.copy(Y).applyQuaternion(c.q), reach = H * Math.abs(n.y) + R * Math.sqrt(Math.max(0, 1 - n.y * n.y)); if (c.p.y > c.floor + reach) return; // tiefster Punkt der gekippten Scheibe
    c.p.y = c.floor + reach; const flat = Math.hypot(c.v.x, c.v.z), hit = -c.v.y; c.hop++; c.v.y = hit * (0.42 - Math.min(0.2, c.hop * 0.07)); c.v.x *= 0.72; c.v.z *= 0.72; c.w.set(c.w.z * 0.3 + rnd(-5, 5), rnd(-3, 3), rnd(-5, 5)).multiplyScalar(Math.min(1, hit / 4));
    if (hit > 1.5 && c.hop < 5) return; c.v.y = 0;
    if (flat > 1.3 && Math.abs(n.y) < 0.75) { c.mode = 'roll'; c.k = 0; } else { c.mode = 'spin'; c.k = 0; c.up.copy(Y).multiplyScalar(n.y < 0 ? -1 : 1); this.normal(c, ground); }
  }
  private normal(c: F, ground: (x: number, z: number, y: number) => number) { const e = 0.35, y = c.p.y + 0.3, dx = ground(c.p.x + e, c.p.z, y) - ground(c.p.x - e, c.p.z, y), dz = ground(c.p.x, c.p.z + e, y) - ground(c.p.x, c.p.z - e, y), s = c.up.y < 0 ? -1 : 1; if (Math.abs(dx) < 0.6 && Math.abs(dz) < 0.6) c.up.set(-dx / (2 * e), 1, -dz / (2 * e)).normalize().multiplyScalar(s); }
  /** Auf der Kante: Achse quer zur Fahrt, immer engerer Bogen, dann Umfallen */
  private roll(c: F, dt: number, ground: (x: number, z: number, y: number) => number) {
    const sp = Math.hypot(c.v.x, c.v.z), ang = (c.turn * dt) / Math.max(0.5, sp * 0.45), cs = Math.cos(ang), sn = Math.sin(ang), vx = c.v.x * cs - c.v.z * sn, vz = c.v.x * sn + c.v.z * cs, f = Math.max(0, 1 - dt * 0.55); c.v.set(vx * f, 0, vz * f); c.p.addScaledVector(c.v, dt); c.floor = ground(c.p.x, c.p.z, c.p.y + 0.2); if (c.floor < c.p.y - R - 0.4) { c.mode = 'air'; c.hop = 2; return; }
    c.k += (sp / R) * dt; const lean = -Math.sign(c.turn) * Math.min(0.75, Math.abs(c.turn) * 0.12 + 0.35 / Math.max(0.5, sp)), side = A.set(c.v.z, 0, -c.v.x).normalize(), fwd = B.set(c.v.x, 0, c.v.z).normalize(); side.applyQuaternion(Q.setFromAxisAngle(fwd, lean)); c.q.setFromUnitVectors(Y, side); c.q.premultiply(Q.setFromAxisAngle(side, c.k)); c.p.y = c.floor + R * Math.cos(lean) + H * Math.abs(Math.sin(lean));
    if (sp < 0.75) { c.mode = 'spin'; c.up.copy(Y).multiplyScalar(B.copy(Y).applyQuaternion(c.q).y < 0 ? -1 : 1); this.normal(c, ground); c.k = 0; }
  }
  /** Letztes Kreiseln wie eine Münze auf dem Tisch */
  private settle(c: F, dt: number) {
    c.k += dt; c.v.multiplyScalar(Math.max(0, 1 - dt * 5)); c.p.addScaledVector(c.v, dt); const n = A.copy(Y).applyQuaternion(c.q), off = n.angleTo(c.up); const to = Q.setFromUnitVectors(n, c.up); const step = new THREE.Quaternion().slerp(to, 1 - Math.exp(-dt * 6.5)); c.q.premultiply(step); if (off > 0.05) c.q.premultiply(Q.setFromAxisAngle(c.up, dt * 9 * Math.min(1, off * 2.2) * Math.sign(c.turn)));
    c.p.y += (c.floor + H * Math.cos(off) + R * Math.sin(Math.min(off, Math.PI - off)) - c.p.y) * Math.min(1, dt * 20); c.q.normalize(); if (off < 0.02 || c.k > 1.4) { c.q.premultiply(Q.setFromUnitVectors(A.copy(Y).applyQuaternion(c.q), c.up)); c.p.y = c.floor + H; c.mode = 'rest'; }
  }
}
