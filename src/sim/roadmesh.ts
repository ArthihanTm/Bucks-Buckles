import type { SurfaceId } from '../config';
import { clamp, smooth, type V3 } from '../core/math';
import { noise2 } from '../core/rng';
import { onRoad, project } from './maps/roads';
import type { MapDef, Road } from './maps/types';

/**
 * Strassennetz als geschlossene Fläche. Strecken bleiben Bänder, jeder Knoten und jedes offene Ende bekommt ein eigenes Stück aus dem
 * Abstandsfeld aller Arme: ausgerundete Ecken, runde Enden, gemeinsame Höhe. Bild und Kollision benutzen dieselben Dreiecke.
 */
export interface Arm { r: Road; rev: boolean; /** ab hier übernimmt das Band, gemessen vom Knoten */ cut: number; dir: [number, number] }
export interface Knot { id: string; p: V3; arms: Arm[]; pairs: [number, number, number][]; /** Richtung in eine Brücke hinein: dort endet die Fahrbahn gerade */ deck: [number, number] | null; town: boolean }
export interface Profile { d: number; y: number; mat: string; ao: number }
/** Querschnitt neben der Fahrbahn, d ab Fahrbahnrand. Das Material gilt bis zum nächsten Punkt. */
export const SHOULDER: Profile[] = [{ d: 0, y: 0, mat: 'shoulder', ao: 0.9 }, { d: 0.14, y: -0.035, mat: 'shoulder', ao: 1 }, { d: 0.62, y: -0.1, mat: 'shoulder', ao: 0.92 }, { d: 1.35, y: -0.46, mat: '', ao: 0.8 }];
export const KERB: Profile[] = [{ d: 0, y: 0, mat: 'kerb', ao: 0.6 }, { d: 0.07, y: 0.1, mat: 'kerb', ao: 1 }, { d: 0.42, y: 0.11, mat: 'pave', ao: 1 }, { d: 1.5, y: 0.03, mat: 'pave', ao: 0.95 }, { d: 2.1, y: -0.4, mat: '', ao: 0.8 }];
/** Ausgefranster Rand von Kies und Erde, überall gleich an derselben Stelle der Welt */
export const rag = (x: number, z: number) => 1 + noise2(x * 0.42 + 11, z * 0.42) * 0.42;
const RANK: Partial<Record<SurfaceId, number>> = { road: 2, concrete: 1 };
const rank = (r: Road) => RANK[r.surface] ?? 0;

