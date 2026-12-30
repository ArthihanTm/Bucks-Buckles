import * as THREE from 'three';
import { VEHICLES, type UpgradeId } from '../config';
import { clamp } from '../core/math';
import type { CarView } from '../sim/types';
import { make, type Inst } from './models';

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
