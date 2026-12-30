import { readdirSync, readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import { coarse, linkFar, MODELS, parseModels, solid } from '../src/render/models';
import { MAT } from '../src/render/uber';
import { MAPS } from '../src/sim/maps';
import type { MapDef } from '../src/sim/maps/types';

const root = new URL('../', import.meta.url), read = (p: string) => readFileSync(new URL(p, root));
for (const f of ['crew', 'cars', 'welt', 'stadt']) { const b = gunzipSync(read(`public/models/${f}.bbm`)); parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); } linkFar();

/** alles, was auf den Karten steht und aus der Ferne grob gezeigt wird */
const used = new Set((Object.values(MAPS) as MapDef[]).flatMap((m) => [...m.props.map((p) => p.asset), ...m.obstacles.flatMap((o) => (o.asset && !o.hidden ? [o.asset] : []))]));
describe('Modelle', () => {
  it('jedes im Renderer fest benannte Modell liegt in den Dateien', () => {
    const used = new Map<string, string>(); for (const f of readdirSync(new URL('src/render/', root))) if (f.endsWith('.ts')) for (const m of read(`src/render/${f}`).toString().matchAll(/\b(?:make|solid|coinMesh|put)\((?:quality \? )?'([a-z_0-9]+)'/g)) used.set(m[1], f);
    expect(used.size).toBeGreaterThan(20); expect([...used].filter(([n]) => !MODELS[n])).toEqual([]);
  });
  it('jede Requisite und jedes Hindernis der Karten hat ein Modell', () => {
    for (const m of Object.values(MAPS) as MapDef[]) { const a = new Set([...m.props.map((p) => p.asset), ...m.obstacles.flatMap((o) => (o.asset && !o.hidden ? [o.asset] : []))]); expect([...a].filter((n) => !MODELS[n]), m.id).toEqual([]); }
  });
  it('jedes Dreieck ist heil: gültige Ecken, keine Kante läuft quer durch das Modell', () => {
    const bad: string[] = []; for (const [n, m] of Object.entries(MODELS)) for (const p of m) { const x = p.geo.index!, q = p.geo.getAttribute('position'), nn = p.geo.getAttribute('normal'); let top = 0, gegen = 0; for (let i = 0; i < x.count; i++) top = Math.max(top, x.getX(i)); if (top !== q.count - 1) bad.push(`${n}/${p.name}: höchste Ecke ${top} von ${q.count}`);
      for (let i = 0; i < x.count; i += 3) { const [a, b, c] = [0, 1, 2].map((k) => x.getX(i + k)), u = [q.getX(b) - q.getX(a), q.getY(b) - q.getY(a), q.getZ(b) - q.getZ(a)], v = [q.getX(c) - q.getX(a), q.getY(c) - q.getY(a), q.getZ(c) - q.getZ(a)]; if ((u[1] * v[2] - u[2] * v[1]) * nn.getX(a) + (u[2] * v[0] - u[0] * v[2]) * nn.getY(a) + (u[0] * v[1] - u[1] * v[0]) * nn.getZ(a) < 0) gegen++; }
      if (gegen > (x.count / 3) * 0.25) bad.push(`${n}/${p.name}: ${((gegen / x.count) * 300).toFixed(0)} % der Dreiecke gegen ihre Normale gewickelt`); }
    expect(bad).toEqual([]);
  });
  it('Fernmodelle behalten auch dünne Teile: kein Mast verschwindet unter seinem Laternenkopf', () => {
    /** Breite des Umrisses in 14 Höhen, von vorn und von der Seite zusammen */
    const cut = (g: ReturnType<typeof solid>) => { const p = g.getAttribute('position'), x = g.index!, b = g.boundingBox!, h = b.max.y - b.min.y; return Array.from({ length: 14 }, (_, k) => { const y = b.min.y + (h * (k + 0.5)) / 14; let l = 1e9, r = -1e9, f = 1e9, e = -1e9; for (let i = 0; i < x.count; i += 3) for (let j = 0; j < 3; j++) { const u = x.getX(i + j), v = x.getX(i + ((j + 1) % 3)), a = p.getY(u) - y, c = p.getY(v) - y; if (a * c > 0 || a === c) continue; const t = a / (a - c), X = p.getX(u) + (p.getX(v) - p.getX(u)) * t, Z = p.getZ(u) + (p.getZ(v) - p.getZ(u)) * t; l = Math.min(l, X); r = Math.max(r, X); f = Math.min(f, Z); e = Math.max(e, Z); } return r < l ? 0 : r - l + e - f; }); };
    const bad: string[] = []; for (const n of used) {
      const g = solid(n), f = coarse(g).geo; if (f === g) continue; const a = cut(g), b = cut(f), w = a.map((x, i) => (x > 0.04 && b[i] < x * 0.4 ? `${n} auf Höhe ${i}/14: ${b[i].toFixed(2)} statt ${x.toFixed(2)} m` : '')).filter(Boolean); if (w.length > 2) bad.push(w[0] + ` (${w.length})`);
    } expect(bad).toEqual([]);
  });
  it('Fernmodelle behalten ihre Materialien: aus Putz wird in der Ferne kein Ziegel', () => {
    const area = (g: ReturnType<typeof solid>) => { const p = g.getAttribute('position'), m = g.getAttribute('am'), x = g.index!, o = new Map<number, number>(); let all = 0; for (let i = 0; i < x.count; i += 3) { const [a, b, c] = [0, 1, 2].map((k) => x.getX(i + k)), u = [p.getX(b) - p.getX(a), p.getY(b) - p.getY(a), p.getZ(b) - p.getZ(a)], v = [p.getX(c) - p.getX(a), p.getY(c) - p.getY(a), p.getZ(c) - p.getZ(a)], s = Math.hypot(u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]) / 2; o.set(m.getY(a), (o.get(m.getY(a)) ?? 0) + s); all += s; } return { o, all }; };
    const bad: string[] = []; for (const n of used) { const g = solid(n), f = coarse(g).geo; if (f === g) continue; const a = area(g), b = area(f); for (const k of b.o.keys()) if (!a.o.has(k)) bad.push(`${n}: Material ${k} erfunden`); for (const [k, s] of a.o) if (k !== MAT.dunkel /* unsichtbare Unterlage hinter Ziegeln und Scheiben */ && s > a.all * 0.05 && (b.o.get(k) ?? 0) < s * 0.35) bad.push(`${n}: Material ${k} hat noch ${(((b.o.get(k) ?? 0) / s) * 100).toFixed(0)} % seiner Fläche`); }
    expect(bad).toEqual([]);
  });
});
