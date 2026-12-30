import { type V3 } from '../../core/math';
import { Rng } from '../../core/rng';
import { onRoad, project } from './roads';
import type { ObstacleDef, PropDef, Road, SkidDef } from './types';

/** Welcher Baum hier steht. Nahe am Weg ist fast jeder zweite angenagt und wieder verbunden: Die Biber waren schon da. */
export const treeKind = (roads: Road[], x: number, z: number, base: 'pine' | 'puff', k: number) => { const h = Math.abs(Math.sin(x * 12.7 + z * 7.9) * 4375.5) % 1; return h < 0.45 && roads.some((r) => project(r, x, z).d < r.w + 9) ? `${base}2` : `${base}${k}`; };

/** Prüft über ein Raster, ob ein Punkt Abstand zu allem hält, was schon steht. Jedes gegen jedes zu messen, kostete beim Laden eine halbe Sekunde. */
export function apart(list: { p: V3; asset?: string }[], gap: (x: { asset?: string }) => number, cell = 8) {
  const m = new Map<number, [number, number, number][]>(), key = (i: number, j: number) => i * 4096 + j, id = (v: number) => Math.floor(v / cell) + 2048;
  for (const x of list) { const k = key(id(x.p[0]), id(x.p[2])); (m.get(k) ?? m.set(k, []).get(k)!).push([x.p[0], x.p[2], gap(x)]); }
  return (x: number, z: number) => { const a = id(x), b = id(z); for (let i = a - 1; i <= a + 1; i++) for (let j = b - 1; j <= b + 1; j++) for (const q of m.get(key(i, j)) ?? []) if (Math.hypot(q[0] - x, q[1] - z) <= q[2]) return false; return true; };
}

/**
 * Felskissen an steilen Böschungen: liegen waagrecht in Lagen von einem Meter, der lange Durchmesser folgt der Höhenlinie.
 * Nur dort, wo die Strecke sie zeigt. Weiter weg übernimmt die Zeichnung des Bodens.
 */
export function cushions(o: { roads: Road[]; bounds: [number, number, number, number]; height: (x: number, z: number) => number; keep: (x: number, z: number) => boolean; seed: number; reach?: number; steep?: number; max?: number }): PropDef[] {
  const out: PropDef[] = [], rnd = new Rng(o.seed), G = 1.7, reach = o.reach ?? 30, near = new Map<string, { p: V3; t: [number, number]; s: number }[]>(), key = (x: number, z: number) => `${Math.floor(x / 5)}|${Math.floor(z / 5)}`;
  const cand: { x: number; z: number; d: number }[] = [], steep = o.steep ?? 0.62, slope = (x: number, z: number): [number, number] => [(o.height(x + 0.9, z) - o.height(x - 0.9, z)) / 1.8, (o.height(x, z + 0.9) - o.height(x, z - 0.9)) / 1.8];
  for (let z = o.bounds[2] + 4; z < o.bounds[3] - 4; z += G) for (let x = o.bounds[0] + 4; x < o.bounds[1] - 4; x += G) {
    const px = x + rnd.range(-0.7, 0.7), pz = z + rnd.range(-0.7, 0.7); if (Math.hypot(...slope(px, pz)) < steep || !o.keep(px, pz)) continue; let d = 1e9, ok = true; for (const r of o.roads) { const q = project(r, px, pz).d - r.w; if (q < 2.6) { ok = false; break; } d = Math.min(d, q); } if (ok && d < reach) cand.push({ x: px, z: pz, d });
  }
  cand.sort((a, b) => a.d - b.d);
  for (const c of cand) {
    if (out.length >= (o.max ?? 260)) break; const h = o.height(c.x, c.z), [gx, gz] = slope(c.x, c.z), g = Math.hypot(gx, gz);
    const t: [number, number] = [-gz / g, gx / g], n = 1 / Math.hypot(1, g), k = rnd.int(3), s = rnd.range(0.95, 1.4), deep = 0.42 * s, layer = Math.round(h / 1.0) * 1.0, y = layer + rnd.range(-0.08, 0.08), sh = (y - h) / g; if (Math.abs(sh) > 1.2) continue; // auf die Höhe der Lage schieben
    const p: V3 = [c.x + (gx / g) * sh + gx * n * deep, y - n * deep, c.z + (gz / g) * sh + gz * n * deep]; let hit = false;
    for (let j = -1; j <= 1 && !hit; j++) for (let i = -1; i <= 1 && !hit; i++) for (const q of near.get(key(p[0] + i * 5, p[2] + j * 5)) ?? []) { const dx = p[0] - q.p[0], dz = p[2] - q.p[2], along = Math.abs(dx * t[0] + dz * t[1]), dy = Math.abs(p[1] - q.p[1]); if (dy < 0.62 && along < 1.25 * (s + q.s) && Math.hypot(dx, dz) < 1.6 * (s + q.s)) { hit = true; break; } }
    if (hit || o.roads.some((r) => project(r, p[0], p[2]).d < r.w + 2.4)) continue;
    const K = key(p[0], p[2]); (near.get(K) ?? near.set(K, []).get(K)!).push({ p, t, s }); out.push({ asset: `kissen${k}`, p, yaw: Math.atan2(-t[1], t[0]) + (rnd.next() < 0.5 ? Math.PI : 0) + rnd.range(-0.12, 0.12), s });
  }
  return out;
}

