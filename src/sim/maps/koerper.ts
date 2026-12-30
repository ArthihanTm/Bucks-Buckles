import type { V3 } from '../../core/math';
import { Rng } from '../../core/rng';
import { onRoad, project } from './roads';
import type { ObstacleDef, PropDef, Road } from './types';

/**
 * Kollisionskörper für alles, was als Requisite in der Landschaft steht. Masse stammen aus den Modellen (tools/pruefung/masse.mjs),
 * skaliert mit der Requisite. Bäume zählen nur mit dem Stamm, Kronen geben nach.
 */
type Body = { kind: string; name: string; soft?: boolean } & ({ r: number; h: number; dy?: number } | { box: V3; off?: V3 });
const BODY: Record<string, Body[]> = {
  pine: [{ kind: 'tree', name: 'baum', r: 0.17, h: 2.2 }], puff: [{ kind: 'tree', name: 'baum', r: 0.17, h: 1.7 }],
  bush: [{ kind: 'bush', name: 'busch', r: 0.6, h: 0.74, soft: true }],
  rock0: [{ kind: 'rock', name: 'fels', box: [0.56, 0.42, 0.44] }], rock1: [{ kind: 'rock', name: 'fels', box: [0.68, 0.48, 0.4], off: [0.04, 0, 0] }], rock2: [{ kind: 'rock', name: 'fels', box: [0.68, 0.54, 0.36], off: [0.04, 0, 0] }],
  stump: [{ kind: 'stump', name: 'stumpf', r: 0.31, h: 0.76 }], pole: [{ kind: 'pole', name: 'mast', r: 0.17, h: 6 }],
  mascot: [{ kind: 'statue', name: 'maskottchen', r: 0.95, h: 3.1 }], scarecrow: [{ kind: 'post', name: 'vogelscheuche', r: 0.14, h: 2.5 }],
  pipehead: [{ kind: 'wall', name: 'rohrkopf', box: [1.9, 1.9, 1.7], off: [0, 0, -1.4] }], boat: [{ kind: 'boat', name: 'boot', box: [1.7, 0.36, 0.7] }],
  cart: [{ kind: 'cart', name: 'karren', box: [0.95, 0.7, 1.4] }], logs: [{ kind: 'logs', name: 'holzstoss', box: [0.8, 0.7, 1.7] }], milk: [{ kind: 'milk', name: 'milchkannen', box: [0.48, 0.5, 0.65] }],
  leine: [{ kind: 'post', name: 'mast', box: [0.09, 1.2, 0.09], off: [2.75, 0, 0] }, { kind: 'post', name: 'mast', box: [0.09, 1.2, 0.09], off: [-2.75, 0, 0] }],
  tor: [{ kind: 'gatepost', name: 'tor-', box: [0.5, 2.6, 0.5], off: [5.1, 0, 0] }, { kind: 'gatepost', name: 'tor-', box: [0.5, 2.6, 0.5], off: [-5.1, 0, 0] }],
  kissen0: [{ kind: 'rock', name: 'fels', box: [1.5, 0.42, 0.66], off: [0.15, -0.42, 0] }], kissen1: [{ kind: 'rock', name: 'fels', box: [1.2, 0.42, 0.68], off: [0, -0.42, 0] }], kissen2: [{ kind: 'rock', name: 'fels', box: [0.88, 0.42, 0.68], off: [0, -0.42, 0] }],
  felsgurt: [{ kind: 'rock', name: 'felsgurt', box: [1.0, 0.62, 0.72] }, { kind: 'rock', name: 'felsgurt', box: [1.66, 0.18, 0.38] }, { kind: 'rock', name: 'felsgurt', box: [0.46, 0.42, 0.06], off: [-1.02, 0, 1.17] }],
  mast: [{ kind: 'pole', name: 'mast', r: 0.2, h: 6 }], spule: [{ kind: 'site', name: 'spule', box: [0.8, 0.78, 0.42] }], stativ: [{ kind: 'site', name: 'stativ', r: 0.36, h: 1.5 }],
  pause: [{ kind: 'site', name: 'pause', r: 0.47, h: 0.62 }, { kind: 'site', name: 'pause', box: [0.22, 0.17, 0.22], off: [-0.95, 0, 0.25] }, { kind: 'site', name: 'pause', box: [0.22, 0.28, 0.22], off: [0.88, 0, -0.3] }],
  zaunflick: [{ kind: 'fence', name: 'zaunflick', box: [1.7, 0.5, 0.15] }], stuetze: [{ kind: 'site', name: 'stuetze', box: [0.74, 0.8, 0.5], off: [0, 0, -0.15] }], tafel: [{ kind: 'post', name: 'tafel', box: [0.78, 0.95, 0.09] }],
  kuebel: [{ kind: 'planter', name: 'kuebel', box: [0.82, 0.45, 0.48] }], sitzbank: [{ kind: 'bench', name: 'sitzbank', box: [0.98, 0.45, 0.38] }], parkuhr: [{ kind: 'post', name: 'parkuhr', r: 0.1, h: 1.7 }],
  kran: [{ kind: 'crane', name: 'kran', box: [1.5, 4, 1.5] }], geruestwand: [{ kind: 'site', name: 'geruestwand', box: [4.8, 2.4, 0.55], off: [0, 0, 4.24] }], schlauch: [{ kind: 'site', name: 'schlauch', box: [0.95, 1.2, 1.2] }], ordner: [{ kind: 'site', name: 'ordner', box: [1.6, 1.9, 2.5], off: [-0.45, 0, 0] }],
};
export const bodyOf = (asset: string) => BODY[asset] ?? BODY[asset.replace(/\d+$/, '')];

