import { DT, POLICE } from '../config';
import { add, angDiff, clamp, dist2, dot, len, lookQ, mul, r2, r3, rot, sub, v3, xyz, yawTo, type Q4, type V3 } from '../core/math';
import { findPath, nearest, onRoad } from './maps/roads';
import type { MapDef, Road } from './maps/types';
import { GROUPS, RAPIER } from './phys';
import { groundAt } from './terrain';
import type { CarView } from './types';
import { Vehicle, type DriveInput } from './vehicle';
import type { World } from './world';

/** Streife. Fährt mit demselben Fahrzeugmodell über das Strassennetz hinter dem Pickup her. */
export class Chaser {
  car: Vehicle | null = null; inp: DriveInput = { throttle: 0, brake: 0, steer: 0, hand: false };
  far = 0; pinned = 0; waiting: boolean;
  constructor(private w: World, readonly id: string, readonly at: { p: V3; yaw: number }, public delay: number, readonly n: number) { this.waiting = n > 0; }
  private spawn(p: V3, yaw: number) {
    const g = groundAt(this.w.w, p[0], p[1] + 6, p[2]); if (g) p = [p[0], g.y + 0.25, p[2]];
    this.car = new Vehicle(this.w.w, 'police', p, yaw, 0, true);
    for (const c of this.car.colliders) this.w.st.idOf.set(c.handle, this.id);
  }
  /** Punkt auf dem Strassennetz mit Abstand hinter dem Pickup, ausser Sicht */
  private behind(gap: number) {
    const w = this.w, h = w.locate(w.truck.pos), on = onRoad(h.road, h.s), dir = Math.cos(angDiff(w.truck.yaw, on.yaw)) >= 0 ? 1 : -1;
    let s = h.s - dir * gap, road: Road = h.road, d = dir;
    if (s < 0 || s > road.length) {
      const node = s < 0 ? road.from : road.to, over = s < 0 ? -s : s - road.length;
      const nx = w.routeRoads().find((r) => r !== road && (r.from === node || r.to === node)); if (!nx) return null;
      road = nx; if (nx.to === node) { s = Math.max(4, nx.length - over); d = 1; } else { s = Math.min(nx.length - 4, over); d = -1; }
    }
    const q = onRoad(road, s, 0, 0.5); return { p: q.p, yaw: d > 0 ? q.yaw : q.yaw + Math.PI };
  }
  step() {
    const w = this.w, tr = w.truck;
    if (!this.car) { this.delay -= DT; if (this.delay <= 0) { this.spawn(this.at.p, this.at.yaw); w.ev('siren', { s: this.id, p: this.at.p }); } return; }
    const c = this.car, p = c.pos, to = sub(tr.pos, p), d = len(to), ts = tr.horizontalSpeed();
    // Ziel: auf der Strasse Richtung Pickup, in der Nähe direkt
    let aim: V3 = tr.pos; const ahead = clamp(Math.abs(c.speed) * 0.75, 7, 18);
    if (d > 16) {
      const a = w.locate(p), b = w.locate(tr.pos), roads = w.routeRoads();
      if (a.road === b.road) { const g = Math.sign(b.s - a.s) || 1; aim = onRoad(a.road, a.s + g * Math.min(ahead, Math.abs(b.s - a.s) + 1), w.lane(a.road, a.s, g > 0 ? 1 : -1, g * 0.7)).p; }
      else {
        const v = [a.road.from, a.road.to].map((n, i) => { const h1 = i ? a.road.length - a.s : a.s; let best = Infinity; for (const [m, h2] of [[b.road.from, b.s], [b.road.to, b.road.length - b.s]] as const) { const q = findPath(roads, n, m, () => true); if (q) best = Math.min(best, h1 + h2 + q.reduce((x, r) => x + r.road.length, 0)); } return best; });
        const dir = v[1] <= v[0] + 1 ? 1 : -1, room = dir > 0 ? a.road.length - a.s : a.s;
        if (room > ahead) aim = onRoad(a.road, a.s + dir * ahead, w.lane(a.road, a.s, dir, dir * 0.7)).p;
        else { // über den Knoten hinweg in die nächste Strasse zielen
          const node = dir > 0 ? a.road.to : a.road.from; let bp: { road: Road; rev: boolean }[] | null = null, bl = Infinity;
          for (const m of [b.road.from, b.road.to]) { const q = findPath(roads, node, m, () => true); if (q) { const l = q.reduce((x, r) => x + r.road.length, 0) + (m === b.road.from ? b.s : b.road.length - b.s); if (l < bl) { bl = l; bp = q; } } }
          const nx = bp?.[0] ?? { road: b.road, rev: b.road.to === node }, rest = ahead - room; aim = onRoad(nx.road, nx.rev ? nx.road.length - rest : rest).p;
        }
      }
    }
    const l = c.toLocal(aim), ang = Math.atan2(-l[0], -l[2]), slow = clamp(1.15 - Math.abs(ang) * 1.1, 0.28, 1);
    // Wer vor dem Pickup steht, wartet am Rand, bis er vorbei ist. Keine Frontalangriffe.
    const front = dot(sub(p, tr.pos), tr.forward());
    if (this.waiting) {
      if ((d < 45 && front < -7) || w.driveT > 75) this.waiting = false;
      this.inp = { throttle: 0, brake: 0, steer: 0, hand: false }; c.step(this.inp, w.surfaceOf, true); w.npcVel.set(this.id, c.vel); return;
    }
    if (front > 2 && d < 20 && ts > 3) { this.inp = { throttle: 0, brake: c.speed > 0.4 ? 1 : 0, steer: -0.4, hand: false }; c.step(this.inp, w.surfaceOf, c.speed < 0.6); w.npcVel.set(this.id, c.vel); return; }
    const gap = 5 + this.n * 3.2 + clamp(ts * 0.62, 0, 9);
    let want = d > 60 ? 25 : d > gap ? ts + (d - gap) * 0.55 : ts - (gap - d) * 0.9; want = clamp(want, 0, 26) * slow; if (d > 12) want = Math.max(want, 4);
    // weiche Bremsung vor engen Kurven
    const e = want - c.speed; this.inp = { throttle: clamp(e * 0.5, 0, 1), brake: e < -1.2 && c.speed > 0.4 ? clamp(-e * 0.3, 0, 1) : 0, steer: clamp(-ang * 2.1, -1, 1), hand: false };
    if (l[2] > 0 && Math.abs(ang) > 2 && d > 10) { this.inp.steer = Math.sign(l[0]) || 1; this.inp.throttle = Math.min(this.inp.throttle, 0.5); }
    this.pinned = want > 3 && Math.abs(c.speed) < 0.7 ? this.pinned + DT : Math.max(0, this.pinned - DT * 0.5);
    if (this.pinned > 1.4 && this.pinned < 2.9) this.inp = { throttle: 0, brake: c.reverse || Math.abs(c.speed) < 0.5 ? (this.w.tick % 20 < 2 && !c.reverse ? 0 : 1) : 0, steer: Math.sign(ang) || 1, hand: false };
    c.step(this.inp, w.surfaceOf, d < gap * 0.7 && ts < 0.6);
    w.npcVel.set(this.id, c.vel);
    const off = d > 16 ? w.locate(p) : null; this.far = d > POLICE.respawnDistance || c.stuck || this.pinned > 3.4 || p[1] < -6 || (off && off.d > off.road.w + 3) ? this.far + DT : 0;
    if (this.far > 2.2) {
      const q = this.behind(POLICE.respawnDistance * 0.72);
      if (q && !w.sight(add(q.p, [0, 1.5, 0]), add(tr.pos, [0, 1.8, 0]))) { c.place(q.p, q.yaw); this.far = this.pinned = 0; }
      else if (q && this.far > 5 && dot(sub(q.p, tr.pos), tr.forward()) < -40) { c.place(q.p, q.yaw); this.far = this.pinned = 0; }
    }
  }
  save() { return { id: this.id, at: this.at, delay: this.delay, n: this.n, waiting: this.waiting, car: this.car?.toJSON() ?? null }; }
  static load(w: World, j: ReturnType<Chaser['save']>) { const c = new Chaser(w, j.id, j.at, j.delay, j.n); c.waiting = j.waiting; if (j.car) { c.spawn(j.car.p, 0); c.car!.restore(j.car); } return c; }
}

