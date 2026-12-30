/** Sucht umgestülpte Hüllen: geschlossene Körper mit negativem Rauminhalt. npx tsx tools/pruefung/huellen.ts */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { MODELS, parseModels } from '../../src/render/models';
import { MAT } from '../../src/render/uber';
const NAME = Object.fromEntries(Object.entries(MAT).map(([k, v]) => [v, k]));
for (const f of ['crew', 'cars', 'welt', 'stadt']) { const b = gunzipSync(readFileSync(new URL(`../../public/models/${f}.bbm`, import.meta.url))); parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); }
let n = 0, alle = 0; const out: string[] = [];
for (const [name, teile] of Object.entries(MODELS)) for (const t of teile) {
  const p = t.geo.getAttribute('position'), am = t.geo.getAttribute('am'), I = t.geo.index!, weld = new Map<string, number>(), id: number[] = [];
  for (let i = 0; i < p.count; i++) { const k = `${Math.round(p.getX(i) * 4000)},${Math.round(p.getY(i) * 4000)},${Math.round(p.getZ(i) * 4000)}`; id.push(weld.get(k) ?? (weld.set(k, i), i)); }
  const up = id.map((_, i) => i), find = (a: number): number => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; };
  for (let i = 0; i < I.count; i += 3) { const a = find(id[I.getX(i)]); for (const q of [1, 2]) up[find(id[I.getX(i + q)])] = a; }
  const vol = new Map<number, { v: number; c: number[]; m: number; e: Map<string, number>; n: number }>();
  for (let i = 0; i < I.count; i += 3) {
    const k = [0, 1, 2].map((q) => id[I.getX(i + q)]), r = find(k[0]), o = vol.get(r) ?? vol.set(r, { v: 0, c: [p.getX(k[0]), p.getY(k[0]), p.getZ(k[0])], m: am.getY(I.getX(i)), e: new Map(), n: 0 }).get(r)!;
    const [a, b, c] = k.map((q) => [p.getX(q) - o.c[0], p.getY(q) - o.c[1], p.getZ(q) - o.c[2]]); o.v += (a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6; o.n++;
    for (const [x, y] of [[k[0], k[1]], [k[1], k[2]], [k[2], k[0]]]) if (x !== y) { const s = x < y ? `${x}_${y}` : `${y}_${x}`; o.e.set(s, (o.e.get(s) ?? 0) + (x < y ? 1 : -1)); }
  }
  for (const o of vol.values()) { alle++; const offen = [...o.e.values()].filter((x) => x).length / o.e.size; if (o.n > 7 && offen < 0.02 && o.v < -1e-6) { n++; out.push(`${name}/${t.name} ${NAME[o.m]} ${o.n} Dreiecke, ${(o.v * 1000).toFixed(3)} l bei ${o.c.map((x) => x.toFixed(2)).join(' ')}`); } }
}
const g = new Map<string, number>(); for (const l of out) { const k = l.split(' ').slice(0, 2).join(' '); g.set(k, (g.get(k) ?? 0) + 1); }
for (const [k, c] of [...g].sort((a, b) => b[1] - a[1]).slice(0, 40)) console.log(c, k); console.log(`${n} von ${alle} Hüllen umgestülpt`); if (process.argv[2]) console.log(out.filter((l) => l.startsWith(process.argv[2])).slice(0, 12).join('\n'));
