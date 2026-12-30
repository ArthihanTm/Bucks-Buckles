import { beforeAll, describe, expect, it } from 'vitest';
import { add, rot, yawQ, type V3 } from '../src/core/math';
import { MAPS } from '../src/sim/maps';
import { bodyOf } from '../src/sim/maps/koerper';
import { onDeck, onRoad, project } from '../src/sim/maps/roads';
import type { MapDef, ObstacleDef } from '../src/sim/maps/types';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { pruefe } from '../tools/pruefung/strassen';
import { drive, run } from './bot';

beforeAll(async () => { await initPhysics(); });
const start = (map: 'smalltown' | 'downtown', n = 10000) => { const w = new World({ map, seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }); w.addPlayer('a'); run(w, 0.3); w.led.release(n); w.led.move('flow', 'loose', n); w.phase = 'decide'; w.command('a', { t: 'flee' }); run(w, 1.9); w.chasers = []; w.traffic.length = 0; w.takeEvents(); return w; };
const maps = Object.values(MAPS) as MapDef[];
/** Hindernis-Umriss gegen die Fahrbahn: positiver Wert = Abstand zum Rand */
const clear = (m: MapDef, o: ObstacleDef) => { let best = 99; const pts: V3[] = o.shape === 'cyl' ? Array.from({ length: 12 }, (_, i) => add(o.p, [Math.cos(i / 1.91) * o.s[0], 0, Math.sin(i / 1.91) * o.s[0]])) : ([[-1, -1], [1, -1], [1, 1], [-1, 1], [0, -1], [0, 1], [-1, 0], [1, 0]] as const).map(([a, b]) => add(o.p, rot(yawQ(o.yaw ?? 0), [a * o.s[0], 0, b * o.s[2]]))); for (const r of m.roads) for (const p of pts) { const q = project(r, p[0], p[2]); if (Math.abs(q.y - o.p[1]) < 6) best = Math.min(best, q.d - r.w); } return best; };

