import { beforeAll, describe, expect, it } from 'vitest';
import { Cargo, CELLS, unpack } from '../src/sim/cargo';
import { VEHICLES } from '../src/config';
import { BUCKETS } from '../src/sim/ledger';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { drive, run } from './bot';

beforeAll(async () => { await initPhysics(); });
const DT = 1 / 60, G = 9.81;
const mk = (fill: number) => { const c = new Cargo(), b = VEHICLES.pickup.bed; c.fit(b, b.rim); c.level(); for (let i = 0; i < 120; i++) c.step(0, G, 0, fill, 0, DT); return c; };
const vol = (c: Cargo) => c.h.reduce((a, b) => a + b, 0);
const go = (c: Cargo, s: number, ax: number, az: number, fill: number) => { for (let i = 0; i < s * 60; i++) c.step(ax, G, az, fill, 0, DT); };

describe('Ladung aus festen Scheiben', () => {
  it('liegt im Stand vollkommen still', () => { const c = mk(0.7), a = [...c.h]; go(c, 5, 0, 0, 0.7); expect(Math.max(...c.h.map((v, i) => Math.abs(v - a[i])))).toBeLessThan(1e-6); expect(c.still).toBe(true); });
  it('bleibt bei leichter Fahrt liegen, statt zu schwappen', () => { const c = mk(0.7); c.level(); const a = [...c.h]; for (let i = 0; i < 600; i++) c.step(Math.sin(i * 0.05) * 1.6, G, Math.cos(i * 0.03) * 1.4, 0.7, 0, DT); expect(Math.max(...c.h.map((v, i) => Math.abs(v - a[i])))).toBeLessThan(0.06); });
  it('rutscht in der scharfen Kurve zur Wand und kehrt danach nicht von selbst zurück', () => { const c = mk(0.7), x0 = c.sx; go(c, 1.6, 8.5, 0, 0.7); const x1 = c.sx; expect(Math.abs(x1 - x0)).toBeGreaterThan(0.05); go(c, 6, 0, 0, 0.7); expect(Math.sign(c.sx)).toBe(Math.sign(x1)); expect(Math.abs(c.sx)).toBeGreaterThan(Math.abs(x1) * 0.6); });
  it('Umschichten erhält die Menge', () => { const c = mk(0.7), v = vol(c); go(c, 2, 8, 3, 0.7); go(c, 2, -7, -6, 0.7); expect(vol(c)).toBeCloseTo(v, 3); });
  it('bremst nach vorn und bleibt dort teilweise liegen', () => { const c = mk(0.6), z0 = c.sz; go(c, 1.2, 0, -9, 0.6); const z1 = c.sz; expect(Math.abs(z1 - z0)).toBeGreaterThan(0.03); go(c, 4, 0, 0, 0.6); expect(Math.abs(c.sz - z0)).toBeGreaterThan(Math.abs(z1 - z0) * 0.4); });
  it('gleiche Eingaben ergeben dieselbe Ladung, auch über Speichern hinweg', () => { const a = mk(0.8); go(a, 1, 7, 2, 0.8); const b = new Cargo(); b.fit(VEHICLES.pickup.bed, VEHICLES.pickup.bed.rim); b.restore(JSON.parse(JSON.stringify(a.toJSON()))); go(a, 2, -8, 1, 0.8); go(b, 2, -8, 1, 0.8); const d = Math.max(...a.h.map((v, i) => Math.abs(v - b.h[i]))); expect(d).toBeLessThan(0.02); });
  it('gepackt für die Leitung bleiben die Höhen auf zwei Zentimeter genau', () => { const c = mk(0.8); go(c, 1, 8, 0, 0.8); const u = unpack(c.pack()); expect(u.length).toBe(CELLS); u.forEach((v, i) => expect(Math.abs(v - c.h[i])).toBeLessThan(0.021)); });
  it('auf der ganzen Flucht hat jeder Dollar genau einen Ort', () => { const w = new World({ map: 'smalltown', seed: 1, upgrades: [], vehicle: 'pickup', run: 't' }); w.addPlayer('a'); run(w, 0.3); w.led.release(30000); w.led.move('flow', 'loose', 30000); w.phase = 'decide'; w.command('a', { t: 'flee' }); run(w, 1.9); let t = 0; while ((w.phase as string) !== 'end' && t < 60) { drive(w, 16); w.step(); t += DT; if (w.tick % 20 === 0) expect(BUCKETS.reduce((s, k) => s + w.led.b[k], 0)).toBe(w.led.released); } w.led.check(); });
});