/** Körper zu allen Requisiten. Büsche, zwischen denen kein Fahrzeug durchpasst, bilden ein gemeinsames Hindernis. */
export function bodies(props: PropDef[], tag = ''): ObstacleDef[] {
  const out: ObstacleDef[] = [], bush: { i: number; p: PropDef; r: number }[] = []; props.forEach((p, i) => { if (p.asset === 'bush') bush.push({ i, p, r: 0.6 * p.s }); });
  const up = bush.map((_, i) => i), root = (i: number): number => (up[i] === i ? i : (up[i] = root(up[i])));
  for (let a = 0; a < bush.length; a++) for (let b = a + 1; b < bush.length; b++) if (Math.hypot(bush[a].p.p[0] - bush[b].p.p[0], bush[a].p.p[2] - bush[b].p.p[2]) < bush[a].r + bush[b].r + 1.3) up[root(b)] = root(a);
  const group = new Map(bush.map((b, i) => [b.i, `busch${tag}-${bush[root(i)].i}`]));
  props.forEach((p, i) => {
    for (const b of bodyOf(p.asset) ?? []) {
      const id = group.get(i) ?? `${b.name}${tag}${b.name.endsWith('-') ? '' : '-'}${i}`, base = { id, kind: b.kind, yaw: p.yaw, hidden: true, prop: i, soft: b.soft };
      if ('r' in b) out.push({ ...base, shape: 'cyl', p: [p.p[0], p.p[1], p.p[2]], s: [b.r * p.s, b.h * p.s, b.r * p.s] });
      else { const o = b.off ?? [0, 0, 0], c = Math.cos(p.yaw), s = Math.sin(p.yaw), x = o[0] * p.s, z = o[2] * p.s; out.push({ ...base, shape: 'box', p: [p.p[0] + x * c + z * s, p.p[1] + (b.box[1] + o[1]) * p.s, p.p[2] - x * s + z * c], s: [b.box[0] * p.s, b.box[1] * p.s, b.box[2] * p.s] }); }
    }
  });
  return out;
}

/**
 * Maisfeld beidseits eines Weges. Die ersten drei Reihen laufen parallel zur Fahrbahn, dahinter folgt ein Raster.
 * Körper sind wenige zusammenhängende Kästen, deren Vorderseite genau auf der ersten Pflanzenreihe liegt.
 */
