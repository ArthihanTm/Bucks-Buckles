import type { CarView, View } from '../sim/types';
import { angDiff, type Q4, type V3 } from '../core/math';
const L = (a: number, b: number, t: number) => a + (b - a) * t;
const v = (a: V3, b: V3, t: number): V3 => [L(a[0], b[0], t), L(a[1], b[1], t), L(a[2], b[2], t)];
const far = (a: V3, b: V3, d: number) => Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) + Math.abs(a[2] - b[2]) > d;
function q(a: Q4, b: Q4, t: number): Q4 { const s = a[0] * b[0] + a[1] * b[1] + a[2] * b[2] + a[3] * b[3] < 0 ? -1 : 1, r: Q4 = [L(a[0], b[0] * s, t), L(a[1], b[1] * s, t), L(a[2], b[2] * s, t), L(a[3], b[3] * s, t)], n = Math.hypot(...r) || 1; return [r[0] / n, r[1] / n, r[2] / n, r[3] / n]; }
const car = (a: CarView, b: CarView, t: number): CarView => (far(a.p, b.p, 6) ? b : { ...b, p: v(a.p, b.p, t), q: q(a.q, b.q, t), v: v(a.v, b.v, t), speed: L(a.speed, b.speed, t), steer: L(a.steer, b.steer, t), comp: b.comp.map((x, i) => L(a.comp[i], x, t)), spin: b.spin.map((x, i) => L(a.spin[i], x, t)) });
/** Zwischenbild aus zwei Zuständen. Beträge und Phasen kommen immer aus dem neueren. */
export function blend(a: View, b: View, t: number): View {
  if (a === b || a.map !== b.map || a.run !== b.run) return b;
  const cars = (x: CarView[], y: CarView[]) => y.map((c) => { const p = x.find((z) => z.id === c.id); return p ? car(p, c, t) : c; }); let gold = b.gold;
  if (gold.length) { const m = new Map<number, number>(); for (let i = 0; i < a.gold.length; i += 4) m.set(a.gold[i], i); gold = gold.slice(); for (let i = 0; i < gold.length; i += 4) { const j = m.get(gold[i]); if (j === undefined) continue; for (let k = 1; k < 4; k++) gold[i + k] = L(a.gold[j + k], gold[i + k], t); } }
  return {
    ...b, t: L(a.t, b.t, t), pt: a.phase === b.phase ? L(a.pt, b.pt, t) : b.pt, truck: car(a.truck, b.truck, t), police: cars(a.police, b.police), cars: cars(a.cars, b.cars), gold, coin: a.coin && b.coin && a.coinState === b.coinState ? v(a.coin, b.coin, t) : b.coin,
    players: b.players.map((p) => { const o = a.players.find((x) => x.id === p.id); return !o || far(o.p, p.p, 4) ? p : { ...p, p: v(o.p, p.p, t), v: v(o.v, p.v, t), yaw: o.yaw + angDiff(p.yaw, o.yaw) * t }; }),
    piles: b.piles.map((p) => { const o = a.piles.find((x) => x.id === p.id); return o ? { ...p, p: v(o.p, p.p, t) } : p; }), cargo: { sx: L(a.cargo.sx, b.cargo.sx, t), sz: L(a.cargo.sz, b.cargo.sz, t), edge: L(a.cargo.edge, b.cargo.edge, t), h: b.cargo.h },
  };
}
