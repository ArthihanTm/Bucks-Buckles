import { add, clamp, cross, len, lerp, mul, norm, smooth, sub, type V3 } from '../../core/math';
import type { ObstacleDef, Road, RoadDef, RoadSample } from './types';

const cr = (a: number, b: number, c: number, d: number, t: number) => {
  const t2 = t * t, t3 = t2 * t;
  return 0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (3 * b - a - 3 * c + d) * t3);
};
/** Weiche Kurve durch die Stützpunkte, Abtastung ungefähr jeden Meter */
export function buildRoad(d: RoadDef): Road {
  const P = d.pts.map(([x, z, y]): V3 => [x, y, z]);
  const e = [sub(mul(P[0], 2), P[1]), ...P, sub(mul(P[P.length - 1], 2), P[P.length - 2])];
  const raw: V3[] = [];
  for (let i = 1; i < e.length - 2; i++) for (let k = 0; k < 24; k++) {
    const t = k / 24;
    raw.push([0, 1, 2].map((j) => cr(e[i - 1][j], e[i][j], e[i + 1][j], e[i + 2][j], t)) as V3);
  }
  raw.push(P[P.length - 1]);
  const cum = [0];
  for (let i = 1; i < raw.length; i++) cum.push(cum[i - 1] + len(sub(raw[i], raw[i - 1])));
  const L = cum[cum.length - 1], n = Math.max(2, Math.round(L)), pos: V3[] = [];
  let j = 0;
  for (let i = 0; i <= n; i++) {
    const s = (L * i) / n;
    while (j < cum.length - 2 && cum[j + 1] < s) j++;
    const t = clamp((s - cum[j]) / (cum[j + 1] - cum[j] || 1), 0, 1);
    pos.push([0, 1, 2].map((q) => lerp(raw[j][q], raw[j + 1][q], t)) as V3);
  }
  const samples: RoadSample[] = pos.map((p, i) => {
    const t = norm(sub(pos[Math.min(n, i + 1)], pos[Math.max(0, i - 1)]));
    return { p, t, n: norm(cross(t, [0, 1, 0])), s: (L * i) / n };
  });
  return { ...d, samples, length: L };
}
/** Punkt bei Bogenlänge s, off nach rechts */
export function onRoad(r: Road, s: number, off = 0, up = 0): { p: V3; t: V3; yaw: number } {
  const f = clamp(s / r.length, 0, 1) * (r.samples.length - 1), i = Math.min(r.samples.length - 2, Math.floor(f)), k = f - i;
  const a = r.samples[i], b = r.samples[i + 1];
  const t = norm([lerp(a.t[0], b.t[0], k), lerp(a.t[1], b.t[1], k), lerp(a.t[2], b.t[2], k)]);
  const n = norm(cross(t, [0, 1, 0]));
  const p = add([lerp(a.p[0], b.p[0], k), lerp(a.p[1], b.p[1], k) + up, lerp(a.p[2], b.p[2], k)], mul(n, off));
  return { p, t, yaw: Math.atan2(-t[0], -t[2]) };
}
export interface Near { d: number; s: number; y: number; i: number; side: number }
export function nearest(r: Road, x: number, z: number): Near {
  let best = Infinity, bi = 0;
  const S = r.samples;
  for (let i = 0; i < S.length; i += 4) { const q = (S[i].p[0] - x) ** 2 + (S[i].p[2] - z) ** 2; if (q < best) { best = q; bi = i; } }
  const lo = Math.max(0, bi - 4), hi = Math.min(S.length - 1, bi + 4);
  for (let i = lo; i <= hi; i++) { const q = (S[i].p[0] - x) ** 2 + (S[i].p[2] - z) ** 2; if (q < best) { best = q; bi = i; } }
  const a = S[bi], side = (x - a.p[0]) * a.n[0] + (z - a.p[2]) * a.n[2];
  return { d: Math.sqrt(best), s: a.s, y: a.p[1], i: bi, side };
}
/** Lotpunkt auf der Mittellinie, genau zwischen den Abtastpunkten */
export function project(r: Road, x: number, z: number): { d: number; s: number; y: number; side: number } {
  const n = nearest(r, x, z), S = r.samples; let b = { d: n.d, s: n.s, y: n.y, side: n.side }, bd = n.d;
  for (const i of [n.i - 1, n.i]) {
    if (i < 0 || i >= S.length - 1) continue; const a = S[i], c = S[i + 1], dx = c.p[0] - a.p[0], dz = c.p[2] - a.p[2], t = clamp(((x - a.p[0]) * dx + (z - a.p[2]) * dz) / (dx * dx + dz * dz), 0, 1);
    const px = a.p[0] + dx * t, pz = a.p[2] + dz * t, d = Math.hypot(px - x, pz - z); if (d <= bd) { bd = d; b = { d, s: a.s + (c.s - a.s) * t, y: a.p[1] + (c.p[1] - a.p[1]) * t, side: (x - px) * a.n[0] + (z - pz) * a.n[2] }; }
  }
  return b;
}
/** Gelände sanft an alle ebenerdigen Strassen anlegen. Unter jeder Fahrbahn bleibt es tiefer als der Belag, auch wo zwei Strassen verschieden hoch nebeneinander liegen. */
export function blendRoads(roads: Road[], h: (x: number, z: number) => number, drop = 0.12, margin = 1.6, soft = 7) {
  const ground = roads.filter((r) => !r.deck);
  const box = ground.map((r) => {
    const xs = r.samples.map((s) => s.p[0]), zs = r.samples.map((s) => s.p[2]), m = r.w + Math.max(9, margin + soft) + 1;
    return [Math.min(...xs) - m, Math.max(...xs) + m, Math.min(...zs) - m, Math.max(...zs) + m];
  });
  return (x: number, z: number) => {
    let y = h(x, z), w = 0, acc = 0, top = 0, lid = Infinity;
    ground.forEach((r, i) => {
      const b = box[i];
      if (x < b[0] || x > b[1] || z < b[2] || z > b[3]) return;
      const q = project(r, x, z), e = q.d - r.w, k = 1 - smooth(margin, margin + soft, e);
      if (e < 9) lid = Math.min(lid, q.y - drop + 0.24 * smooth(0.9, 2, e) + Math.max(0, e - 2) * 2.1); // Böschung statt Stufe, auch wo die Nachbarstrasse höher liegt
      if (k <= 0) return;
      const g = k * k * Math.exp(-Math.max(0, e) * 0.9); acc += (q.y - drop) * g; w += g; top = Math.max(top, k);
    });
    if (w > 0) y = lerp(y, acc / w, top);
    return Math.min(y, lid);
  };
}

