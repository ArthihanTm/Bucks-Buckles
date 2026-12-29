import * as THREE from 'three';
import { SIDEBOARDS, VEHICLES, type UpgradeId } from '../config';
import { clamp, smooth } from '../core/math';
import { Rng } from '../core/rng';
import type { CarView } from '../sim/types';
import { make, solid, type Inst } from './models';
import { MAT, paint, uber } from './uber';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), D = new THREE.Object3D();
/** Radstand, Spur, Radgrösse und Radmodell je Bild */
const WHEELS: Record<string, { b: number; t: number; f: [string, number]; r: [string, number] }> = {
  pickup: { b: 3.9, t: 2.3, f: ['rad', 0.52], r: ['rad', 0.52] }, van: { b: 3.1, t: 2.1, f: ['rad_van', 0.48], r: ['rad_van', 0.48] }, streife: { b: 2.3, t: 1.8, f: ['rad_klein', 0.42], r: ['rad_klein', 0.42] },
  car: { b: 2.3, t: 1.8, f: ['rad_klein', 0.42], r: ['rad_klein', 0.42] }, tractor: { b: 2.0, t: 1.45, f: ['rad_klein', 0.42], r: ['rad_trak', 0.85] }, bus: { b: 3.9, t: 2.1, f: ['rad', 0.52], r: ['rad', 0.52] },
};
export class Car {
  root = new THREE.Group(); body = new THREE.Group(); m: Inst; wheels: { g: THREE.Group; r: number; front: boolean; i: number; x: number }[] = []; sx = 0; pitch = 0; roll = 0; pv = 0; rv = 0; cap = { x: 0, v: 0 }; t = 0; seen = 0; squash = 0; hz: number;
  constructor(readonly model: string, ups: UpgradeId[] = []) {
    this.m = make(model, { fine: true }); this.body.add(this.m); this.root.add(this.body); const w = WHEELS[model] ?? WHEELS.car;
    const spec = VEHICLES[model as 'pickup']; this.hz = spec?.springHz ?? 0;
    for (const [i, [front, s]] of ([[true, -1], [true, 1], [false, -1], [false, 1]] as [boolean, number][]).entries()) { const [n, r] = front ? w.f : w.r, g = make(n, { fine: true }); if (s < 0) g.children.forEach((c) => (c.rotation.y = Math.PI)); const h = new THREE.Group(); h.add(g); h.rotation.order = 'YXZ'; h.position.set((s * w.t) / 2, r, ((front ? -1 : 1) * w.b) / 2 + (model === 'tractor' && !front ? -0.2 : 0)); this.root.add(h); this.wheels.push({ g: h, r, front, i, x: s }); }
    if (this.m.parts.bordwand) this.m.parts.bordwand.visible = this.m.parts.klappe.visible = ups.includes('sideboards');
    for (const n of ['gurt1', 'gurt2']) if (this.m.parts[n]) this.m.parts[n].visible = false;
  }
  lid = 0; lidV = 0;
  /** Ladeklappe: hängt beim Beladen herunter und schlägt vor der Fahrt mit Nachwippen zu */
  flap(open: boolean, dt: number, now = false) { const p = this.m.parts.klappe, to = open ? -2.75 : 0; if (!p) return; if (now) { this.lid = to; this.lidV = 0; } this.lidV += ((to - this.lid) * 120 - this.lidV * 9) * Math.min(dt, 0.033); this.lid += this.lidV * Math.min(dt, 0.033); if (this.lid > 0.12) { this.lid = 0.12; this.lidV *= -0.4; } p.rotation.z = this.lid; }
  pop = [0, 0];
  /** Verzurrte Säcke: erscheinen mit einem Schnallenklick und wackeln mit der Ladung */
  straps(strapped: number, sx: number, sz: number, dt: number) { for (const [i, n] of ['gurt1', 'gurt2'].entries()) { const g = this.m.parts[n], b = this.m.parts[n + 'schnalle']; if (!g) continue; const on = strapped > i * 6000; if (on && !g.visible) this.pop[i] = 1; g.visible = on; this.pop[i] = Math.max(0, this.pop[i] - dt * 1.7); const k = this.pop[i], q = Math.sin(k * 16) * k * 0.3; g.scale.set(1 + q, 1 - q, 1 + q); g.rotation.set(sz * 0.05, 0, -sx * 0.07); if (b) b.scale.setScalar(1 + Math.max(0, k - 0.35) * 1.1); } }
  /** amt: Übertreibung von Wanken und Nicken */
  update(v: CarView, dt: number, amt = 1, ax = 0, az = 0) {
    this.t += dt; const T = this.t; this.root.position.set(...v.p); this.root.quaternion.set(...v.q);
    this.rv += ((clamp(ax * 0.010, -0.11, 0.11) * amt - this.roll) * 95 - this.rv * 9) * dt; this.roll += this.rv * dt; this.pv += ((clamp(-az * 0.006, -0.06, 0.06) * amt - this.pitch) * 95 - this.pv * 10) * dt; this.pitch += this.pv * dt;
    this.squash += (0 - this.squash) * Math.min(1, dt * 7); const sq = Math.sin(this.squash * 9) * this.squash * 0.06;
    this.body.rotation.set(this.pitch, 0, -this.roll); this.body.scale.set(1 + sq * 0.6, 1 - sq, 1 + sq * 0.4); this.body.position.y = Math.sin(T * 31) * 0.004 * (v.kind === 'pickup' ? 1.6 : 1);
    const w0 = 2 * Math.PI * this.hz, rest = this.hz ? 1 + 9.81 / (w0 * w0) : 1;
    for (const w of this.wheels) { const c = v.comp[w.i] ?? 0, y = this.hz ? 1 - (rest - c) + w.r : w.r; w.g.position.y += (y - w.g.position.y) * Math.min(1, dt * 30); w.g.rotation.set(0, w.front ? -v.steer * 1.0 : 0, w.x * (0.05 + c * 0.35)); const sp = w.g.children[0]; sp.rotation.x = -(v.spin[w.i] ?? 0); }
    const p = this.m.parts; if (p.lenkrad) p.lenkrad.rotation.z = -v.steer * 2.6;
    if (p.muetze) { const lim = clamp(this.cap.x, -1, 1); this.cap.v += ((clamp(az * 0.03, -0.5, 0.5) - this.cap.x) * 40 - this.cap.v * 4) * dt; this.cap.x += this.cap.v * dt; p.muetze.rotation.x = -lim * 0.7; p.muetze.position.z = p.muetze.userData.z ??= p.muetze.position.z; p.muetze.position.z -= Math.max(0, lim) * 0.8; p.muetze.rotation.z = -this.roll * 2.2; }
    if (p.blaulichtL) { const on = Math.sin(T * 13) > 0; p.blaulichtL.scale.setScalar(on ? 1.35 : 0.8); p.blaulichtR.scale.setScalar(on ? 0.8 : 1.35); }
    if (p.lampeL) for (const n of ['lampeL', 'lampeR']) p[n].scale.setScalar(v.brake ? 1.28 : 1);
  }
}