const FILLET = 4.2, BLEND = 3;
interface Field { all: number; /** nur Asphalt */ hard: number; /** Asphalt und Beton */ firm: number; y: number; cut: number; shoulder: number }
const union = (e: number[], ok: (i: number) => boolean, pairs: Knot['pairs']) => {
  let m = Infinity; for (let i = 0; i < e.length; i++) if (ok(i)) m = Math.min(m, e[i]);
  for (const [i, j, k] of pairs) if (k > 0.05 && ok(i) && ok(j)) m = Math.min(m, Math.max(k, Math.min(e[i], e[j])) - Math.hypot(Math.max(k - e[i], 0), Math.max(k - e[j], 0)));
  return m;
};
function field(k: Knot, x: number, z: number): Field {
  const e: number[] = [], y: number[] = [], sn: number[] = []; let mi = 0;
  k.arms.forEach((a, i) => { const q = project(a.r, x, z), s = a.rev ? a.r.length - q.s : q.s, far = s > a.r.length * 0.55; e.push(far ? 99 : q.d - a.r.w); y.push(q.y); sn.push(s); if (e[i] < e[mi]) mi = i; });
  let w = 0, h = 0; for (let i = 0; i < e.length; i++) { const q = clamp((e[mi] + BLEND - e[i]) / BLEND, 0, 1) ** 2; w += q; h += q * y[i]; }
  const soft = union(e, (i) => rank(k.arms[i].r) === 0, k.pairs), firm = union(e, (i) => rank(k.arms[i].r) > 0, k.pairs);
  return { all: union(e, () => true, k.pairs), hard: union(e, (i) => rank(k.arms[i].r) === 2, k.pairs), firm, y: h / w, cut: k.arms[mi].cut + 0.04 - sn[mi], shoulder: soft === Infinity ? 1 : firm === Infinity ? -1 : clamp(soft - firm, -9, 9) };
}
const cache = new Map<string, Knot[]>();
/** Alle Knoten der offenen Strassen samt Schnittstellen, an denen die Bänder beginnen */
export function knots(m: MapDef, up: readonly string[]): Knot[] {
  const key = `${m.id}|${m.roads.map((r) => (!r.needs || up.includes(r.needs) ? 1 : 0)).join('')}`, had = cache.get(key); if (had) return had;
  const open = m.roads.filter((r) => !r.needs || up.includes(r.needs)), out: Knot[] = [], ids = new Set(open.flatMap((r) => [r.from, r.to]));
  for (const id of ids) {
    const arms: Arm[] = []; let deck: Knot['deck'] = null, p: V3 = [0, 0, 0];
    for (const r of open) for (const rev of [false, true]) {
      if ((rev ? r.to : r.from) !== id) continue; const q = onRoad(r, rev ? r.length : 0), s = rev ? -1 : 1, l = Math.hypot(q.t[0], q.t[2]) || 1, dir: [number, number] = [(q.t[0] * s) / l, (q.t[2] * s) / l]; p = q.p;
      if (r.deck) deck = dir; else arms.push({ r, rev, cut: 0, dir });
    }
    if (!arms.length || (arms.length === 1 && (deck || m.tunnels?.includes(arms[0].r.id) || m.roads.some((r) => r.deck && r.needs && !open.includes(r) && [r.from, r.to].includes(id))))) continue;
    if (id === 'park') continue; // beginnt im Parkhaus
    const k: Knot = { id, p, arms, deck, pairs: [], town: !!m.city && (m.pave?.(p[0], p[2]) ?? 0) > 0.5 };
    for (let i = 0; i < arms.length; i++) for (let j = i + 1; j < arms.length; j++) { const c = arms[i].dir[0] * arms[j].dir[0] + arms[i].dir[1] * arms[j].dir[1]; k.pairs.push([i, j, FILLET * smooth(-0.97, -0.55, c)]); }
    for (const [i, a] of arms.entries()) {
      if (arms.length === 1) { a.cut = 0.8; continue; }
      let run = 0; const L = Math.min(a.r.length * 0.46, 30);
      for (let s = 1; s <= L; s += 0.5) { // Band übernimmt, sobald kein anderer Arm mehr mitredet
        const ok = [-1, 1].every((q) => [0.3, 1, 1.5].every((f) => { const w = f === 0.3 ? a.r.w * 0.3 : a.r.w + (f === 1 ? 0 : 2.2), c = onRoad(a.r, a.rev ? a.r.length - s : s, q * w).p, e = arms.map((b) => { const n = project(b.r, c[0], c[2]); return n.d - b.r.w; }); return arms.every((_, j) => j === i || e[j] - e[i] > BLEND) && Math.abs(union(e, () => true, k.pairs) - e[i]) < 0.002; }));
        run = ok ? run + 1 : 0; a.cut = s - (run ? (run - 1) * 0.5 : 0); if (run >= 5) break;
      }
    }
    out.push(k);
  }
  cache.set(key, out); return out;
}
/** Bereich eines Bandes zwischen seinen beiden Knoten */
export function span(m: MapDef, up: readonly string[], r: Road): [number, number] {
  if (r.deck) return [0, r.length]; let a = 0, b = r.length;
  for (const k of knots(m, up)) for (const q of k.arms) if (q.r === r) { if (q.rev) b = r.length - q.cut; else a = q.cut; }
  return b - a > 0.2 ? [a, b] : [(a + b) / 2, (a + b) / 2];
}
export interface Sheet { mat: string; surface: SurfaceId; pos: number[]; ao: number[] }
type Vtx = [number, number, number, number, number, number, number, number, number]; // x, y, z, alle, Asphalt, fest, Schnitt, Brücke, Randart
const mix = (a: Vtx, b: Vtx, t: number) => a.map((v, i) => v + (b[i] - v) * t) as Vtx;
/** Vieleck an einem Feld abschneiden: behalten wird, was sign * (v[f] - lim) >= 0 erfüllt */
function clip(poly: Vtx[], f: number, lim: number, sign: 1 | -1): Vtx[] {
  const out: Vtx[] = []; for (let i = 0; i < poly.length; i++) { const a = poly[i], b = poly[(i + 1) % poly.length], u = sign * (a[f] - lim), v = sign * (b[f] - lim); if (u >= 0) out.push(a); if ((u > 0 && v < 0) || (u < 0 && v > 0)) out.push(mix(a, b, u / (u - v))); } return out;
}
const sheets = new Map<string, Sheet[]>();
/** Fläche eines Knotens: Fahrbahn (surface gesetzt) und Rand */
export function knotSheets(m: MapDef, up: readonly string[], k: Knot): { road: Sheet[]; edge: Sheet[] } {
  const key = `${m.id}|${m.roads.map((r) => (!r.needs || up.includes(r.needs) ? 1 : 0)).join('')}|${k.id}`, had = sheets.get(key); if (had) return { road: had.filter((s) => !EDGE.has(s.mat)), edge: had.filter((s) => EDGE.has(s.mat)) };
  const R = Math.max(...k.arms.map((a) => a.cut)) + Math.max(...k.arms.map((a) => a.r.w)) + 3, n = Math.ceil((2 * R) / 0.62), c = (2 * R) / n, P: (Vtx | null)[] = Array((n + 1) * (n + 1)).fill(null), all: Record<string, Sheet> = {}, prof = k.town ? KERB : SHOULDER, last = prof[prof.length - 1].d;
  const soft = k.arms.find((a) => rank(a.r) === 0)?.r.surface ?? 'dirt', at = (i: number, j: number) => (P[j * (n + 1) + i] ??= ((): Vtx => { const x = k.p[0] - R + i * c, z = k.p[2] - R + j * c, f = field(k, x, z); return [x, f.y, z, f.all > 0 && !k.town ? f.all / rag(x, z) : f.all, f.hard, f.firm, f.cut, k.deck ? (x - k.p[0]) * k.deck[0] + (z - k.p[2]) * k.deck[1] : -9, f.shoulder * 0.8 - Math.max(0, f.all) + 0.05]; })()); // letztes Feld: das Bankett läuft zum Feldweg hin spitz aus
  const put = (poly: Vtx[], mat: string, surface: SurfaceId, h: (v: Vtx) => [number, number]) => { if (poly.length < 3) return; const s = (all[mat + surface] ??= { mat, surface, pos: [], ao: [] }), q = poly.map((v) => h(v)); for (let i = 1; i < poly.length - 1; i++) for (const e of [0, i, i + 1]) { s.pos.push(poly[e][0], poly[e][1] + q[e][0], poly[e][2]); s.ao.push(q[e][1]); } };
  const flat = (): [number, number] => [0, 1];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const a = at(i, j), b = at(i + 1, j), d = at(i, j + 1), e = at(i + 1, j + 1); if (Math.min(a[3], b[3], d[3], e[3]) > last) continue; if (Math.max(a[6], b[6], d[6], e[6]) < 0) continue;
    for (const t of (i + j) % 2 ? [[a, d, b], [b, d, e]] : [[a, d, e], [a, e, b]]) {
      let q = clip(t as Vtx[], 6, 0, 1); q = clip(q, 7, 0, -1); if (q.length < 3) continue;
      const inn = clip(q, 3, 0, -1); if (inn.length > 2) { put(clip(inn, 4, 0, -1), 'road', 'road', flat); const r = clip(inn, 4, 0, 1); put(clip(r, 5, 0, -1), 'concrete', 'concrete', flat); put(clip(r, 5, 0, 1), 'soil', soft, flat); }
      for (let u = 0; u < prof.length - 1; u++) { const A = prof[u], B = prof[u + 1], s = clip(clip(q, 3, A.d, 1), 3, B.d, -1); if (s.length < 3) continue; const h = (v: Vtx): [number, number] => { const f = clamp((v[3] - A.d) / (B.d - A.d), 0, 1); return [A.y + (B.y - A.y) * f, A.ao + (B.ao - A.ao) * f]; }; if (k.town) put(s, A.mat, 'grass', h); else { put(clip(s, 8, 0, 1), 'shoulder', 'grass', h); put(clip(s, 8, 0, -1), 'earth', 'grass', h); } }
    }
  }
  sheets.set(key, Object.values(all)); return knotSheets(m, up, k);
}
const EDGE = new Set(['shoulder', 'earth', 'kerb', 'pave']);
/** Punkte eines Bandes mit genauen Enden */
export function stations(r: Road, from: number, to: number): number[] {
  const l = [from]; for (const s of r.samples) if (s.s > from + 0.12 && s.s < to - 0.12) l.push(s.s); l.push(to); return l;
}
/** Fahrbahn eines Bandes für die Kollision */
export function bandMesh(r: Road, from: number, to: number) {
  const S = stations(r, from, to), pos = new Float32Array(S.length * 6), idx = new Uint32Array((S.length - 1) * 6);
  S.forEach((s, i) => { const a = onRoad(r, s, -r.w).p, b = onRoad(r, s, r.w).p; pos.set([...a, ...b], i * 6); if (i < S.length - 1) { const k = i * 2; idx.set([k, k + 1, k + 2, k + 2, k + 1, k + 3], i * 6); } });
  return { pos, idx };
}