describe('Körper der Umgebung', () => {
  it('jede feste Requisite hat einen Körper in ihrer Grösse, jeder unsichtbare Körper gehört zu etwas Sichtbarem', () => {
    for (const m of maps) {
      const by = new Map<number, ObstacleDef[]>(); for (const o of m.obstacles) if (o.prop !== undefined) (by.get(o.prop) ?? by.set(o.prop, []).get(o.prop)!).push(o);
      const field = m.obstacles.filter((o) => o.id === 'maisfeld');
      m.props.forEach((p, i) => {
        if (p.asset === 'corn') { expect(field.some((o) => { const d = rot(yawQ(-(o.yaw ?? 0)), [p.p[0] - o.p[0], 0, p.p[2] - o.p[2]]); return Math.abs(d[0]) < o.s[0] + 0.35 && Math.abs(d[2]) < o.s[2] + 0.35; }), `Mais ${p.p}`).toBe(true); return; }
        expect(bodyOf(p.asset), `${m.id}: ${p.asset} ohne Körper`).toBeTruthy(); const l = by.get(i)!; expect(l?.length, `${m.id}: ${p.asset}`).toBeGreaterThan(0); for (const o of l) expect(Math.hypot(o.p[0] - p.p[0], o.p[2] - p.p[2])).toBeLessThan(6 * p.s);
      });
      for (const o of m.obstacles) if (o.hidden && o.prop === undefined) expect(['maisfeld', 'stuetzmauer', 'tor-l', 'tor-r', 'waschsalon-rueckwand', 'haus', 'tresor-l', 'tresor-r', 'tresor-h', 'muehlsperre'], `unsichtbar ohne Bild: ${o.id}`).toContain(o.id);
    }
  });
  it('keine Pflanze und kein Feld ragt mit seinem Körper über eine Fahrbahn', () => { for (const m of maps) for (const o of m.obstacles) if (o.prop !== undefined || o.id === 'maisfeld') { const c = clear(m, o), tor = o.id.startsWith('tor'); if (!tor) expect(c, `${m.id}: ${o.id} bei ${o.p.map((x) => x.toFixed(1))}`).toBeGreaterThan(0.15); } });
  it('Strassennetz ohne Lücken, Stufen und durchstossende Erde', () => { for (const m of maps) for (const up of m.id === 'smalltown' ? [[], ['mill']] : [[]]) expect(pruefe(m, up)).toEqual([]); });

  const kinds = ['tree', 'bush', 'rock', 'stump', 'corn', 'pole', 'statue', 'planter', 'bench', 'crane', 'site'];
  for (const kind of kinds) for (const v of [8, 27]) it(`${kind} hält das Fahrzeug bei ${Math.round(v * 3.6)} km/h auf und kostet nur einmal`, () => {
    const m = maps.find((x) => x.id !== 'home' && x.obstacles.some((o) => o.kind === kind && !o.group)); if (!m) return; const w = start(m.id as 'smalltown'); const flat = (o: ObstacleDef, d: V3) => [0, 1.5, 3, 5, 7].every((k) => Math.abs(m.height(o.p[0] - d[0] * k, o.p[2] - d[2] * k) - m.height(o.p[0], o.p[2])) < 0.45);
    let pick: { o: ObstacleDef; d: V3 } | null = null; for (const o of m.obstacles) { if (o.kind !== kind || o.group) continue; for (let a = 0; a < 8 && !pick; a++) { const d: V3 = [Math.sin(a * 0.785), 0, Math.cos(a * 0.785)]; if (!flat(o, d)) continue; const block = m.obstacles.some((q) => q.id !== o.id && [2, 4, 6, 8].some((k) => Math.hypot(q.p[0] - (o.p[0] - d[0] * k), q.p[2] - (o.p[2] - d[2] * k)) < Math.max(q.s[0], q.s[2]) + 2.2)); if (!block) pick = { o, d }; } if (pick) break; }
    expect(pick, `kein freier Anlauf für ${kind}`).toBeTruthy(); const { o, d } = pick!, reach = o.shape === 'cyl' ? o.s[0] : Math.max(o.s[0], o.s[2]), from: V3 = [o.p[0] - d[0] * (reach + 5), 0, o.p[2] - d[2] * (reach + 5)]; from[1] = m.height(from[0], from[2]) + 0.75;
    w.truck.place(from, Math.atan2(-d[0], -d[2])); run(w, 0.25); w.truck.body.setLinvel({ x: d[0] * v, y: 0, z: d[2] * v }, true); w.takeEvents(); const before = w.led.b.loose; let hits = 0, max = -99; const i = w.players[0].input;
    for (let k = 0; k < 150; k++) { i.gas = 1; i.brake = 0; i.steer = 0; w.step(); const p = w.truck.pos; max = Math.max(max, (p[0] - o.p[0]) * d[0] + (p[2] - o.p[2]) * d[2]); for (const e of w.takeEvents()) if (e.k === 'hit' && (e.v ?? 0) > 0 && e.s === o.id) hits++; }
    const side = Math.abs((w.truck.pos[0] - o.p[0]) * d[2] - (w.truck.pos[2] - o.p[2]) * d[0]); if (side < 1) expect(max, 'durch das Hindernis gefahren').toBeLessThan(reach * 0.8); expect(hits).toBeGreaterThan(0); expect(hits).toBeLessThanOrEqual(3); expect(before - w.led.b.loose).toBeLessThanOrEqual(Math.ceil(before * 0.42)); w.led.check();
  });
  it('dauernder Druck gegen das Maisfeld kostet nur einmal', () => { const w = start('smalltown'), r = w.map.roads.find((x) => x.id === 'mais')!, q = onRoad(r, 89, 0, 0.7); w.truck.place(q.p, q.yaw - Math.PI / 2); run(w, 0.3); w.takeEvents(); let hits = 0; const i = w.players[0].input; for (let k = 0; k < 420; k++) { i.gas = 1; i.steer = 0; w.step(); for (const e of w.takeEvents()) if (e.k === 'hit' && (e.v ?? 0) > 0) hits++; } expect(hits).toBe(1); expect(w.truck.speed).toBeLessThan(1); });
  it('die Maisroute bleibt ganz befahrbar', () => { const w = start('smalltown'); w.command('a', { t: 'mark', road: 'mais' }); let t = 0; const seen = new Set<string>(); while (w.phase === 'drive' && t < 40 && !seen.has('land1')) { drive(w, 11); w.step(); t += 1 / 60; seen.add(w.locate(w.truck.pos).road.id); for (const e of w.takeEvents()) if (e.k === 'hit') expect(e.s, `Anstoss auf der Maisroute: ${e.s}`).not.toMatch(/^maisfeld|^baum|^busch|^fels/); } expect([...seen]).toContain('mais'); expect([...seen]).toContain('land1'); });
  it('wer neben der Strasse festsitzt, kommt samt Ladung auf eine Fahrbahn zurück, nie in den Graben', () => {
    for (const map of ['smalltown', 'downtown'] as const) { const probe = start(map); for (const road of probe.map.roads) for (let s = 6; s < road.length; s += 34) for (const off of [-7, 7]) {
      const w = start(map), q = onRoad(w.map.roads.find((r) => r.id === road.id)!, s, off), y = w.map.height(q.p[0], q.p[2]); w.truck.place([q.p[0], y + 0.8, q.p[2]], q.yaw); run(w, 3, () => drive(w, 8)); if (w.phase !== 'drive') continue;
      w.truck.speed = 0; const before = w.led.aboard; w.command('a', { t: 'upright' }); run(w, 0.05); expect(onDeck(w.map.roads, w.truck.pos), `${map} ${road.id} bei ${s} m: ${w.truck.pos.map((x) => x.toFixed(1))}`).toBe(true); expect(w.led.aboard).toBe(before);
    } }
  });
  it('Biber laufen nicht durch Stämme und Maisreihen', () => {
    for (const kind of ['tree', 'corn']) { const w = new World({ map: 'smalltown', seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }), p = w.addPlayer('a')!; run(w, 0.3); const o = kind === 'tree' ? w.map.obstacles.filter((x) => x.kind === 'tree').sort((a, b) => Math.hypot(a.p[0], a.p[2]) - Math.hypot(b.p[0], b.p[2]))[0] : w.map.obstacles.find((x) => x.id === 'maisfeld')!; const d: V3 = kind === 'tree' ? [0, 0, -1] : rot(yawQ(o.yaw ?? 0), [Math.sign(1), 0, 0]); const r = w.map.roads.find((x) => x.id === 'mais')!, s = kind === 'corn' ? project(r, o.p[0], o.p[2]) : null, q = s ? onRoad(r, s.s).p : ([o.p[0], 0, o.p[2] + 3] as V3); void d;
      const dir: V3 = [o.p[0] - q[0], 0, o.p[2] - q[2]], l = Math.hypot(dir[0], dir[2]); p.body.setTranslation({ x: q[0], y: w.map.height(q[0], q[2]) + 1, z: q[2] }, true); p.input.yaw = Math.atan2(-dir[0], -dir[2]); let far = -99; for (let k = 0; k < 240; k++) { p.input.mz = -1; w.step(); const a = p.body.translation(); far = Math.max(far, ((a.x - o.p[0]) * dir[0] + (a.z - o.p[2]) * dir[2]) / l); } const side = p.body.translation(); const off = Math.abs(((side.x - o.p[0]) * dir[2] - (side.z - o.p[2]) * dir[0]) / l); if (off < 0.3) expect(far, kind).toBeLessThan(0.1); }
  });
});