/** Eine Spur am Weg: Modell, Strasse, Meter ab Anfang, Abstand vom Fahrbahnrand (rechts +, links −), Drehung zur Fahrtrichtung */
export type Trace = [asset: string, road: string, s: number, off: number, yaw?: number, scale?: number];
export function traces(list: Trace[], roads: Road[], at: (x: number, z: number) => V3): PropDef[] {
  return list.map(([asset, id, s, off, yaw = 0, scale = 1]) => { const r = roads.find((x) => x.id === id)!, q = onRoad(r, s, Math.sign(off) * (r.w + Math.abs(off))); return { asset, p: at(q.p[0], q.p[2]), yaw: q.yaw + yaw, s: asset.startsWith('tafel') ? scale * 1.3 : scale }; });
}
/** Alte Ausrutscher: Bremsspur, die über den Rand zieht, und der geflickte Zaun, der sie beendet */
export function slips(list: [road: string, s: number, side: 1 | -1][], roads: Road[], at: (x: number, z: number) => V3): { props: PropDef[]; skids: SkidDef[] } {
  const props: PropDef[] = [], skids: SkidDef[] = [];
  for (const [id, s, sd] of list) { const r = roads.find((x) => x.id === id)!; skids.push({ road: id, from: s - 17, to: s, a: sd * r.w * 0.25, b: sd * (r.w - 0.95) }); for (const d of [-1.9, 1.7]) { const q = onRoad(r, s + 2 + d, sd * (r.w + 2.6 + (d > 0 ? 0.12 : 0))); props.push({ asset: 'zaunflick', p: at(q.p[0], q.p[2]), yaw: q.yaw + Math.PI / 2 + (sd > 0 ? Math.PI : 0) + (d > 0 ? 0.06 : -0.05), s: 1 }); } }
  return { props, skids };
}
/** Baum mit Anmeldung: Schild vor den Stamm, der dem Weg am nächsten steht */
export function filed(props: PropDef[], roads: Road[], spots: [road: string, s: number][], at: (x: number, z: number) => V3): PropDef[] {
  const out: PropDef[] = []; for (const [id, s] of spots) { const r = roads.find((x) => x.id === id)!, c = onRoad(r, s).p; let b: PropDef | null = null, bd = 1e9; for (const p of props) if (/^(pine|puff)/.test(p.asset)) { const w = project(r, p.p[0], p.p[2]).d - r.w, d = Math.hypot(p.p[0] - c[0], p.p[2] - c[2]) + w * 1.5; if (w > 3.4 && d < bd) { bd = d; b = p; } }
    if (b && bd < 34) { const q = project(r, b.p[0], b.p[2]), f = onRoad(r, Math.max(0, q.s - 5)).p, dx = f[0] - b.p[0], dz = f[2] - b.p[2], l = Math.hypot(dx, dz), k = 0.62 * b.s + 0.35; b.asset = `${b.asset.slice(0, 4)}2`; out.push({ asset: 'tafel3', p: at(b.p[0] + (dx / l) * k, b.p[2] + (dz / l) * k), yaw: Math.atan2(dx, dz), s: 1 }); } }
  return out;
}
/** Sperre vor einer Strasse, die noch nicht offen ist */
export const closed = (r: Road, s: number, need: 'mill', height: (x: number, z: number) => number, facing: 1 | -1, sign: string): ObstacleDef[] => { const q = onRoad(r, s), yaw = q.yaw + (facing < 0 ? Math.PI : 0), w = onRoad(r, s, facing * (r.w + 0.4)), h = (p: V3, up: number): V3 => [p[0], height(p[0], p[2]) + up, p[2]]; return [{ id: 'muehlsperre', kind: 'barrier', shape: 'box', p: h(q.p, 0.55), yaw, s: [1.75, 0.55, 0.3], asset: 'absperrung', unless: need }, { id: 'muehlsperre', kind: 'post', shape: 'box', p: h(w.p, 1), yaw: yaw - facing * 0.25, s: [0.7, 1, 0.09], asset: sign, unless: need }]; };
