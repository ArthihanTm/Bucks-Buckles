// Prüft das Strassennetz: Lücken an Schnittstellen, Erde über der Fahrbahn, schwebende Ränder. npx tsx tools/pruefung/strassen.ts
import { knots, knotSheets, span } from '../../src/sim/roadmesh';
import { MAPS } from '../../src/sim/maps';
import { onRoad } from '../../src/sim/maps/roads';
import { terrainMesh } from '../../src/sim/terrain';
import type { MapDef } from '../../src/sim/maps/types';

export function ground(m: MapDef) {
  const { xs, zs, pos } = terrainMesh(m), n = xs.length, cell = (a: number[], v: number) => { let lo = 0, hi = a.length - 2; while (lo < hi) { const k = (lo + hi + 1) >> 1; if (a[k] <= v) lo = k; else hi = k - 1; } return lo; };
  return (x: number, z: number) => { const i = cell(xs, x), j = cell(zs, z), u = (x - xs[i]) / (xs[i + 1] - xs[i]), v = (z - zs[j]) / (zs[j + 1] - zs[j]), y = (a: number, b: number) => pos[(b * n + a) * 3 + 1]; const A = y(i, j), B = y(i + 1, j), C = y(i, j + 1), D = y(i + 1, j + 1); return u + v < 1 ? A + (B - A) * u + (C - A) * v : D + (C - D) * (1 - u) + (B - D) * (1 - v); };
}
export interface Fund { karte: string; was: string; wo: string; mass: number; p: [number, number] }
export function pruefe(m: MapDef, up: string[]): Fund[] {
  const g = ground(m), out: Fund[] = [], yard = (p: [number, number]) => m.id !== 'home' && p[1] < 0.1 && p[0] > -14 && p[0] < 4, /* Stützmauer am Ladeplatz: der Hang steht mit Absicht über der Kante */ add = (was: string, wo: string, mass: number, p: [number, number]) => !yard(p) && out.push({ karte: m.id, was, wo, mass: +mass.toFixed(3), p: [+p[0].toFixed(1), +p[1].toFixed(1)] });
  for (const r of m.roads) {
    if (r.needs && !up.includes(r.needs)) continue; const [a, b] = span(m, up, r); if (b - a < 0.3) { add('Band fehlt', r.id, b - a, [0, 0]); continue; }
    for (let s = a; s <= b; s += 0.5) for (const o of [-1, -0.6, 0, 0.6, 1]) { const q = onRoad(r, s, o * r.w).p, h = g(q[0], q[2]) - q[1]; if (h > -0.015) add('Erde über Fahrbahn', r.id, h, [q[0], q[2]]); if (!r.deck && h < -0.75) add('Fahrbahn schwebt', r.id, h, [q[0], q[2]]); }
  }
  for (const k of knots(m, up)) {
    const S = knotSheets(m, up, k); for (const s of S.road) for (let i = 0; i < s.pos.length; i += 3) { const h = g(s.pos[i], s.pos[i + 2]) - s.pos[i + 1]; if (h > -0.015) add('Erde über Fahrbahn', `Knoten ${k.id}`, h, [s.pos[i], s.pos[i + 2]]); if (h < -0.75) add('Fahrbahn schwebt', `Knoten ${k.id}`, h, [s.pos[i], s.pos[i + 2]]); }
    for (const arm of k.arms) { // Schnittstelle: das Knotenstück muss bis unter das Band reichen und gleich hoch liegen
      const s = arm.rev ? arm.r.length - arm.cut : arm.cut; for (const o of [-0.95, 0, 0.95]) { const q = onRoad(arm.r, s, o * arm.r.w).p; let d = 9, y = 0; for (const t of S.road) for (let i = 0; i < t.pos.length; i += 3) { const e = Math.hypot(t.pos[i] - q[0], t.pos[i + 2] - q[2]); if (e < d) { d = e; y = t.pos[i + 1]; } } if (d > 0.75) add('Lücke', `${k.id}/${arm.r.id}`, d, [q[0], q[2]]); else if (d < 0.2 && Math.abs(y - q[1]) > 0.05) add('Stufe', `${k.id}/${arm.r.id}`, y - q[1], [q[0], q[2]]); }
    }
  }
  return out;
}
if (process.argv[1]?.endsWith('strassen.ts')) for (const m of Object.values(MAPS)) for (const up of m.id === 'smalltown' ? [[], ['mill']] : [[]]) { const f = pruefe(m, up), by = new Map<string, Fund[]>(); for (const x of f) (by.get(`${x.was} · ${x.wo}`) ?? by.set(`${x.was} · ${x.wo}`, []).get(`${x.was} · ${x.wo}`)!).push(x); console.log(`${m.id} ${up.join('+') || '-'}: Knoten ${knots(m, up).map((k) => `${k.id}(${k.arms.map((a) => a.cut.toFixed(1)).join('/')})`).join(' ')}`); for (const [k, l] of by) { const w = l.reduce((a, b) => (Math.abs(b.mass) > Math.abs(a.mass) ? b : a)); console.log(`  ${k}: ${l.length}×, stärkste ${w.mass} m bei ${w.p.join(', ')}`); } }
