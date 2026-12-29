import { beforeAll, describe, expect, it } from 'vitest';
import { len, sub } from '../src/core/math';
import { BUCKETS } from '../src/sim/ledger';
import { Traffic } from '../src/sim/npc';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { build, drive, run } from './bot';

beforeAll(async () => { await initPhysics(); });
const mk = (o: Partial<World['o']> = {}) => { const w = new World({ map: 'downtown', seed: 1, upgrades: [], vehicle: 'pickup', run: 't', ...o }); w.addPlayer('a'); run(w, 0.3); return w; };
const A = ['A1e', 'A2b', 'A2s'], B = ['B0w', 'B2', 'B3'];
const flee = (n: number, bonus = false) => { const w = mk(); w.led.release(n); w.led.move('flow', 'loose', n); w.bonusTaken = bonus; w.phase = 'decide'; w.command('a', { t: 'flee' }); run(w, 1.8); return w; };
const sum = (w: World) => expect(BUCKETS.reduce((s, k) => s + w.led.b[k], 0)).toBe(w.led.released);

describe('Downtown: Gold', () => {
  it('Probemünze verfehlt über die offenen Rampen und trifft nach der Reparatur', () => {
    const w = mk(); w.route = 'A'; w.toss(w.players[0]); run(w, 9); expect(w.coinState).toBe('miss'); w.boards = 8; build(w, A); w.toss(w.players[0]); run(w, 12); expect(w.coinState).toBe('hit'); expect(w.led.released).toBe(0);
  });
  for (const [route, parts] of [['A', A], ['B', B]] as const) it(`Weg ${route} bringt mindestens 80 % der 24'000 $ auf die Ladefläche`, () => {
    const w = mk(); w.boards = 9; w.route = route; build(w, parts); w.openVault('main'); for (let i = 0; i < 60 * 24 && w.phase === 'flow'; i++) { w.step(); if (i % 60 === 0) sum(w); }
    expect(w.phase).toBe('decide'); expect(w.led.released).toBe(24000); expect(w.led.aboard).toBeGreaterThan(19000); expect(w.led.aboard).toBeLessThanOrEqual(30000); sum(w);
  });
  it('die Ausfahrtsschranke spart Bretter und lässt drei Wagen auf die kurze Strecke', () => {
    const w = mk(), before = w.boards; expect(w.traffic.length).toBe(0);
    const p = w.players[0], s = w.map.sources.find((x) => x.id === 'schranke')!; p.body.setTranslation({ x: s.p[0], y: 0.8, z: s.p[2] + 1.4 }, true); p.input.yaw = 0; for (let i = 0; i < 60 * 8 && (w.sources.schranke ?? 0) < 1; i++) { p.input.use = true; w.step(); } p.input.use = false;
    expect(w.sources.schranke).toBe(1); expect(w.boards).toBe(before + 3); expect(w.traffic.length).toBe(3);
    run(w, 40); for (const t of w.traffic) { expect(w.map.traffic[t.n].hold!.road).toBe('gasse'); expect(w.locate([t.body.translation().x, 0, t.body.translation().z]).road.id).toBe('gasse'); }
  });
});
describe('Downtown: Flucht', () => {
  for (const [road, v] of [['gasse', 11], ['haupt', 11]] as const) it(`über ${road} ins Versteck, zwei Streifen und Sperren, Fahrt bleibt bezahlbar`, () => {
    const w = flee(20000); expect(w.level).toBe(2); w.command('a', { t: 'mark', road }); let t = 0; const seen = new Set<string>(); while (w.phase === 'drive' && t < 120) { drive(w, v); w.step(); t += 1 / 60; if (w.tick % 30 === 0) { sum(w); seen.add(w.locate(w.truck.pos).road.id); } }
    console.log(`Downtown über ${road}:`, w.result?.kind, 'bezahlt', w.result?.paid, 'Treffer', w.result?.hits, 'Sekunden', w.result?.seconds, [...seen].join('>')); expect(seen.has(road)).toBe(true); expect(w.result?.kind).toBe('paid'); expect(w.result!.paid).toBeGreaterThan(10000);
  });
  it('ein Kegel fliegt weg, kostet einen leichten Rempler und hält das Auto nicht auf', () => {
    const w = flee(10000), i = w.cones.findIndex((c) => c.id === 'kegel-bau'), c = w.cones[i]; w.chasers = []; w.truck.place([c.p[0], c.p[1] + 0.1, c.p[2] + 6], 0); w.truck.body.setLinvel({ x: 0, y: 0, z: -9 }, true); const loose = w.led.b.loose; w.players[0].input.gas = 1; run(w, 1);
    expect(w.down).toContain(i); expect(loose - w.led.b.loose).toBeLessThanOrEqual(Math.ceil(loose / 100) * 2); expect(w.truck.speed).toBeGreaterThan(5); sum(w);
  });
  it('kein Gegenverkehr fährt durch Häuser, Sperren oder Baustellen', () => {
    const w = mk(); w.map.traffic.forEach((_, i) => { const t = new Traffic(w, `x${i}`, i); for (let s = 0; s < t.len; s += 1) { const a = t.at(s); for (const o of w.map.obstacles) { if (o.kind === 'gatebar' || o.dynamic) continue; const dx = a.p[0] - o.p[0], dz = a.p[2] - o.p[2], y = o.yaw ?? 0, lx = Math.abs(dx * Math.cos(y) - dz * Math.sin(y)), lz = Math.abs(dx * Math.sin(y) + dz * Math.cos(y)); expect(Math.abs(a.p[1] - o.p[1]) > 4 || lx > o.s[0] + 0.9 || lz > (o.shape === 'cyl' ? o.s[0] : o.s[2]) + 0.9, `Wagen ${i} bei ${o.id}`).toBe(true); } } });
  });
  it('Speichern mitten in der Flucht ergibt danach dieselbe Fahrt', () => {
    const w = flee(20000, true); run(w, 9, () => drive(w, 10)); const v = World.load(JSON.parse(JSON.stringify(w.save()))); expect(v.led.b).toEqual(w.led.b); expect(v.down).toEqual(w.down); expect(v.traffic.length).toBe(w.traffic.length); expect(len(sub(v.truck.pos, w.truck.pos))).toBeLessThan(0.01); expect(v.level).toBe(3); expect(v.chasers.length).toBe(w.chasers.length); run(v, 1); expect(v.phase).toBe('drive');
  });
});