const LANES = new Map<string, number[]>();
/** Querversatz je Meter: die Spur weicht festen Hindernissen und angekündigten Sperren in weichen Bögen aus */
function laneOffs(m: MapDef, road: Road, base: number): number[] {
  const key = `${m.id}/${road.id}/${base}`, c = LANES.get(key); if (c) return c; const n = Math.ceil(road.length) + 2, raw = Array<number>(n).fill(base), lim = road.w - 1.05;
  for (const o of m.obstacles) { if (o.kind === 'rail' || o.kind === 'railgap' || o.kind === 'gatebar' || o.kind === 'corn' || o.dynamic) continue; const q = nearest(road, o.p[0], o.p[2]), r = o.shape === 'cyl' ? o.s[0] : Math.max(o.s[0], o.s[2] * 0.6); if (q.d > road.w + r || Math.abs(q.y - o.p[1]) > 4) continue; const need = r + 1.2; if (Math.abs(q.side - base) >= need) continue; const inner = q.side > base || (q.side === base && base > 0) ? q.side - need : q.side + need, to = Math.abs(inner) > lim ? clamp(q.side > 0 ? q.side - need : q.side + need, -lim, lim) : inner; for (let i = Math.max(0, Math.floor(q.s - o.s[2] - 7)); i <= Math.min(n - 1, q.s + o.s[2] + 7); i++) if (Math.abs(to - base) > Math.abs(raw[i] - base)) raw[i] = to; }
  const out = raw.map((_, i) => { let a = 0, b = 0; for (let k = -6; k <= 6; k++) { const v = raw[Math.max(0, Math.min(n - 1, i + k))], g = Math.exp((-k * k) / 18); a += v * g; b += g; } return a / b; }); LANES.set(key, out); return out;
}
/** Gegenverkehr folgt seiner Spur, bis ihn jemand trifft. Danach ist er ein loser Körper. */
export class Traffic {
  body: RAPIER.RigidBody; s: number; hit = false; v: V3 = [0, 0, 0]; cur: number; path: { road: Road; rev: boolean; offs: number[] }[]; len: number; steer = 0; readonly def: MapDef['traffic'][number]; holdS = -1; honkT = 0;
  /** aus dem Bild, bis niemand mehr an der Einfahrt steht */
  away = false;
  constructor(private w: World, readonly id: string, readonly n: number, jitter = 0) {
    const def = (this.def = w.map.traffic[n]);
    this.path = def.path.map((p) => { const road = w.map.roads.find((r) => r.id === p.road)!; return { road, rev: !!p.rev, offs: laneOffs(w.map, road, p.off ?? (p.rev ? -1 : 1) * road.w * 0.5) }; }); if (def.hold) { let a = 0; for (const p of this.path) { if (p.road.id === def.hold.road) { this.holdS = a + def.hold.s; break; } a += p.road.length; } } this.len = this.path.reduce((a, p) => a + p.road.length, 0);
    this.s = clamp(def.start + jitter, 5, this.len - 5); this.cur = def.speed;
    const q = this.at(this.s); this.body = w.w.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(...q.p));
    const big = def.asset === 'bus', tr = def.asset === 'tractor';
    const c = w.w.createCollider(RAPIER.ColliderDesc.roundCuboid(big ? 1.1 : 0.78, big ? 1.1 : 0.55, big ? 2.9 : tr ? 1.3 : 1.6, 0.15).setTranslation(0, big ? 1.5 : 0.95, 0).setDensity(big ? 150 : 170).setFriction(0.4).setRestitution(0.2).setCollisionGroups(GROUPS.npc).setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS), this.body);
    w.st.idOf.set(c.handle, id);
  }
  private raw(s: number): { p: V3; t: V3 } {
    s = ((s % this.len) + this.len) % this.len;
    for (const e of this.path) { if (s <= e.road.length) { const r = e.rev ? e.road.length - s : s, i = Math.min(e.offs.length - 1.001, r), k = Math.floor(i), q = onRoad(e.road, r, e.offs[k] + (e.offs[k + 1] - e.offs[k]) * (i - k)); return { p: q.p, t: e.rev ? mul(q.t, -1) : q.t }; } s -= e.road.length; }
    return this.raw(0);
  }
  /** Spur mit ausgerundeten Kreuzungen und Ausweichbögen */
  at(s: number): { p: V3; t: V3 } {
    s = ((s % this.len) + this.len) % this.len; const m = this.raw(s); if (s < 4 || s > this.len - 4) return m;
    const a = this.raw(s - 3.6), b = this.raw(s + 3.6), d = sub(b.p, a.p), L = len(d) || 1, t = mul(d, 1 / L); return dot(a.t, b.t) > 0.985 ? { p: m.p, t } : { p: mul(add(add(a.p, b.p), m.p), 1 / 3), t };
  }
  knock() { if (this.hit) return; this.hit = true; this.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true); this.body.setLinvel(xyz(this.v), true); this.body.setLinearDamping(0.6); this.body.setAngularDamping(0.8); }
  step() {
    if (this.hit) { this.w.npcVel.set(this.id, v3(this.body.linvel())); return; }
    if (this.s >= this.len - 1 || this.away) { const e = this.at(1); this.away = dist2(e.p[0], e.p[2], this.w.truck.pos[0], this.w.truck.pos[2]) < 85 || this.w.traffic.some((o) => o !== this && !o.away && dist2(e.p[0], e.p[2], o.body.translation().x, o.body.translation().z) < 14); if (this.away) { this.s = this.len - 0.5; this.body.setTranslation({ x: e.p[0], y: -60, z: e.p[2] }, true); this.v = [0, 0, 0]; this.w.npcVel.set(this.id, this.v); return; } this.s = 1; }
    const a = this.at(this.s), tr = this.w.truck, d = sub(tr.pos, a.p), f = dot(d, a.t), side = Math.abs(d[0] * -a.t[2] + d[2] * a.t[0]);
    let want = this.def.speed; if (this.holdS >= 0 && this.w.phase !== 'drive' && this.w.phase !== 'end' && this.s > this.holdS - 3) want = 0; if (f > 0 && f < 15 && side < (this.w.phase === 'drive' ? 2.2 : 1.95)) want = 0;
    // Biber zu Fuss haben Vortritt, auch wenn sie mitten auf der Strasse einen Plan lesen
    if (this.w.phase !== 'drive') for (const p of this.w.players) { if (!p.on || p.seat >= 0) continue; const e = sub(v3(p.body.translation()), a.p), g = dot(e, a.t); if (g > 0 && g < 7 && Math.abs(e[0] * -a.t[2] + e[2] * a.t[0]) < 1.7) { want = 0; if (this.honkT <= 0) { this.honkT = 5; this.w.ev('carhorn', { s: this.id, p: a.p }); } } }
    // kreuzende Bahnen: ein Mensch am Steuer bremst, aber spät
    const tv = tr.vel; if (len(d) < 30 && Math.abs(tr.speed) > 2) for (const k of [0.35, 0.7, 1.05]) { const q = this.raw(this.s + Math.max(this.cur, 2) * k).p; if (dist2(tr.pos[0] + tv[0] * k, tr.pos[2] + tv[2] * k, q[0], q[2]) < 2.7) { want = 0; if (this.honkT <= 0 && this.cur > 3) { this.honkT = 3; this.w.ev('carhorn', { s: this.id, p: a.p }); } break; } }
    this.honkT -= DT;
    for (const o of this.w.traffic) if (o !== this && !o.away) { const e = sub(v3(o.body.translation()), a.p), g = dot(e, a.t); if (g > 0 && g < 9 && len(e) < 10) want = Math.min(want, 1); }
    this.cur += clamp(want - this.cur, -9 * DT, 3 * DT); this.s += this.cur * DT;
    const b = this.at(this.s); if (dist2(a.p[0], a.p[2], b.p[0], b.p[2]) > 3) { this.body.setTranslation(xyz(b.p), true); }
    const q = lookQ(b.t); this.body.setNextKinematicTranslation(xyz(b.p)); this.body.setNextKinematicRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }); this.v = mul(b.t, this.cur); this.w.npcVel.set(this.id, this.v);
  }
  view(): CarView {
    const t = this.body.translation(), r = this.body.rotation(), q: Q4 = [r.x, r.y, r.z, r.w], sp = this.hit ? -rot([-q[0], -q[1], -q[2], q[3]], v3(this.body.linvel()))[2] : this.cur, a = (this.s / 0.42) % 6.2832;
    return { id: this.id, kind: 'car', asset: this.def.asset, p: [r3(t.x), r3(t.y), r3(t.z)], q: q.map((x) => Math.round(x * 1e4) / 1e4) as Q4, v: this.v.map(r2) as V3, speed: r2(sp), steer: 0, comp: [0, 0, 0, 0], spin: [a, a, a, a], slip: [0, 0, 0, 0], brake: this.cur < this.def.speed * 0.5, horn: false, rev: false };
  }
  save() { const t = v3(this.body.translation()), r = this.body.rotation(); return { id: this.id, n: this.n, s: this.s, hit: this.hit, cur: this.cur, p: t, q: [r.x, r.y, r.z, r.w] as Q4 }; }
  static load(w: World, j: ReturnType<Traffic['save']>) { const t = new Traffic(w, j.id, j.n); t.s = j.s; t.cur = j.cur; t.body.setTranslation(xyz(j.p), true); t.body.setRotation({ x: j.q[0], y: j.q[1], z: j.q[2], w: j.q[3] }, true); if (j.hit) t.knock(); return t; }
}
export { yawTo, nearest };
