import { angDiff, clamp, yawTo, type V3 } from '../src/core/math';
import { nearest } from '../src/sim/maps/roads';
import type { World } from '../src/sim/world';

export const BOARDS_A = ['A1e', 'A2s'], BOARDS_B = ['B1', 'B2', 'B2w', 'B3', 'B3w', 'B4', 'B5'];
/** Baut die genannten Teile über dieselben Regeln wie ein Spieler ein (Brettkosten inklusive). */
export function build(w: World, ids: string[]) {
  for (const id of ids) { const p = w.byId.get(id)!; if (w.boards < p.cost) throw new Error(`Bretter fehlen für ${id}`); w.boards -= p.cost; p.state = 'built'; p.sync(w.w); w.undoStack.push({ id }); }
}
export const run = (w: World, s: number, f?: () => void) => { for (let i = 0; i < Math.round(s * 60); i++) { f?.(); w.step(); } };
const pin = new WeakMap<World, number>();
/** Einfacher Fahrer: zielt auf den Punkt der Wegführung und bremst vor Kurven. */
export function drive(w: World, vmax = 14, id = 'a', off = 0.9) {
  const i = w.player(id)!.input, tr = w.truck, nav = w.navigate(tr.pos, tr.yaw, clamp(Math.abs(tr.speed) * 0.85, 7, 16)); if (!nav) return;
  const d = nav.rev ? -1 : 1, here = w.locate(tr.pos), o = here.road === nav.onr ? w.lane(nav.onr, here.s, d, d * off) : w.lane(nav.onr, nav.s, d, d * off, 10), rn = nearest(nav.onr, nav.p[0], nav.p[2]).i, nn = nav.onr.samples[rn].n;
  nav.p = [nav.p[0] + nn[0] * o, nav.p[1], nav.p[2] + nn[2] * o];
  const far = w.navigate(tr.pos, tr.yaw, 26)!, a = angDiff(yawTo(nav.p[0] - tr.pos[0], nav.p[2] - tr.pos[2]), tr.yaw), b = Math.abs(angDiff(yawTo(far.p[0] - tr.pos[0], far.p[2] - tr.pos[2]), tr.yaw));
  let want = clamp(vmax * (1.15 - b * 0.95), 5.5, vmax);
  // Abstand zum Vordermann, wie es ein aufmerksamer Mensch täte
  const f = tr.forward(), st = Math.abs(tr.speed) * 0.9 + 6; for (const t of w.traffic) { const q = t.body.translation(), v = tr.vel; if (Math.hypot(q.x - tr.pos[0], q.z - tr.pos[2]) < 32) for (let k = 0.3; k < 1.9; k += 0.2) { const u = t.at(t.s + t.cur * k).p; if (Math.hypot(tr.pos[0] + v[0] * k - u[0], tr.pos[2] + v[2] * k - u[2]) < 2.6 && !t.hit) { want = Math.min(want, 1.5); break; } }
    const x = q.x - tr.pos[0], z = q.z - tr.pos[2], g = x * f[0] + z * f[2], s = Math.abs(-x * f[2] + z * f[0]); if (g > 0 && g < st + 4 && s < 1.9) want = Math.min(want, Math.max(0, (g - 6) * 0.7 + (t.v[0] * f[0] + t.v[2] * f[2]))); }
  i.steer = clamp(-a * 2.4, -1, 1); i.gas = tr.speed < want ? 1 : 0; i.brake = tr.speed > want + (want < 4 ? 0.3 : 1.5) ? clamp((tr.speed - want) * 0.25, 0, 1) : 0;
  // festgefahren: ein Stück rückwärts, wie es auch ein Mensch täte
  let n = pin.get(w) ?? 0; n = n < 0 ? n + 1 : i.gas && Math.abs(tr.speed) < 0.5 ? n + 1 : 0; if (n > 70) n = -85; pin.set(w, n); if (n < 0) { i.gas = 0; i.brake = 1; i.steer = -i.steer; }
}
export const fmt = (p: V3) => p.map((x) => x.toFixed(1)).join(',');
