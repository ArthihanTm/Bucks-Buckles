/** Sucht Flächen, die von aussen nur ihre unsichtbare Rückseite zeigen: jedes Modell aus 14 Richtungen gerastert. npx tsx tools/pruefung/rueckseiten.ts [name] */
import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { MODELS, parseModels } from '../../src/render/models';
import { MAT } from '../../src/render/uber';
const NAME = Object.fromEntries(Object.entries(MAT).map(([k, v]) => [v, k])), N = 180;
/** im Spiel beidseitig gezeichnet (Laub) oder nur aus der Nähe von einer Seite sichtbar */
const DOPPELT = /^(pine|puff|corn|bush|birke|eiche|busch|mais|gras|farn|blume)/;
for (const f of ['crew', 'cars', 'welt', 'stadt']) { const b = gunzipSync(readFileSync(new URL(`../../public/models/${f}.bbm`, import.meta.url))); parseModels(b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer); }
const D: number[][] = [[0, 0, 1], [0, 0, -1], [1, 0, 0], [-1, 0, 0], [0, 1, 0]]; for (const x of [-1, 1]) for (const z of [-1, 1]) for (const y of [0, 0.5]) D.push([x, y, z]); D.push([0, 0.5, 1]);
const out: { s: number; t: string }[] = [], nur = process.argv[2];
for (const [name, teile] of Object.entries(MODELS)) {
  if (nur ? name !== nur : name.endsWith('_fern') || DOPPELT.test(name)) continue;
  const T: number[] = [], M: number[] = []; for (const t of teile) { const p = t.geo.getAttribute('position'), am = t.geo.getAttribute('am'), I = t.geo.index!; for (let i = 0; i < I.count; i++) { const q = I.getX(i); T.push(p.getX(q) + 0, p.getY(q), p.getZ(q)); if (i % 3 === 0) M.push(am.getY(q)); } }
  let voll = 0, hinten = 0; const je = new Map<string, number>(), ort = new Map<string, number[]>(), seite: [number, string][] = [];
  for (const d of D) { const vv = voll, hh = hinten;
    const l = Math.hypot(d[0], d[1], d[2]), n = d.map((x) => x / l), u = Math.abs(n[1]) > 0.9 ? [1, 0, 0] : ((h) => [n[2] / h, 0, -n[0] / h])(Math.hypot(n[0], n[2])), v = [n[1] * u[2] - n[2] * u[1], n[2] * u[0] - n[0] * u[2], n[0] * u[1] - n[1] * u[0]];
    const P = new Float64Array(T.length); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9; for (let i = 0; i < T.length; i += 3) { for (const [k, a] of [u, v, n].entries()) P[i + k] = T[i] * a[0] + T[i + 1] * a[1] + T[i + 2] * a[2]; x0 = Math.min(x0, P[i]); x1 = Math.max(x1, P[i]); y0 = Math.min(y0, P[i + 1]); y1 = Math.max(y1, P[i + 1]); }
    const s = (N - 2) / Math.max(x1 - x0, y1 - y0, 1e-6), Z = new Float64Array(N * N).fill(-1e9), V = new Float64Array(N * N).fill(-1e9), F = new Int32Array(N * N);
    for (let i = 0; i < T.length; i += 9) {
      const [ax, ay, az, bx, by, bz, cx, cy, cz] = [0, 1, 2, 3, 4, 5, 6, 7, 8].map((q) => (q % 3 === 0 ? (P[i + q] - x0) * s + 1 : q % 3 === 1 ? (P[i + q] - y0) * s + 1 : P[i + q])), A = (bx - ax) * (cy - ay) - (cx - ax) * (by - ay); if (Math.abs(A) < 1e-9) continue;
      for (let y = Math.max(0, Math.ceil(Math.min(ay, by, cy) - 0.5)); y <= Math.min(N - 1, Math.max(ay, by, cy) - 0.5); y++) for (let x = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - 0.5)); x <= Math.min(N - 1, Math.max(ax, bx, cx) - 0.5); x++) {
        const X = x + 0.5, Y = y + 0.5, wb = ((X - ax) * (cy - ay) - (cx - ax) * (Y - ay)) / A, wc = ((bx - ax) * (Y - ay) - (X - ax) * (by - ay)) / A; if (wb < 0 || wc < 0 || wb + wc > 1) continue;
        const z = az + (bz - az) * wb + (cz - az) * wc, k = y * N + x; if (A > 0 && z > V[k]) V[k] = z; if (z > Z[k] + 1e-4 || (z > Z[k] - 1e-4 && A > 0)) { Z[k] = Math.max(z, Z[k]); F[k] = A > 0 ? 1 : -(i / 9 + 1); }
      }
    }
    const nah = Math.max(0.03, 5 / s); for (const [k, f] of F.entries()) if (f) { voll++; if (f < 0 && V[k] < Z[k] - nah) { // liegt gleich dahinter eine Vorderseite, fehlt im Spiel nichts
      hinten++; const i = -f - 1, m = NAME[M[i]]; je.set(m, (je.get(m) ?? 0) + 1); ort.set(m, T.slice(i * 9, i * 9 + 3)); } }
    seite.push([(hinten - hh) / Math.max(1, voll - vv), `${Math.round((Math.atan2(d[0], d[2]) * 180) / Math.PI)}°/${Math.round((Math.asin(n[1]) * 180) / Math.PI)}°`]);
  }
  if (hinten / voll > 0.004) out.push({ s: hinten / voll, t: `${name}: ${[...je].sort((a, b) => b[1] - a[1]).slice(0, 4).map(([m, c]) => `${m} ${((c / voll) * 100).toFixed(1)} % bei ${ort.get(m)!.map((x) => x.toFixed(2)).join('/')}`).join(', ')} | ${seite.sort((a, b) => b[0] - a[0]).slice(0, 3).map(([q, w]) => `${w} ${(q * 100).toFixed(0)} %`).join(', ')}` });
}
for (const o of out.sort((a, b) => b.s - a.s)) console.log(`${(o.s * 100).toFixed(1).padStart(5)} %  ${o.t}`); console.log(`${out.length} Modelle zeigen nennenswert Rückseiten`);