/** Die lose Ladung als weicher Haufen mit Münzen darauf. Neigt sich mit dem Schwerpunkt der Schüttung. */
export class Heap {
  root = new THREE.Group(); mesh: THREE.Mesh; coins: THREE.InstancedMesh; nx = 14; nz = 20; bed; rim: number; pts: { u: number; w: number; e: THREE.Euler; q: THREE.Quaternion; k: number }[] = []; f = 0; key = ''; bump = 0; seed: number[] = []; strapped = 0;
  constructor(readonly kind: 'pickup' | 'van', ups: UpgradeId[], quality: number) {
    this.bed = VEHICLES[kind].bed; this.rim = this.bed.rim + (kind === 'pickup' && ups.includes('sideboards') ? SIDEBOARDS.rimExtra : 0);
    const g = new THREE.PlaneGeometry(1, 1, this.nx, this.nz); g.rotateX(-Math.PI / 2); paint(g, 'goldfill', 0.7); this.mesh = new THREE.Mesh(g, uber({ fine: true })); this.mesh.castShadow = this.mesh.receiveShadow = true; this.mesh.frustumCulled = false;
    const r = new Rng(77), n = quality > 1 ? 620 : quality > 0 ? 420 : 240; for (let i = 0; i < n; i++) { const u = r.range(-1, 1), w = r.range(-1, 1); this.pts.push({ u, w, e: new THREE.Euler(r.range(-0.5, 0.5), r.range(0, 6.3), r.range(-0.5, 0.5)), q: new THREE.Quaternion(), k: i / n }); const p = this.pts[i]; p.q.setFromEuler(p.e); }
    for (let i = 0; i < 400; i++) this.seed.push(r.range(-1, 1));
    this.coins = new THREE.InstancedMesh(solid('muenze'), uber({ vary: true }), n); this.coins.castShadow = this.coins.receiveShadow = true; this.coins.frustumCulled = false; this.root.add(this.mesh, this.coins);
  }
  /** Oberfläche in Fahrzeugkoordinaten. u, w von -1 bis 1 */
  h(u: number, w: number, f: number, sx: number, sz: number) {
    const b = this.bed, dent = this.strapped ? 1 - 0.72 * smooth(0.15, 0.5, u) * smooth(this.strapped > 6000 ? -0.75 : 0.1, 0.45, w) : 1, H = this.rim - b.floor, base = clamp(f * 1.25, 0, 0.92) * H, top = Math.pow(f, 0.8) * (0.62 + H * 0.5), cu = u - sx * 0.34, cw = w - sz * 0.3, d = Math.sqrt(cu * cu * 1.05 + cw * cw * 0.95), hill = top * smooth(1.25, 0, d);
    const y = base * (0.72 + 0.28 * smooth(1.3, 0.1, d)) + hill + u * sx * (0.10 + 0.34 * f) + w * sz * 0.12 * f;
    return b.floor + dent * Math.max(f > 0.002 ? 0.03 : -0.1, Math.min(y, H * 1.02 + 0.05 + smooth(1, 0.55, Math.max(Math.abs(u), Math.abs(w))) * 1.4));
  }
  update(loose: number, strapped: number, max: number, sx: number, sz: number, dt: number, shake = 0) {
    this.strapped = strapped; const goal = loose / max; this.f += (goal - this.f) * Math.min(1, dt * (goal > this.f ? 6 : 14)); if (goal === 0 && this.f < 0.004) this.f = 0; const f = this.f, b = this.bed; this.bump = Math.max(0, this.bump - dt * 3);
    const key = `${strapped}|${f.toFixed(3)}|${sx.toFixed(2)}|${sz.toFixed(2)}|${this.bump.toFixed(2)}|${shake.toFixed(2)}`; this.mesh.visible = this.coins.visible = f > 0; if (key === this.key || !f) return; this.key = key;
    const P = this.mesh.geometry.getAttribute('position') as THREE.BufferAttribute, xc = b.x - 0.05, zc = (b.z0 + b.z1) / 2, zl = (b.z1 - b.z0) / 2 - 0.05; let k = 0;
    for (let j = 0; j <= this.nz; j++) for (let i = 0; i <= this.nx; i++) { const u = (i / this.nx) * 2 - 1, w = (j / this.nz) * 2 - 1; P.setXYZ(k, u * xc, this.h(u, w, f, sx, sz) - 0.035 + (this.seed[k % 400]) * 0.03 * Math.min(1, f * 8), zc + w * zl); k++; }
    P.needsUpdate = true; this.mesh.geometry.computeVertexNormals();
    const n = this.pts.length, show = Math.floor(n * clamp(0.16 + f * 1.15, 0, 1)), e = 0.06, nq = new THREE.Quaternion(), nv = V(), up = V(0, 1, 0); let c = 0;
    for (let i = 0; i < show; i++) {
      const p = this.pts[i], u = p.u * 0.95, w = p.w * 0.96, y = this.h(u, w, f, sx, sz); if (f < 0.12 && Math.hypot(u, w) > 0.35 + f * 6) continue; if (strapped > 0 && u > 0.3 && w > 0.3 - (strapped > 6000 ? 0.95 : 0)) continue;
      nv.set((this.h(u - e, w, f, sx, sz) - this.h(u + e, w, f, sx, sz)) / (2 * e * xc), 1, (this.h(u, w - e, f, sx, sz) - this.h(u, w + e, f, sx, sz)) / (2 * e * zl)).normalize(); nq.setFromUnitVectors(up, nv);
      const j = this.seed[i % 400]; D.position.set(u * xc, y + 0.03 + j * 0.03 + (this.bump + shake) * Math.abs(this.seed[(i * 7) % 400]) * 0.35, zc + w * zl); D.quaternion.copy(nq).multiply(p.q); D.scale.setScalar(0.92 + j * 0.1); D.updateMatrix(); this.coins.setMatrixAt(c++, D.matrix);
    }
    this.coins.count = c; this.coins.instanceMatrix.needsUpdate = true;
  }
}
void MAT;
