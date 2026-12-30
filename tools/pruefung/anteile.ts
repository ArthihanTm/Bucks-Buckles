/** Wo stecken die Dreiecke eines Modells? Nach Werkstoff und Grösse der Einzelteile. npx tsx tools/pruefung/anteile.ts pickup */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { MODELS, parseModels } from '../../src/render/models';
import { MAT } from '../../src/render/uber';
const NAME = Object.fromEntries(Object.entries(MAT).map(([k, v]) => [v, k]));
for (const f of ['crew', 'cars', 'welt', 'stadt']) { const b = gunzipSync(readFileSync(new URL(`../../public/models/${f}.bbm`, import.meta.url))); parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); }
for (const name of process.argv.slice(2)) {
  const mat = new Map<string, number>(), teil = new Map<string, number>(), gr = [0.02, 0.05, 0.1, 0.25, 0.6, 9].map((g) => ({ g, n: 0, k: 0 })), viel: [number, string][] = []; let alle = 0;
  for (const t of MODELS[name]) {
    const p = t.geo.getAttribute('position'), am = t.geo.getAttribute('am'), I = t.geo.index!, weld = new Map<string, number>(), id: number[] = [];
    for (let i = 0; i < p.count; i++) { const k = `${Math.round(p.getX(i) * 4000)},${Math.round(p.getY(i) * 4000)},${Math.round(p.getZ(i) * 4000)}`; id.push(weld.get(k) ?? (weld.set(k, i), i)); }
    const up = id.map((_, i) => i), find = (a: number): number => { while (up[a] !== a) a = up[a] = up[up[a]]; return a; };
    for (let i = 0; i < I.count; i += 3) { const a = find(id[I.getX(i)]); for (const q of [1, 2]) up[find(id[I.getX(i + q)])] = a; }
    const c = new Map<number, { n: number; lo: number[]; hi: number[]; m: number }>();
    for (let i = 0; i < I.count; i += 3) { const r = find(id[I.getX(i)]), o = c.get(r) ?? c.set(r, { n: 0, lo: [9e9, 9e9, 9e9], hi: [-9e9, -9e9, -9e9], m: am.getY(I.getX(i)) }).get(r)!; o.n++; for (let q = 0; q < 3; q++) { const v = I.getX(i + q); [p.getX(v), p.getY(v), p.getZ(v)].forEach((x, a) => { o.lo[a] = Math.min(o.lo[a], x); o.hi[a] = Math.max(o.hi[a], x); }); } const mm = NAME[am.getY(I.getX(i))]; mat.set(mm, (mat.get(mm) ?? 0) + 1); }
    teil.set(t.name, I.count / 3); alle += I.count / 3;
    for (const o of c.values()) { const s = Math.max(...o.hi.map((x, a) => x - o.lo[a])), e = gr.find((x) => s <= x.g) ?? gr[5]; e.n += o.n; e.k++; viel.push([o.n, `${NAME[o.m]} ${s.toFixed(2)} m bei ${o.lo.map((x, a) => ((x + o.hi[a]) / 2).toFixed(2)).join(' ')}`]); }
  }
  console.log(`${name}: ${alle}\n  Teile ${[...teil].map(([a, b]) => `${a} ${b}`).join(', ')}\n  Werkstoff ${[...mat].sort((a, b) => b[1] - a[1]).slice(0, 14).map(([a, b]) => `${a} ${b}`).join(', ')}\n  Grösse ${gr.map((x) => `≤${x.g} m: ${x.n} in ${x.k}`).join(' | ')}\n  ${viel.sort((a, b) => b[0] - a[0]).slice(0, 16).map(([a, b]) => `${a} ${b}`).join('\n  ')}`);
}
