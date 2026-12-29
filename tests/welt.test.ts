import { beforeAll, describe, expect, it } from 'vitest';
import { Clock } from '../src/core/clock';
import { len, sub, v3 } from '../src/core/math';
import { BUCKETS } from '../src/sim/ledger';
import { onRoad } from '../src/sim/maps/roads';
import { addObstacle } from '../src/sim/terrain';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { build, BOARDS_A, BOARDS_B, drive, run } from './bot';

beforeAll(async () => { await initPhysics(); });
const mk = (o: Partial<World['o']> = {}) => { const w = new World({ map: 'smalltown', seed: 1, upgrades: [], vehicle: 'pickup', run: 't', ...o }); w.addPlayer('a'); run(w, 0.3); return w; };
/** Testzustand: gegebene Ladung, direkt in der Fahrt */
export const loaded = (n: number, o: Partial<World['o']> = {}) => { const w = mk(o); if (n) { w.led.release(n); w.led.move('flow', 'loose', n); } w.phase = 'decide'; w.command('a', { t: 'flee' }); if (!n) { w.phase = 'board'; } run(w, 1.8); return w; };
const sum = (w: World) => { expect(BUCKETS.reduce((s, k) => s + w.led.b[k], 0)).toBe(w.led.released); };

describe('Probemünze', () => {
  it('verfehlt an der offenen Aussenkurve, trifft nach der Reparatur und ist nichts wert', () => {
    const w = mk(); w.toss(w.players[0]); run(w, 8); expect(w.coinState).toBe('miss'); expect(w.takeEvents().some((e) => e.k === 'clang')).toBe(true);
    build(w, BOARDS_A); w.toss(w.players[0]); run(w, 12); expect(w.coinState).toBe('hit'); expect(w.led.released).toBe(0);
  });
  it('trifft auch über den gegrabenen Kanal', () => { const w = mk(); w.route = 'B'; build(w, BOARDS_B); w.toss(w.players[0]); run(w, 9); expect(w.coinState).toBe('hit'); });
});
describe('Goldstrom', () => {
  for (const [route, parts] of [['A', BOARDS_A], ['B', BOARDS_B]] as const) it(`Weg ${route} bringt fast alles an Bord, jeder Dollar bleibt gebucht`, () => {
    const w = mk(); w.route = route; build(w, parts); w.openVault('main'); for (let i = 0; i < 60 * 23 && w.phase === 'flow'; i++) { w.step(); if (i % 30 === 0) sum(w); }
    expect(w.phase).toBe('decide'); expect(w.led.released).toBe(18000); expect(w.led.aboard).toBeGreaterThan(17000); sum(w);
  });
  it('das ungestützte Brett bricht unter Druck und lässt sich im Betrieb reparieren', () => {
    const w = mk(); build(w, ['A1e']); w.openVault('main'); run(w, 12, () => {}); expect(w.byId.get('A2b')!.state).toBe('broken');
    const before = w.led.aboard; w.boards = 5; for (const id of ['A2b', 'A2s']) { const p = w.byId.get(id)!; p.state = 'built'; p.sync(w.w); } run(w, 8); expect(w.led.aboard).toBeGreaterThan(before + 1500); sum(w);
  });
  it('ohne Aussenwand geht der grösste Teil daneben', () => { const w = mk(); w.openVault('main'); run(w, 22); console.log('offene Kurve, an Bord:', w.led.aboard); expect(w.led.b.lost).toBeGreaterThan(9000); sum(w); });
  it('leere Ladefläche endet als kostenloser Neuversuch', () => { const w = mk(); w.route = 'B'; w.openVault('main'); while (w.phase === 'flow') { w.step(); if (w.led.b.loose) w.led.move('loose', 'lost', w.led.b.loose); } expect(w.result?.kind).toBe('empty'); expect(w.led.b.lost).toBe(18000); });
  it('der Pickup nimmt nie mehr als 30 000 $ an', () => { const w = mk(); w.route = 'B'; build(w, BOARDS_B); w.led.release(29500); w.led.move('flow', 'loose', 29500); w.openVault('main'); run(w, 22); expect(w.led.aboard).toBeLessThanOrEqual(30000); expect(w.led.aboard).toBeGreaterThan(29900); });
  it('Kelle schlägt Gold, ohne einen Dollar zu erfinden', () => {
    const w = mk(); build(w, BOARDS_A); w.openVault('main'); run(w, 9); const g = w.groups[20].body.translation(), p = w.players[0]; p.body.setTranslation({ x: g.x, y: g.y + 0.6, z: g.z - 1 }, true); p.input.yaw = Math.PI;
    const a = { ...w.led.b }; p.input.kelle = true; w.step(); w.step(); p.input.kelle = false; w.step(); expect(w.takeEvents().some((e) => e.k === 'swat' && e.n! > 0)).toBe(true); expect(w.led.released - a.flow - a.loose).toBeGreaterThanOrEqual(0); sum(w);
  });
  it('Surfen bis zum Pickup, Biber danach sofort frei', () => {
    const w = mk(); w.route = 'B'; build(w, BOARDS_B); w.openVault('main'); run(w, 6); const p = w.players[0], g = w.groups.map((x) => v3(x.body.translation())).sort((a, b) => a[2] - b[2])[12];
    p.body.setTranslation({ x: g[0], y: g[1] + 0.7, z: g[2] }, true); p.input.jump = true; w.step(); p.input.jump = false; expect(p.mode).toBe('surf'); const lost = w.led.b.lost; let ev: string[] = [];
    run(w, 7, () => { ev = ev.concat(w.takeEvents().map((e) => e.k)); }); expect(p.mode).toBe('foot'); expect(ev).toContain('hop'); expect(w.led.b.lost).toBe(lost); sum(w);
  });
});
describe('Fahrt', () => {
  it('Beschleunigung und Bremsweg folgen dem Lastanteil', () => {
    const m = [0, 18000, 30000].map((n) => {
      const w = loaded(n), i = w.players[0].input; w.chasers = []; w.truck.place([18, 2.8, -101.2], Math.PI / 2 - 0.15); run(w, 0.6); i.gas = 1; let t = 0; while (w.truck.speed < 9 && t < 8) { w.step(); t += 1 / 60; }
      i.gas = 0; i.brake = 1; const p = w.truck.pos; while (w.truck.speed > 0.4) w.step(); return { r: w.truck.r, t, stop: len(sub(w.truck.pos, p)) };
    });
    expect(m[2].t / m[0].t).toBeGreaterThan(1.3); expect(m[1].t).toBeGreaterThan(m[0].t); expect(m[2].stop / m[0].stop).toBeGreaterThan(1.2); expect(m[2].stop / m[0].stop).toBeLessThan(1.55);
    console.log('Lastvergleich 0/18000/30000:', m.map((x) => `r ${x.r.toFixed(2)}: 0-32 km/h ${x.t.toFixed(2)} s, Bremsweg ${x.stop.toFixed(1)} m`).join(' | '));
  });
  it('dieselbe Eingabe ergibt bei 30, 60 und 120 Bildern/s dieselbe Fahrt', () => {
    const go = (fps: number) => { const w = loaded(18000), i = w.players[0].input, c = new Clock(); let k = 0; for (let f = 0; f < fps * 9; f++) c.advance(1 / fps, () => { i.gas = k < 300 ? 1 : 0; i.brake = k > 420 ? 1 : 0; i.steer = k > 90 && k < 200 ? -0.4 : k > 240 ? -0.6 : 0; w.step(); k++; }); while (k < 540) { w.step(); k++; } return { p: w.truck.pos, b: { ...w.led.b }, k }; };
    const [a, b, c] = [30, 60, 120].map(go); expect(a.k).toBe(b.k); expect(len(sub(a.p, b.p))).toBeLessThan(0.02); expect(len(sub(c.p, b.p))).toBeLessThan(0.02); expect(a.b).toEqual(b.b); expect(c.b).toEqual(b.b);
  });
  it('fährt mit dem Startfahrzeug in etwa einer Minute ins Versteck', () => {
    const w = loaded(18000); let t = 0; while (w.phase === 'drive' && t < 110) { drive(w, 12.5); w.step(); t += 1 / 60; if (w.tick % 60 === 0) sum(w); }
    expect(w.result?.kind).toBe('paid'); expect(t).toBeGreaterThan(45); expect(t).toBeLessThan(85); expect(w.result!.paid).toBe(18000 - w.result!.thrown + w.result!.back); expect(w.result!.paid).toBeGreaterThan(16500);
  });
  it('ein Pfosten bei rund 30 km/h kostet 2 400 $, das gerettete Drittel kommt zurück', () => {
    const w = loaded(30000); w.chasers = []; w.traffic = []; const road = w.map.roads.find((r) => r.id === 'land1')!, a = onRoad(road, 80), b = onRoad(road, 88);
    addObstacle(w.w, w.st, { id: 'warnpfosten', kind: 'hazard', shape: 'cyl', p: b.p, yaw: 0, s: [0.3, 1.35, 0.3] });
    w.truck.place([a.p[0], a.p[1] + 0.05, a.p[2]], a.yaw); run(w, 0.4); w.truck.body.setLinvel({ x: a.t[0] * 8.6, y: 0, z: a.t[2] * 8.6 }, true); const before = w.led.aboard;
    let hit: number | undefined; for (let i = 0; i < 90 && !hit; i++) { w.step(); hit = w.takeEvents().find((e) => e.k === 'hit' && e.s === 'warnpfosten')?.v; }
    expect(hit).toBe(2400); expect(before - w.led.aboard).toBe(2400); expect(w.piles.filter((p) => p.value === 800).length).toBe(3); sum(w);
  });
  it('Haufen verfallen nach acht Sekunden und lassen sich nur einmal holen', () => {
    const w = loaded(18000); w.chasers = []; (w as unknown as { spill: (a: number, b: number, c: number[], d: string) => void }).spill(300, 1, w.truck.pos, 'test'); expect(w.piles.length).toBe(3); run(w, 2.5);
    expect(w.piles.length).toBe(3); // direkt neben dem stehenden Wagen wird nichts von selbst zurückgebucht
    const home = w.truck.pos, yaw = w.truck.yaw, q = w.piles[0]; w.piles[1].p[0] += 14; w.piles[2].p[2] += 14; w.truck.place([home[0] - 9, home[1] + 0.1, home[2]], yaw); run(w, 0.2); expect(w.piles.every((p) => p.armed)).toBe(true);
    w.truck.place([q.p[0], home[1] + 0.2, q.p[2]], yaw); run(w, 0.2);
    expect(w.piles.find((p) => p.id === q.id)).toBeUndefined(); expect(w.stats.back).toBe(100); const first = () => w.piles.filter((p) => p.id <= 3).length; expect(first()).toBe(2); // das Umsetzen im Test kann selbst neue Haufen auslösen
    w.truck.place(home, yaw); run(w, 6); expect(first()).toBe(0); expect(w.stats.back % 100).toBe(0); expect(w.led.b.lost).toBeGreaterThanOrEqual(200); sum(w);
  });
  it('Festnahme nach fünf Sekunden Stillstand neben der Streife', () => {
    const w = loaded(18000); let t = 0; while (w.phase === 'drive' && t < 60) { w.step(); t += 1 / 60; } expect(w.result?.kind).toBe('busted'); expect(w.led.b.lost).toBe(18000);
  });
  it('Einfahrt schlägt Festnahme im selben Schritt', () => {
    const w = loaded(18000), g = w.map.gate; w.truck.place([g.p[0] + Math.sin(g.yaw) * 0.4, g.p[1] + 0.05, g.p[2] + Math.cos(g.yaw) * 0.4], g.yaw); w.arrest = 4.999; w.players[0].input.gas = 1; w.truck.body.setLinvel({ x: -Math.sin(g.yaw) * 3, y: 0, z: -Math.cos(g.yaw) * 3 }, true); run(w, 1); expect(w.result?.kind).toBe('paid'); expect(w.result?.paid).toBe(18000);
  });
});
describe('Spielstand', () => {
  it('lädt mitten im Goldstrom und mitten in der Fahrt ohne Geldverlust', () => {
    const w = mk(); build(w, BOARDS_A); w.openVault('main'); run(w, 9); const v = World.load(JSON.parse(JSON.stringify(w.save()))); expect(v.led.toJSON()).toEqual(w.led.toJSON()); expect(v.groups.length).toBe(w.groups.length); expect(v.slotState('A1e')).toBe('built'); run(v, 13); expect(v.phase).toBe('decide'); expect(v.led.aboard).toBeGreaterThan(15000);
    v.command('a', { t: 'flee' }); run(v, 12, () => drive(v, 12)); const u = World.load(JSON.parse(JSON.stringify(v.save()))); expect(u.phase).toBe('drive'); expect(len(sub(u.truck.pos, v.truck.pos))).toBeLessThan(0.01); expect(u.led.toJSON()).toEqual(v.led.toJSON()); let t = 0; while (u.phase === 'drive' && t < 100) { drive(u, 12); u.step(); t += 1 / 60; } expect(u.result?.kind).toBe('paid'); sum(u);
  });
  it('abgenagte Brüstung bleibt nach dem Laden offen', () => { const w = mk(), p = w.players[0]; p.body.setTranslation({ x: w.map.sources[0].p[0], y: 2.2, z: w.map.sources[0].p[2] }, true); run(w, 0.3); p.input.use = true; run(w, 3); p.input.use = false; expect(w.boards).toBe(9); expect(w.st.obstacles.has('bruestung')).toBe(false); expect(World.load(JSON.parse(JSON.stringify(w.save()))).st.obstacles.has('bruestung')).toBe(false); });
});
