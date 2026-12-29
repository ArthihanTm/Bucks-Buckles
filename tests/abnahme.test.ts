import { beforeAll, describe, expect, it } from 'vitest';
import { len, sub, v3 } from '../src/core/math';
import { book, buy, newCareer } from '../src/sim/career';
import { BUCKETS } from '../src/sim/ledger';
import { onRoad } from '../src/sim/maps/roads';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { drive, run } from './bot';

beforeAll(() => initPhysics());
type O = Partial<World['o']>;
const mk = (o: O = {}) => { const w = new World({ map: 'smalltown', seed: 1, upgrades: [], vehicle: 'pickup', run: 'abnahme', ...o }); w.addPlayer('a'); run(w, 0.3); return w; };
const ride = (n: number, o: O = {}) => { const w = mk(o); w.led.release(n); w.led.move('flow', 'loose', n); w.phase = 'decide'; w.command('a', { t: 'flee' }); run(w, 1.8); w.chasers = []; return w; };
const put = (w: World, road: string, s: number, v = 0, off = 0) => { const q = onRoad(w.map.roads.find((r) => r.id === road)!, s, off); w.truck.place([q.p[0], q.p[1] + 0.06, q.p[2]], q.yaw); w.truck.body.setLinvel({ x: q.t[0] * v, y: 0, z: q.t[2] * v }, true); };
const even = (w: World) => expect(BUCKETS.reduce((s, k) => s + w.led.b[k], 0)).toBe(w.led.released);

describe('Surfen', () => {
  it('über die offene Aussenkante: Biber steht danach wieder, Schaufel sofort bereit, kein Dollar extra', () => {
    const w = mk(); for (const id of ['A2s']) { const p = w.byId.get(id)!; p.state = 'built'; p.sync(w.w); } w.openVault('main'); run(w, 3.2);
    const p = w.players[0], g = w.groups.map((x) => v3(x.body.translation())).sort((a, b) => a[1] - b[1]).find((x) => x[1] > 6)!; expect(g).toBeTruthy();
    p.body.setTranslation({ x: g[0], y: g[1] + 0.7, z: g[2] }, true); p.input.jump = true; w.step(); p.input.jump = false; expect(p.mode).toBe('surf');
    let t = 0; while (p.mode !== 'foot' && t < 9) { w.step(); t += 1 / 60; } expect(p.mode).toBe('foot'); run(w, 0.6);
    const at = v3(p.body.translation()); p.input.mz = -1; run(w, 0.5); p.input.mz = 0; expect(len(sub(v3(p.body.translation()), at))).toBeGreaterThan(0.6); even(w);
  });
});
describe('Auszahlung', () => {
  it('Neuladen unmittelbar vor dem Ziel ergibt dieselbe Auszahlung, doppelte Zielmeldung zahlt einmal', () => {
    const w = ride(18000), r = w.map.roads.find((x) => x.id === w.map.goalNode || x.to === w.map.goalNode)!; put(w, r.id, r.length - 9, 9); let k = 0; while (w.phase === 'drive' && k++ < 20) w.step(); expect(w.phase).toBe('drive');
    const copy = World.load(JSON.parse(JSON.stringify(w.save()))); for (const x of [w, copy]) { let t = 0; while (x.phase === 'drive' && t < 12) { drive(x, 9); x.step(); t += 1 / 60; } expect(x.result?.kind).toBe('paid'); }
    expect(copy.result!.paid).toBe(w.result!.paid); const c = newCareer('t'); expect(book(c, w.result!)).toBe(true); expect(book(c, copy.result!)).toBe(false); expect(c.balance).toBe(w.result!.paid); expect(c.runs).toBe(1);
    const after = World.load(JSON.parse(JSON.stringify(w.save()))); expect(after.phase).toBe('end'); expect(after.result!.paid).toBe(w.result!.paid); expect(book(c, after.result!)).toBe(false);
  });
  it('zweimal gekauft kostet einmal', () => { const c = { ...newCareer('t'), balance: 13000, earned: 13000 }; expect(buy(c, 'buckle2')).toBe('ok'); expect(buy(c, 'buckle2')).toBe('schon gekauft'); expect(c.balance).toBe(7000); expect(c.upgrades).toEqual(['buckle2']); });
  it('Übungsladung im Hof zählt nie', () => {
    const w = mk({ map: 'home' }); expect(w.phase).toBe('home'); w.practice(); const n = w.led.aboard; expect(n).toBeGreaterThan(0); const ev: string[] = []; const p = w.players[0]; p.body.setTranslation({ x: w.truck.pos[0], y: w.truck.pos[1] + 1, z: w.truck.pos[2] + 2.4 }, true); run(w, 0.3); w.command('a', { t: 'interact' }); run(w, 0.4); expect(p.mode).toBe('seat');
    let t = 0; while (t < 25) { p.input.gas = w.truck.speed < 9 ? 1 : 0; w.step(); t += 1 / 60; ev.push(...w.takeEvents().map((e) => e.k)); } expect(w.phase).toBe('home'); expect(w.result).toBeNull(); expect(ev).not.toContain('paid'); even(w);
  });
});
describe('Überschlag', () => {
  it('kostet einmal, Aufrichten ist kostenlos', () => {
    const w = ride(18000), t = w.truck; put(w, 'land1', 40); run(w, 0.4); const q = t.body.rotation(), yaw = t.yaw; void q; t.body.setTranslation({ x: t.pos[0], y: t.pos[1] + 2.4, z: t.pos[2] }, true); t.body.setRotation({ x: Math.sin(yaw / 2), y: 0, z: Math.cos(yaw / 2), w: 0 }, true); let ev: string[] = [];
    run(w, 2.5, () => { ev = ev.concat(w.takeEvents().map((e) => e.k)); }); expect(ev.filter((k) => k === 'rollover').length).toBe(1); const before = w.led.aboard; expect(before).toBeLessThan(18000); w.command('a', { t: 'upright' }); run(w, 1.2); expect(t.up[1]).toBeGreaterThan(0.9); expect(w.led.aboard).toBe(before); even(w);
  });
});
describe('Kurven', () => {
  it('mit mehr Ladung wird der Bogen bei gleichem Lenkeinschlag weiter', () => {
    const m = [0, 18000, 30000].map((n) => { const w = ride(Math.max(1, n)), i = w.players[0].input; put(w, 'land1', 30, 13); let a = w.truck.yaw, sum = 0; for (let k = 0; k < 66; k++) { i.steer = k < 6 ? 0 : -0.8; i.gas = w.truck.speed < 13 ? 1 : 0; w.step(); const d = Math.atan2(Math.sin(w.truck.yaw - a), Math.cos(w.truck.yaw - a)); sum += d; a = w.truck.yaw; } return Math.abs(sum) * 57.3; });
    console.log('Kurve bei 47 km/h, Drehung in 1 s, leer/18000/30000:', m.map((x) => x.toFixed(1) + '°').join(' ')); expect(m[0]).toBeGreaterThan(m[1]); expect(m[1]).toBeGreaterThan(m[2]);
  });
});
