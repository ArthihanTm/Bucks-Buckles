import type { SurfaceId } from '../../config';
import { lerp, smooth, type V3 } from '../../core/math';
import { Rng, fbm } from '../../core/rng';
import { bodies } from './koerper';
import { blendRoads, buildRoad, nearest, onRoad } from './roads';
import { cushions, filed, traces, treeKind } from './spuren';
import type { MapDef, ObstacleDef, PropDef } from './types';

/** Versteck: Hof am trockenen Bach, darum herum eine kurze Runde mit zwei Brücken, Kuppe und enger Kurve */
const roads = [
  buildRoad({ id: 'runde1', from: 'start', to: 'west', w: 3.7, surface: 'dirt', paint: 'none', pts: [[0, 13, 0], [14, 14, 0], [28, 11, 0.1], [36, 2, 0.4], [38.5, -9, 0.9], [38.5, -16, 1.1]] }),
  buildRoad({ id: 'steg1', from: 'west', to: 'hang', w: 3, surface: 'wood', deck: true, paint: 'none', pts: [[38.5, -16, 1.1], [37.5, -23, 1.15], [35, -30, 1.1]] }),
  buildRoad({ id: 'kuppe', from: 'hang', to: 'nordwest', w: 3.7, surface: 'dirt', paint: 'none', pts: [[35, -30, 1.1], [29, -39, 1.6], [16, -44, 2.6], [4, -45, 3.6], [-6, -45, 3], [-17, -44, 1.7], [-28, -39, 1.2], [-34, -31, 1.1]] }),
  buildRoad({ id: 'steg2', from: 'nordwest', to: 'sued', w: 3, surface: 'wood', deck: true, paint: 'none', pts: [[-34, -31, 1.1], [-37, -24, 1.15], [-38, -17, 1.1]] }),
  buildRoad({ id: 'runde2', from: 'sued', to: 'start', w: 3.7, surface: 'dirt', paint: 'none', pts: [[-38, -17, 1.1], [-38, -8, 0.8], [-34, 4, 0.3], [-24, 11, 0], [-12, 13, 0], [0, 13, 0]] }),
];
const creek: [number, number, number][] = [[-86, -30, 6], [-60, -26, 6], [-37, -24, 5.4], [-14, -25, 6], [8, -26.5, 6.4], [24, -25, 6], [37.5, -23, 5.4], [60, -20, 6], [86, -14, 6]];
export function creekAt(x: number, z: number) {
  let best = Infinity, w = 6; for (let i = 0; i < creek.length - 1; i++) { const [ax, az, aw] = creek[i], [bx, bz, bw] = creek[i + 1], dx = bx - ax, dz = bz - az, t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz))), q = Math.hypot(ax + dx * t - x, az + dz * t - z); if (q < best) { best = q; w = lerp(aw, bw, t); } } return { d: best, w };
}
const natural = (x: number, z: number) => {
  const r = Math.hypot(x, z + 14); let y = fbm(x * 0.05, z * 0.05) * 0.5 * smooth(18, 34, Math.hypot(x, z + 2)) + smooth(48, 84, r) * 9 + fbm(x * 0.02 + 4, z * 0.02) * 3 * smooth(40, 70, r);
  const c = creekAt(x, z), k = 1 - smooth(c.w * 0.5, c.w + 1.8, c.d); return lerp(y, -1.9 + fbm(x * 0.12, z * 0.12) * 0.25, k);
};
const height = blendRoads(roads, natural);
const at = (x: number, z: number, up = 0): V3 => [x, height(x, z) + up, z];
const obstacles: ObstacleDef[] = [];
const box = (id: string, kind: string, x: number, z: number, s: V3, yaw = 0, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'box', p: at(x, z, s[1]), yaw, s, ...extra });
const cyl = (id: string, kind: string, x: number, z: number, r: number, h: number, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'cyl', p: at(x, z), yaw: 0, s: [r, h, r], ...extra });
box('haus', 'home', -13, -13, [3.4, 4, 3.2], 0, { hidden: true });
box('werkstatt', 'home', 13.5, -11.5, [4.3, 3, 3.1], -0.12, { asset: 'werkstatt' });
box('tresor-l', 'home', -2.9, -13, [0.4, 2.4, 2.2], 0, { hidden: true }); box('tresor-r', 'home', 2.9, -13, [0.4, 2.4, 2.2], 0, { hidden: true }); box('tresor-h', 'home', 0, -15, [3, 2.4, 0.4], 0, { hidden: true });
for (const s of [-1, 1] as const) for (const r of [roads[1], roads[3]]) { const n = Math.floor(r.length / 2.3); for (let i = 0; i < n; i++) { const q = onRoad(r, (i + 0.5) * 2.3, s * (r.w - 0.05), 0.55); obstacles.push({ id: `gelaender-${r.id}${s < 0 ? 'l' : 'r'}`, kind: 'rail', shape: 'box', p: q.p, yaw: q.yaw, s: [0.12, 0.55, 1.15] }); } }
cyl('ballen-h1', 'bale', 31, -2.6, 0.95, 1.7); { const q = onRoad(roads[2], 58, 4.4); cyl('ballen-h2', 'bale', q.p[0], q.p[2], 0.95, 1.7); }
box('kiste-h', 'crate', 8.2, -8.8, [0.55, 0.5, 0.55], 0.5); cyl('tonne-h', 'barrel', 19.4, -8.4, 0.45, 1.05);
box('zaun-h1', 'fence', -21, 5.4, [1.7, 0.5, 0.1], -0.25); box('zaun-h2', 'fence', -17.4, 6.6, [1.7, 0.5, 0.1], -0.38);

