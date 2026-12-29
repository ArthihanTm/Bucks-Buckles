import { BUILD } from '../config';
import { add, cross, dot, len, lookQ, mul, norm, sub, xyz, type Q4, type V3 } from '../core/math';
import type { PieceDef } from './maps/types';
import { GROUPS, RAPIER } from './phys';

export type PieceState = 'open' | 'built' | 'broken';
export interface Box { p: V3; h: V3; q: Q4; part: 'floor' | 'left' | 'right' | 'end' | 'roof' }
/** Quader eines Rinnenstücks. Darstellung und Kollision lesen beide diese Liste. */
export function pieceBoxes(d: PieceDef): Box[] {
  const v = sub(d.b, d.a), L = len(v), q = lookQ(v), f = norm(v), r = norm(cross(f, [0, 1, 0])), u = cross(r, f), m = mul(add(d.a, d.b), 0.5), T = 0.05;
  const out: Box[] = [], at = (x: number, y: number, z: number): V3 => add(m, add(mul(r, x), add(mul(u, y), mul(f, z))));
  if (d.floor) out.push({ p: at(0, -T, 0), h: [d.w / 2 + 0.1, T, L / 2 + 0.06], q, part: 'floor' });
  if (d.l) out.push({ p: at(-d.w / 2 - T, d.l / 2, 0), h: [T, d.l / 2 + T, L / 2 + 0.06], q, part: 'left' });
  if (d.r) out.push({ p: at(d.w / 2 + T, d.r / 2, 0), h: [T, d.r / 2 + T, L / 2 + 0.06], q, part: 'right' });
  if (d.end) out.push({ p: at(0, d.end / 2 - 0.1, L / 2 + T), h: [d.w / 2 + 0.1, d.end / 2 + 0.1, T], q, part: 'end' });
  if (d.roof) out.push({ p: at(0, Math.max(d.l, d.r) + T, 0), h: [d.w / 2 + 0.1, T, L / 2], q, part: 'roof' });
  return out;
}
export class Piece {
  state: PieceState; prog = 0; bend = 0; hold = ''; load = 0; free = false;
  cols: RAPIER.Collider[] = [];
  mid: V3; f: V3; L: number;
  constructor(readonly def: PieceDef) {
    this.state = def.slot || def.link ? 'open' : 'built';
    this.mid = mul(add(def.a, def.b), 0.5); const v = sub(def.b, def.a); this.f = norm(v); this.L = len(v);
  }
  /** Kosten für Einsetzen oder Reparieren */
  get cost() { return this.state === 'broken' ? 1 : (this.def.slot?.cost ?? 0); }
  linked: Piece[] = [];
  sync(world: RAPIER.World) {
    const want = this.state === 'built' || !!this.hold;
    for (const l of this.linked) { l.state = this.state === 'broken' ? 'open' : this.state; l.hold = this.hold; l.sync(world); }
    if (want && !this.cols.length) for (const b of pieceBoxes(this.def)) {
      const d = RAPIER.ColliderDesc.cuboid(...b.h).setTranslation(...b.p).setRotation({ x: b.q[0], y: b.q[1], z: b.q[2], w: b.q[3] })
        .setFriction(b.part === 'floor' ? 0.1 : 0).setFrictionCombineRule(RAPIER.CoefficientCombineRule.Min).setRestitution(b.part === 'end' ? 0.05 : 0.12).setCollisionGroups(this.def.mat === 'earth' || b.part !== 'floor' ? GROUPS.trench : GROUPS.chute);
      this.cols.push(world.createCollider(d));
    }
    if (!want && this.cols.length) { for (const c of this.cols) world.removeCollider(c, true); this.cols = []; }
  }
  /** liegt ein Punkt auf der Rinne? */
  holds(p: V3) {
    const v = sub(p, this.mid), t = dot(v, this.f), r = cross(this.f, [0, 1, 0]);
    return Math.abs(t) < this.L / 2 && Math.abs(dot(v, r)) < this.def.w / 2 + 0.1 && v[1] - t * this.f[1] > -0.2 && v[1] - t * this.f[1] < 1.1;
  }
  distance(p: V3) {
    const t = Math.max(-this.L / 2, Math.min(this.L / 2, dot(sub(p, this.mid), this.f)));
    return len(sub(p, add(this.mid, mul(this.f, t))));
  }
}
export const freeBoard = (id: string, a: V3, yaw: number, pitch: number, wall: boolean): PieceDef => {
  const f: V3 = [-Math.sin(yaw) * Math.cos(pitch), Math.sin(pitch), -Math.cos(yaw) * Math.cos(pitch)], b = add(a, mul(f, BUILD.boardLength));
  return { id, a, b, w: wall ? 0.1 : 1.1, l: wall ? 1.1 : 0.32, r: wall ? 0 : 0.32, floor: !wall, mat: 'board' };
};
export const vec = xyz;