/** Kürzester Weg über das Strassennetz (Dijkstra) */
export function findPath(roads: Road[], from: string, to: string, open: (r: Road) => boolean, avoid?: string): { road: Road; rev: boolean }[] | null {
  const dist = new Map<string, number>([[from, 0]]), via = new Map<string, { road: Road; rev: boolean; prev: string }>(), todo = new Set([from]);
  while (todo.size) {
    let u = '', bd = Infinity;
    for (const k of todo) if (dist.get(k)! < bd) { bd = dist.get(k)!; u = k; }
    todo.delete(u);
    if (u === to) break;
    for (const r of roads) {
      if (!open(r)) continue;
      const c = r.length * (r.cost ?? 1) * (r.id === avoid ? 40 : 1);
      for (const [a, b, rev] of [[r.from, r.to, false], [r.to, r.from, true]] as const) {
        if (a !== u) continue;
        const nd = bd + c;
        if (nd < (dist.get(b) ?? Infinity)) { dist.set(b, nd); via.set(b, { road: r, rev, prev: u }); todo.add(b); }
      }
    }
  }
  if (from !== to && !via.has(to)) return null;
  const out: { road: Road; rev: boolean }[] = [];
  for (let n = to; n !== from; ) { const v = via.get(n)!; out.unshift({ road: v.road, rev: v.rev }); n = v.prev; }
  return out;
}

/** Gelände an die Rinnen anpassen: Holz steht frei auf Stützen, Gräben liegen im Boden */
export function fitPieces(pieces: { a: V3; b: V3; w: number; mat: string; floor?: boolean }[], h: (x: number, z: number) => number) {
  const P = pieces.filter((p) => p.floor && p.mat !== 'pipe');
  return (x: number, z: number) => {
    let y = h(x, z);
    for (const p of P) {
      const dx = p.b[0] - p.a[0], dz = p.b[2] - p.a[2], L = dx * dx + dz * dz, t = clamp(((x - p.a[0]) * dx + (z - p.a[2]) * dz) / L, 0, 1);
      const d = Math.hypot(p.a[0] + dx * t - x, p.a[2] + dz * t - z), f = p.a[1] + (p.b[1] - p.a[1]) * t;
      if (d > p.w / 2 + 3) continue;
      if (p.mat !== 'earth') y = Math.min(y, f - 0.5 + smooth(p.w / 2 + 0.3, p.w / 2 + 3, d) * 3);
      else y = lerp(f - 0.16, y, smooth(p.w / 2 + 0.25, p.w / 2 + 1.6, d));
    }
    return y;
  };
}

/** Körper der Strassensperren: ein Balken über die halbe Fahrbahn, davor zwei Kegel. Erst ab Fahndungsstufe 2 aktiv. */
export function blockades(l: { id: string; road: string; at: number; side: 1 | -1 }[], roads: Road[], h: (x: number, z: number) => number): ObstacleDef[] {
  return l.flatMap((b) => {
    const r = roads.find((x) => x.id === b.road)!, q = onRoad(r, b.at, b.side * r.w * 0.55, 0.6), out: ObstacleDef[] = [{ id: b.id, kind: 'barrier', shape: 'box', p: q.p, yaw: q.yaw, s: [1.45, 0.6, 0.3], group: 'sperre' }];
    for (const [ds, o] of [[-5, 0.35], [-9, 0.75]] as const) { const c = onRoad(r, b.at + ds, b.side * r.w * o); out.push({ id: `${b.id}-kegel`, kind: 'cone', shape: 'cyl', p: [c.p[0], Math.max(c.p[1], h(c.p[0], c.p[2])), c.p[2]], s: [0.2, 0.7, 0.2], group: 'sperre' }); }
    return out;
  });
}
/** Nächste Fahrbahn zu einem Ort */
const closest = (roads: Road[], p: V3) => { let b: { d: number; y: number; w: number } | null = null; for (const r of roads) { const n = nearest(r, p[0], p[2]); if (!b || n.d - r.w < b.d - b.w) b = { d: n.d, y: n.y, w: r.w }; } return b; };
/** Steht der Wagen auf einer Fahrbahn, nicht daneben und nicht darunter? */
export const onDeck = (roads: Road[], p: V3) => { const n = closest(roads, p); return !!n && n.d < n.w - 0.4 && Math.abs(p[1] - n.y) < 0.9; };
/** Liegt der Wagen deutlich unter der Strasse, etwa im Bachbett neben der Brücke? */
export const inDitch = (roads: Road[], p: V3) => { const n = closest(roads, p); return !!n && n.d < 26 && n.y - p[1] > 1.3; };
