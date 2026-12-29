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
    this.far = d > POLICE.respawnDistance || c.stuck || this.pinned > 3.4 || p[1] < -6 ? this.far + DT : 0;
    if (this.far > 2.2) {
      const q = this.behind(POLICE.respawnDistance * 0.72);
      if (q && !w.sight(add(q.p, [0, 1.5, 0]), add(tr.pos, [0, 1.8, 0]))) { c.place(q.p, q.yaw); this.far = this.pinned = 0; }
      else if (q && this.far > 5 && dot(sub(q.p, tr.pos), tr.forward()) < -40) { c.place(q.p, q.yaw); this.far = this.pinned = 0; }
    }
  }
  save() { return { id: this.id, at: this.at, delay: this.delay, n: this.n, waiting: this.waiting, car: this.car?.toJSON() ?? null }; }
  static load(w: World, j: ReturnType<Chaser['save']>) { const c = new Chaser(w, j.id, j.at, j.delay, j.n); c.waiting = j.waiting; if (j.car) { c.spawn(j.car.p, 0); c.car!.restore(j.car); } return c; }
}

/** Gegenverkehr folgt seiner Spur, bis ihn jemand trifft. Danach ist er ein loser Körper. */
export class Traffic {
  body: RAPIER.RigidBody; s: number; hit = false; v: V3 = [0, 0, 0]; cur: number; path: { road: Road; rev: boolean }[]; len: number; steer = 0;
  constructor(private w: World, readonly id: string, readonly def: MapDef['traffic'][number], jitter = 0) {
    this.path = def.path.map((p) => ({ road: w.map.roads.find((r) => r.id === p.road)!, rev: !!p.rev })); this.len = this.path.reduce((a, p) => a + p.road.length, 0);
    this.s = clamp(def.start + jitter, 5, this.len - 5); this.cur = def.speed;
    const q = this.at(this.s); this.body = w.w.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(...q.p));
    const big = def.asset === 'bus', tr = def.asset === 'tractor';
    const c = w.w.createCollider(RAPIER.ColliderDesc.roundCuboid(big ? 1.1 : 0.78, big ? 1.1 : 0.55, big ? 2.9 : tr ? 1.3 : 1.6, 0.15).setTranslation(0, big ? 1.5 : 0.95, 0).setDensity(big ? 150 : 170).setFriction(0.4).setRestitution(0.2).setCollisionGroups(GROUPS.npc).setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS), this.body);
    w.st.idOf.set(c.handle, id);
  }
  at(s: number): { p: V3; t: V3 } {
    s = ((s % this.len) + this.len) % this.len;
    for (const e of this.path) { if (s <= e.road.length) { const q = onRoad(e.road, e.rev ? e.road.length - s : s, (e.rev ? -1 : 1) * e.road.w * 0.5); return { p: q.p, t: e.rev ? mul(q.t, -1) : q.t }; } s -= e.road.length; }
    return this.at(0);
  }
  knock() { if (this.hit) return; this.hit = true; this.body.setBodyType(RAPIER.RigidBodyType.Dynamic, true); this.body.setLinvel(xyz(this.v), true); this.body.setLinearDamping(0.6); this.body.setAngularDamping(0.8); }
  step() {
    if (this.hit) { this.w.npcVel.set(this.id, v3(this.body.linvel())); return; }
    const a = this.at(this.s), tr = this.w.truck, d = sub(tr.pos, a.p), f = dot(d, a.t), side = Math.abs(d[0] * -a.t[2] + d[2] * a.t[0]);
    let want = this.def.speed; if (f > 0 && f < 15 && side < 2.2) want = 0;
    for (const o of this.w.traffic) if (o !== this) { const e = sub(v3(o.body.translation()), a.p), g = dot(e, a.t); if (g > 0 && g < 9 && len(e) < 10) want = Math.min(want, 1); }
    this.cur += clamp(want - this.cur, -9 * DT, 3 * DT); this.s += this.cur * DT;
    const b = this.at(this.s); if (dist2(a.p[0], a.p[2], b.p[0], b.p[2]) > 3) { this.body.setTranslation(xyz(b.p), true); }
    const q = lookQ(b.t); this.body.setNextKinematicTranslation(xyz(b.p)); this.body.setNextKinematicRotation({ x: q[0], y: q[1], z: q[2], w: q[3] }); this.v = mul(b.t, this.cur); this.w.npcVel.set(this.id, this.v);
  }
  view(): CarView {
    const t = this.body.translation(), r = this.body.rotation(), q: Q4 = [r.x, r.y, r.z, r.w], sp = this.hit ? -rot([-q[0], -q[1], -q[2], q[3]], v3(this.body.linvel()))[2] : this.cur, a = (this.s / 0.42) % 6.2832;
    return { id: this.id, kind: 'car', asset: this.def.asset, p: [r3(t.x), r3(t.y), r3(t.z)], q: q.map((x) => Math.round(x * 1e4) / 1e4) as Q4, v: this.v.map(r2) as V3, speed: r2(sp), steer: 0, comp: [0, 0, 0, 0], spin: [a, a, a, a], slip: [0, 0, 0, 0], brake: this.cur < this.def.speed * 0.5, horn: false, rev: false };
  }
  save() { const t = v3(this.body.translation()), r = this.body.rotation(); return { id: this.id, s: this.s, hit: this.hit, cur: this.cur, p: t, q: [r.x, r.y, r.z, r.w] as Q4 }; }
  static load(w: World, j: ReturnType<Traffic['save']>, def: MapDef['traffic'][number]) { const t = new Traffic(w, j.id, def); t.s = j.s; t.cur = j.cur; t.body.setTranslation(xyz(j.p), true); t.body.setRotation({ x: j.q[0], y: j.q[1], z: j.q[2], w: j.q[3] }, true); if (j.hit) t.knock(); return t; }
}
export { yawTo, nearest };
