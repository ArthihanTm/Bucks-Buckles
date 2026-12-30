import * as THREE from 'three';
import { angDiff, clamp, lerp, smooth } from '../core/math';
import type { View } from '../sim/types';
import { nearest } from '../sim/maps/roads';
import type { Ground } from './land';

const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export interface RigIn { yaw: number; pitch: number; back: boolean; dt: number; calm: boolean; me: string }
/** Kamera: zu Fuss frei, auf der Fahrt hinter dem Wagen, Horizont immer gerade, keine Schnitte. */
export class Rig {
  cam = new THREE.PerspectiveCamera(50, 1, 0.12, 900); look = V(); yaw = 0; dist = 5.2; fov = 50; shakeT = 0; shakeA = 0; first = true; glide = 1; from = V(); fromLook = V(); mode = ''; t = 0; lead = V(); height = 2.6; focus: { p: THREE.Vector3; look: THREE.Vector3; fov?: number } | null = null; cut = false; bob = 0; /** 0 bis 1: das Tor gibt im ruhenden Schlussbild den Blick auf den Wagen frei */ clear = 0;
  shake(a: number) { this.shakeA = Math.max(this.shakeA, a); this.shakeT = 0; }
  private endYaw = 0; private endWant = 0; private endFor = ''; private settled = false;
  /** Schlussbild: Seite suchen, auf der weder Streife noch Torpfosten noch Baum zwischen Linse und Wagen steht. R ist der Haltepunkt des Wagens. */
  private freeSide(v: View, g: Ground, R: THREE.Vector3, f: THREE.Vector3, from: number, side: number, far: number, up: number): number {
    let best = -99, yaw = from; const solid = g.m.obstacles.filter((o) => !o.group && !o.kind.startsWith('rail') && o.p[1] + o.s[1] > R.y + 1.2 && Math.hypot(o.p[0] - R.x, o.p[2] - R.z) < 16 + Math.max(o.s[0], o.s[2])) as { p: readonly number[]; s: readonly number[]; shape?: string }[];
    const G = g.m.gate, gc = Math.cos(G.yaw), gs = Math.sin(G.yaw); for (const q of [-4.4, 4.4]) solid.push({ p: [G.p[0] + gc * q, G.p[1] + 2, G.p[2] - gs * q], s: [0.35, 2.2, 0.35], shape: 'cyl' }); // Laternen am Tor
    const cross = (x: number, z: number) => { const X = x - G.p[0], Z = z - G.p[2]; return [X * gc - Z * gs, X * gs + Z * gc]; };
    for (let k = 0; k < 24; k++) {
      const a = from + ((k + 1) >> 1) * (k % 2 ? 1 : -1) * 0.26, s = Math.sin(a), co = Math.cos(a); let m = 9;
      for (const o of [...v.police, ...v.cars]) for (const u of [4, 7, 9.4]) m = Math.min(m, Math.hypot(o.p[0] - R.x - s * u, o.p[2] - R.z - co * u));
      m -= Math.max(0, g.at(R.x + s * far, R.z + co * far).y - R.y - 1.5) + k * 0.06; const cx = R.x + s * far + co * side, cz = R.z + co * far - s * side;
      const seen = (ax: number, az: number, lens: number, cost: number) => { const dx = cx - ax, dz = cz - az, n = dx * dx + dz * dz; // verdeckt zählt nur, was bis zur Sichtlinie hinaufreicht, nahe an der Linse mehr
        for (const o of solid) { const h = clamp(((o.p[0] - ax) * dx + (o.p[2] - az) * dz) / n, 0, 1); if (h > 0.02 && o.p[1] + o.s[1] > R.y + 0.9 + h * (up - 0.9) && Math.hypot(ax + dx * h - o.p[0], az + dz * h - o.p[2]) < Math.min(o.s[0], o.shape === 'cyl' ? 9 : o.s[2]) + 0.4 + h * lens) m -= cost * (1 + h); } };
      for (const o of solid) if (o.p[1] + o.s[1] > R.y + 2.9) m -= Math.max(0, 2.6 - Math.hypot(o.p[0] - cx, o.p[2] - cz) + (o.shape === 'cyl' ? o.s[0] : Math.max(o.s[0], o.s[2]))) * 2.5; // nichts Hohes gleich neben der Linse
      for (const u of [-2.3, 0, 2.3]) seen(R.x + f.x * u, R.z + f.z * u, 1.5, 2); if (side) seen(R.x + co * 3.4, R.z - s * 3.4, 1.1, 1.2); // auch neben dem Wagen, wo die Abrechnung hängt, kein Pfosten im Vordergrund
      for (const [ax, az] of [[R.x, R.z], [R.x + co * 3.4, R.z - s * 3.4], [R.x + co * 6, R.z - s * 6]]) for (const h of [0.45, 0.65, 0.8, 0.92]) m -= Math.max(0, g.at(ax + (cx - ax) * h, az + (cz - az) * h).y - (R.y + 0.6 + h * (up - 0.9))) * 3; // Böschung zwischen Wagen und Linse
      const [gx, gz] = cross(cx, cz), [tx, tz] = cross(R.x, R.z); if (Math.abs(gx) < 7) m -= Math.max(0, 3.4 - Math.abs(gz)) * 2.2; if (gz * tz < 0) { const h = tz / (tz - gz), y = R.y - G.p[1] + 1.1 + h * (up - 1.1); if (Math.abs(tx + (gx - tx) * h) < 5.6 && y > 3.2) m -= 7; } // Balken und Schild des Tors nie vor der Linse und nie quer über dem Wagen
      if (m > best) { best = m; yaw = a; }
    }
    return yaw;
  }
  private low = 99;
  /** Liegt der Wagen unter einer Brücke, muss die Kamera mit hinunter, sonst steht das Deck im Bild. Liefert die grösste erlaubte Höhe. */
  private under(T: THREE.Vector3, p: THREE.Vector3, g: Ground) {
    let y = 99; for (const r of g.m.roads) { if (!r.deck) continue; const n = nearest(r, T.x, T.z); if (n.d > 22 || n.y - T.y < 1.3) continue;
      for (let k = 1; k <= 8; k++) { const s = k / 8, q = nearest(r, T.x + (p.x - T.x) * s, T.z + (p.z - T.z) * s); if (q.d < r.w + 0.8) y = Math.min(y, T.y + 1 + (q.y - 0.75 - T.y - 1) / s); } }
    return y;
  }
  update(v: View, i: RigIn, g: Ground, feet: THREE.Vector3 | null) {
    const dt = i.dt, c = this.cam; this.t += dt; const asp = c.aspect, tall = asp < 1 ? (1 - asp) * 1.25 : 0; let p = V(), l = V(), fov = 50, near = 0;
    const me = v.players.find((x) => x.id === i.me), seat = me?.mode === 'seat', T = V(...v.truck.p); const q = new THREE.Quaternion(...v.truck.q), f = V(0, 0, -1).applyQuaternion(q), ty = Math.atan2(-f.x, -f.z);
    let mode = 'foot'; if (v.phase === 'decide') mode = 'decide'; else if (v.phase === 'board') mode = 'board'; else if (v.phase === 'end') mode = 'end'; else if (seat) mode = 'drive'; if (this.focus) mode = 'focus';
    if (mode !== this.mode) { if (!this.first && !this.cut) { this.glide = 0; this.from.copy(c.position); this.fromLook.copy(this.look); } if (mode === 'drive' && (this.mode === 'foot' || this.first)) this.yaw = ty; this.mode = mode; }
    if (mode === 'focus') { p.copy(this.focus!.p); l.copy(this.focus!.look); fov = this.focus!.fov ?? 45; if (tall) p.sub(l).multiplyScalar(1 + tall * 0.75).add(l); }
    else if (mode === 'decide') { const w = feet ?? T, sd = (w.x - T.x) * Math.cos(ty) - (w.z - T.z) * Math.sin(ty) < 0 ? -1 : 1, a = ty + sd * 0.95, d = 7.6 * (1 + tall * 0.9); p.set(T.x + Math.sin(a) * d, T.y + 4.6 + tall * 2, T.z + Math.cos(a) * d); l.set(T.x, T.y - (tall ? 1.4 : 0.9), T.z); fov = 44 + tall * 14; }
    else if (mode === 'foot') {
      const a = feet ?? V(...(me?.p ?? v.truck.p)), flow = v.phase === 'flow', d = (flow ? 6.4 : 5.2) * (1 + tall * 0.35), pit = clamp(i.pitch - 0.2, -1.15, 0.55), cy = Math.cos(pit);
      l.copy(a).add(V(0, 1.12, 0)); const out = V(Math.sin(i.yaw) * cy, -Math.sin(pit), Math.cos(i.yaw) * cy); let k = d; for (let s = 1; s <= 8; s++) { const e = l.clone().addScaledVector(out, (d * s) / 8); if (g.at(e.x, e.z).y > e.y - 0.12) { k = Math.max(1.6, (d * (s - 1)) / 8); break; } }
      this.dist += (k - this.dist) * Math.min(1, dt * (k < this.dist ? 16 : 4)); p.copy(l).addScaledVector(out, this.dist); const r = V(Math.cos(i.yaw), 0, -Math.sin(i.yaw)); const side = asp > 1 ? 0.55 : 0; p.addScaledVector(r, side); l.addScaledVector(r, side); l.addScaledVector(out, -2); fov = 50 + tall * 10; near = 1;
    } else if (mode === 'drive' || mode === 'board') {
      const sp = Math.abs(v.truck.speed), vx = v.truck.v[0], vz = v.truck.v[2], vy = Math.hypot(vx, vz) > 3 && v.truck.speed > 0 ? Math.atan2(-vx, -vz) : ty, want = ty + angDiff(vy, ty) * 0.35 + (i.back ? Math.PI : 0) + (i.yaw);
      this.yaw += angDiff(want, this.yaw) * (1 - Math.exp(-dt * (i.back ? 14 : 5.6))); const k = smooth(2, 18, sp), d = lerp(9.5, 11.5, k) * (1 + tall * 0.55), h = 4.3 + (1 - k) * 0.25 + tall * 1.6;
      let lx = 0, lz = 0; if (v.nav && !i.back && v.phase === 'drive') { const dx = v.nav.p[0] - T.x, dz = v.nav.p[2] - T.z, n = Math.hypot(dx, dz) || 1, fx = -Math.sin(this.yaw), fz = -Math.cos(this.yaw), cr = (dx * -fz + dz * fx) / n; lx = -fz * cr * 4.4; lz = fx * cr * 4.4; const m = Math.hypot(lx, lz); if (m > 4) { lx *= 4 / m; lz *= 4 / m; } }
      this.lead.lerp(V(lx, 0, lz), 1 - Math.exp(-dt * 2.6)); const s = Math.sin(this.yaw), co = Math.cos(this.yaw); p.set(T.x + s * d, T.y + h, T.z + co * d).addScaledVector(this.lead, 0.22); l.set(T.x - s * 5.5, T.y + 1.55, T.z - co * 5.5).add(this.lead); fov = lerp(43, i.calm ? 43 : 48, k) + tall * 14;
      const top = this.under(T, p, g); this.low = top < 90 ? Math.min(this.low, p.y) + (top - Math.min(this.low, p.y)) * Math.min(1, dt * 7) : this.low < p.y ? this.low + dt * 5 : 99; p.y = Math.min(p.y, this.low);
      if (v.phase === 'board') { const a = ty + 2.35 - smooth(0, 1.45, v.pt) * 2.35; p.set(T.x + Math.sin(a) * 8.2, T.y + 3.4, T.z + Math.cos(a) * 8.2); l.set(T.x, T.y + 1.5, T.z); this.yaw = ty; }
    } else {
      const side = asp > 1.2 ? 2.5 : 0, reach = 9.4 * (1 + tall * 0.25);
      if (this.endFor !== v.run) { this.endFor = v.run; this.settled = false; this.endYaw = this.endWant = this.freeSide(v, g, T.clone().addScaledVector(f, (v.truck.speed * v.truck.speed) / 20), f, this.yaw + 0.5, side, reach, 3.6 + tall * 4); }
      else if (!this.settled && v.pt > 0.9 && Math.abs(v.truck.speed) < 0.4) { this.settled = true; this.endWant = this.freeSide(v, g, T, f, this.endYaw, side, reach, 3.6 + tall * 4); } // steht er anders als erwartet, schwenkt die Kamera nach
      this.endYaw += angDiff(this.endWant, this.endYaw) * (1 - Math.exp(-dt * 2.4));
      const a = this.endYaw + v.pt * 0.1, far = 9.4 * (1 + tall * 0.25); p.set(T.x + Math.sin(a) * far, T.y + 3.6 + tall * 4, T.z + Math.cos(a) * far); l.set(T.x, T.y + 1.4 - tall * 4.6, T.z); fov = 44 + tall * 14; if (side) { const o = side * smooth(1.6, 2.8, v.pt), r = V(Math.cos(a) * o, 0, -Math.sin(a) * o); p.add(r); l.add(r); } }
    const gy = g.at(p.x, p.z).y + 0.55; if (p.y < gy) p.y = gy;
    this.clear = clamp(this.clear + (mode === 'end' && this.glide >= 1 ? 3 : -5) * dt, 0, 1);
    if (this.glide < 1) { this.glide = Math.min(1, this.glide + dt / (mode === 'drive' ? 0.7 : 1.1)); const k = smooth(0, 1, this.glide); p = this.from.clone().lerp(p, k); l = this.fromLook.clone().lerp(l, k); const y2 = g.at(p.x, p.z).y + 0.5; if (p.y < y2) p.y = y2; }
    this.shakeT += dt; const sh = i.calm ? 0 : this.shakeA * Math.exp(-this.shakeT * 6.5); if (sh > 0.002) { p.y += Math.sin(this.shakeT * 47) * sh; p.x += Math.sin(this.shakeT * 39 + 1) * sh * 0.5; } else if (this.shakeT > 1) this.shakeA = 0;
    c.position.copy(p); this.look.copy(l); c.up.set(0, 1, 0); c.lookAt(l); this.fov += (fov - this.fov) * (this.first ? 1 : Math.min(1, dt * 4)); if (Math.abs(c.fov - this.fov) > 0.01) { c.fov = this.fov; c.updateProjectionMatrix(); } c.updateMatrixWorld(); this.first = false; this.cut = false; void near;
  }
}
