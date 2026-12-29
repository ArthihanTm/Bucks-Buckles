import { angDiff, clamp, yawTo, type V3 } from '../src/core/math';
import { nearest } from '../src/sim/maps/roads';
import type { World } from '../src/sim/world';

export const BOARDS_A = ['A1e', 'A2s'], BOARDS_B = ['B1', 'B2', 'B2w', 'B3', 'B3w', 'B4', 'B5'];
/** Baut die genannten Teile über dieselben Regeln wie ein Spieler ein (Brettkosten inklusive). */
export function build(w: World, ids: string[]) {
  for (const id of ids) { const p = w.byId.get(id)!; if (w.boards < p.cost) throw new Error(`Bretter fehlen für ${id}`); w.boards -= p.cost; p.state = 'built'; p.sync(w.w); w.undoStack.push({ id }); }
}
export const run = (w: World, s: number, f?: () => void) => { for (let i = 0; i < Math.round(s * 60); i++) { f?.(); w.step(); } };
/** Einfacher Fahrer: zielt auf den Punkt der Wegführung und bremst vor Kurven. */
export function drive(w: World, vmax = 14, id = 'a', off = 0.9) {
  const i = w.player(id)!.input, tr = w.truck, nav = w.navigate(tr.pos, tr.yaw, clamp(Math.abs(tr.speed) * 0.85, 7, 16)); if (!nav) return;
  const d = nav.rev ? -1 : 1, here = w.locate(tr.pos), o = here.road === nav.onr ? w.lane(nav.onr, here.s, d, d * off) : w.lane(nav.onr, nav.s, d, d * off, 10), rn = nearest(nav.onr, nav.p[0], nav.p[2]).i, nn = nav.onr.samples[rn].n;
  nav.p = [nav.p[0] + nn[0] * o, nav.p[1], nav.p[2] + nn[2] * o];
  const far = w.navigate(tr.pos, tr.yaw, 26)!, a = angDiff(yawTo(nav.p[0] - tr.pos[0], nav.p[2] - tr.pos[2]), tr.yaw), b = Math.abs(angDiff(yawTo(far.p[0] - tr.pos[0], far.p[2] - tr.pos[2]), tr.yaw));
  const want = clamp(vmax * (1.15 - b * 0.95), 5.5, vmax);
  i.steer = clamp(-a * 2.4, -1, 1); i.gas = tr.speed < want ? 1 : 0; i.brake = tr.speed > want + 1.5 ? clamp((tr.speed - want) * 0.25, 0, 1) : 0;
}
export const fmt = (p: V3) => p.map((x) => x.toFixed(1)).join(',');