const props: PropDef[] = [], rnd = new Rng(4242);
for (let i = 0, n = 0; i < 1500 && n < 110; i++) {
  const x = rnd.range(-86, 86), z = rnd.range(-86, 60); if (roads.some((r) => nearest(r, x, z).d < r.w + 3) || creekAt(x, z).d < creekAt(x, z).w + 1.6 || (Math.abs(x) < 25 && z > -22 && z < 24)) continue;
  const s = rnd.range(1.5, 2.8), puff = fbm(x * 0.03, z * 0.03 + 7) > 0; props.push({ asset: treeKind(roads, x, z, puff ? 'puff' : 'pine', rnd.int(2)), p: at(x, z, -0.1), yaw: rnd.range(0, 6.28), s }); n++;
}
for (let i = 0; i < 90; i++) { const x = rnd.range(-70, 70), z = rnd.range(-60, 40), c = creekAt(x, z), inC = c.d < c.w * 0.8; if (roads.some((r) => nearest(r, x, z).d < r.w + 2.1) || (Math.abs(x) < 21 && z > -19 && z < 11)) continue; props.push({ asset: inC || rnd.next() < 0.3 ? `rock${rnd.int(3)}` : 'bush', p: at(x, z, -0.05), yaw: rnd.range(0, 6.28), s: rnd.range(1.05, 1.7) }); }
for (const [x, z] of [[-18, -5], [-8.6, -7.4], [21, -4], [23, 3], [-23, 0]] as const) props.push({ asset: 'stump', p: at(x, z), yaw: x, s: 1.1 });
// Hof: was drei Biber nach Feierabend brauchen
box('kiste-h2', 'crate', -8.4, -11.6, [0.55, 0.5, 0.55], 0.25); cyl('tonne-h2', 'barrel', -9.4, -10.2, 0.45, 1.05); cyl('tonne-h3', 'barrel', 6.6, -12.6, 0.45, 1.05); cyl('ballen-h3', 'bale', -19.8, 2.6, 0.95, 1.7);
box('sofa', 'home', 7.4, -1.6, [1.1, 0.4, 0.5], -0.5, { asset: 'sofa' }); cyl('feuer', 'home', 6.1, 0.7, 0.8, 0.3, { asset: 'feuer' });
props.push({ asset: 'leine', p: at(-15.6, -6.6), yaw: 0.42, s: 1 }, { asset: 'logs', p: at(-10.4, -4.6), yaw: 1.2, s: 0.8 }, { asset: 'milk', p: at(9.6, -9.2), yaw: 0.4, s: 1 }, { asset: 'cart', p: at(-21.6, -8.6), yaw: 1.9, s: 1 }, { asset: 'rock1', p: at(4.3, 0.2), yaw: 0.7, s: 0.62 });
props.push({ asset: 'boat', p: at(17, -25.6, 0.1), yaw: 0.5, s: 1 }, { asset: 'tor', p: at(-31, 7.2), yaw: 2.2, s: 1 });

props.push(...filed(props, roads, [['kuppe', 20]], at), ...traces([['tafel5', 'runde1', 26, 1.8, -0.1], ['felsgurt', 'kuppe', 34, 3.4, 0.2], ['spule', 'runde2', 30, -2.8, 0.8]], roads, at), { asset: 'pause', p: at(10.8, 2.6), yaw: 0.5, s: 1 }, { asset: 'stativ', p: at(-4.6, -7.4), yaw: 0.7, s: 1 }, { asset: 'spule', p: at(18.2, -5.2), yaw: 0.6, s: 1 });
props.push(...cushions({ roads, bounds: [-88, 88, -88, 62], height, seed: 613, keep: (x, z) => !(Math.abs(x) < 25 && z > -22 && z < 24) && creekAt(x, z).d > creekAt(x, z).w * 0.5 && props.every((p) => Math.hypot(p.p[0] - x, p.p[2] - z) > 2.4) }));
obstacles.push(...bodies(props, 'h'));

export const home: MapDef = {
  id: 'home', name: 'Versteck', bounds: [-88, 88, -88, 62], fine: [-24, 24, -20, 12], fineCell: 1, cell: 2.2,
  height, ground: (x, z): SurfaceId => (creekAt(x, z).d < creekAt(x, z).w * 0.75 ? 'riverbed' : 'grass'), roads,
  truck: { p: [5.5, height(5.5, 6.4) + 0.05, 6.4], yaw: -Math.PI / 2 }, spawn: [-1, 0.5, 3.4], spawnYaw: 0,
  mouths: { A: { p: [0, 5, 0], v: [0, 0, 0] }, B: { p: [0, 5, 0], v: [0, 0, 0] } }, vault: { p: [0, -50, 0], yaw: 0 }, vault2: { p: [0, -50, 0], yaw: 0 }, lever: { p: [0, -50, 0] }, diverter: { p: [0, -50, 0] },
  pieces: [], sources: [], obstacles, props, gate: { p: [0, 0, 13], yaw: -Math.PI / 2, half: 4 }, startNode: 'start', goalNode: 'start', police: [], traffic: [], roadblocks: [], routeNames: { A: '', B: '' },
  soil: (x, z) => (1 - smooth(0.62, 1, Math.hypot(x / 23, (z + 3.5) / 13))) * 0.9, water: { pts: creek, y: -1.05 },
  stations: [{ id: 'werkstatt', p: at(12.6, -6.4), yaw: 0, name: 'Werkstatt' }, { id: 'karte', p: at(-6.2, -5.4), yaw: 0, name: 'Nächsten Überfall planen' }, { id: 'kasse', p: at(0, -9.6), yaw: 0, name: 'In die Kasse schauen' }],
};