export function cornfield(o: { road: Road; roads: Road[]; from: number; to: number; deep: number; keep: (x: number, z: number) => boolean; at: (x: number, z: number) => V3; id: string; seed: number }): { props: PropDef[]; obstacles: ObstacleDef[] } {
  const { road, id } = o, props: PropDef[] = [], obstacles: ObstacleDef[] = [], rnd = new Rng(o.seed), EDGE = 0.95, ROW = 0.72, others = o.roads.filter((r) => r !== road);
  const open = (x: number, z: number, m: number) => o.keep(x, z) && others.every((r) => project(r, x, z).d > r.w + m);
  const plant = (x: number, z: number, s: number) => props.push({ asset: 'corn', p: o.at(x, z), yaw: rnd.range(0, 6.28), s });
  const row: [number, number][] = [];
  for (const sd of [-1, 1]) {
    // Reihen am Weg
    for (let k = 0; k < 3; k++) for (let s = o.from + (k % 2) * 0.35; s < o.to; s += 0.68) { const q = onRoad(road, s, sd * (road.w + EDGE + k * ROW)).p; if (open(q[0], q[2], 2.6)) row.push([sd, s]), plant(q[0] + rnd.range(-0.07, 0.07), q[2] + rnd.range(-0.07, 0.07), rnd.range(0.95, 1.22)); }
    // Kästen am Weg, 2 m lang, leicht überlappend
    for (let s = o.from; s < o.to - 0.1; s += 2) { const m = Math.min(o.to, s + 2), q = onRoad(road, (s + m) / 2, sd * (road.w + EDGE + 1.05)); if (row.some((a) => a[0] === sd && a[1] > s - 0.2 && a[1] < m + 0.2)) obstacles.push({ id, kind: 'corn', shape: 'box', p: [q.p[0], o.at(q.p[0], q.p[2])[1] + 0.85, q.p[2]], yaw: q.yaw, s: [1.25, 1.1, (m - s) / 2 + 0.22], hidden: true, soft: true }); }
  }
  // Tiefe des Feldes: Raster aus 1,3-m-Zellen, zu Rechtecken verschmolzen
  const C = 1.3, xs = road.samples.map((s) => s.p[0]), zs = road.samples.map((s) => s.p[2]), x0 = Math.floor((Math.min(...xs) - o.deep - 8) / C), x1 = Math.ceil((Math.max(...xs) + o.deep + 8) / C), z0 = Math.floor((Math.min(...zs) - o.deep - 8) / C), z1 = Math.ceil((Math.max(...zs) + o.deep + 8) / C), cell = new Set<number>(), key = (i: number, j: number) => (j - z0) * (x1 - x0 + 1) + (i - x0);
  for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) { const x = (i + 0.5) * C, z = (j + 0.5) * C, q = project(road, x, z), d = q.d - road.w; if (q.s <= o.from || q.s >= o.to || d < EDGE + 2.4 || d > o.deep || !open(x, z, 2.6)) continue; cell.add(key(i, j)); plant(x + rnd.range(-0.25, 0.25), z + rnd.range(-0.25, 0.25), rnd.range(1.0, 1.35)); }
  for (let j = z0; j <= z1; j++) for (let i = x0; i <= x1; i++) {
    if (!cell.has(key(i, j))) continue; let w = 1; while (w < 9 && cell.has(key(i + w, j))) w++; let h = 1; for (; h < 7; h++) { let ok = true; for (let k = 0; k < w; k++) if (!cell.has(key(i + k, j + h))) { ok = false; break; } if (!ok) break; }
    for (let b = 0; b < h; b++) for (let a = 0; a < w; a++) cell.delete(key(i + a, j + b)); const x = (i + w / 2) * C, z = (j + h / 2) * C; obstacles.push({ id, kind: 'corn', shape: 'box', p: [x, o.at(x, z)[1] + 0.85, z], yaw: 0, s: [(w * C) / 2, 1.3, (h * C) / 2], hidden: true, soft: true });
  }
  return { props, obstacles };
}