describe('Zu Fuss', () => {
  /** geht wie ein Mensch: geradeaus, bei Hängern kurz seitlich und springen */
  const walk = (w: World, x: number, z: number, max = 16) => {
    const pl = w.players[0], pos = () => w.view().players[0].p, i = pl.input; let last = pos(), still = 0, side = 0, until = 0, tries = 0;
    for (let n = 0; n < max * 60; n++) {
      const p = pos(), d = Math.hypot(x - p[0], z - p[2]); if (d < 1.2) { i.mz = 0; return true; }
      i.yaw = Math.atan2(-(x - p[0]), -(z - p[2])) + (n < until ? side : 0); i.mz = 1; i.jump = still > 14; w.step();
      if (Math.hypot(p[0] - last[0], p[2] - last[2]) < 0.02) still++; else still = Math.max(0, still - 1); last = p; if (still > 16) { tries++; side = tries % 2 ? 1.25 : -1.25; until = n + 30 + tries * 27; still = 0; }
    }
    i.mz = 0; return false;
  };
  it('neben keiner Strasse steht im Gelände eine Stufe', () => {
    for (const m of maps) { const bad: string[] = []; for (const r of m.roads) { if (r.deck) continue; for (const q of r.samples) for (const s of [-1, 1]) for (let e = 0; e < 9; e += 0.3) { const at = (k: number) => m.height(q.p[0] + q.n[0] * s * (r.w + k), q.p[2] + q.n[2] * s * (r.w + k)), k = Math.abs(at(e + 0.1) - at(e)) / 0.1; if (k > 5) bad.push(`${m.id} ${r.id} ${q.s.toFixed(0)} m, ${e.toFixed(1)} m neben dem Rand: Steigung ${k.toFixed(1)}`); } } expect(bad.slice(0, 6), `${bad.length}`).toEqual([]); }
  });
  it('Downtown: der gerade Weg vom Start zur Rampenkurve ist begehbar', () => {
    const w = new World({ map: 'downtown', seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }); w.addPlayer('a'); run(w, 0.3); let n = 0; const i = w.players[0].input, p = () => w.view().players[0].p;
    while (Math.hypot(15.1 - p()[0], -15 - p()[2]) > 1.2 && n++ < 9 * 60) { i.yaw = Math.atan2(-(15.1 - p()[0]), -(-15 - p()[2])); i.mz = 1; w.step(); } expect(n / 60).toBeLessThan(8);
  });
  for (const map of ['smalltown', 'downtown'] as const) it(`${map}: jede Baustelle ist vom Start aus erreichbar`, () => {
    const probe = new World({ map, seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }), at = probe.pieces.filter((p) => p.def.slot).map((p) => ({ id: p.def.id, x: (p.def.a[0] + p.def.b[0]) / 2, z: (p.def.a[2] + p.def.b[2]) / 2 }));
    expect(at.length).toBeGreaterThan(3); const bad: string[] = [];
    for (const s of at) { const w = new World({ map, seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }); w.addPlayer('a'); run(w, 0.3); const ok = [[-0.6, 1.7], [0.9, 1.5], [-1.6, 0.4], [1.5, -0.6], [0, -1.7]].some(([a, b]) => walk(w, s.x + a, s.z + b)); if (!ok) bad.push(s.id); }
    expect(bad).toEqual([]);
  });
});
