import type { SurfaceId } from '../../config';
import { add, clamp, lerp, mul, smooth, yawTo, type V3 } from '../../core/math';
import { Rng, fbm } from '../../core/rng';
import { bodies, cornfield } from './koerper';
import { blendRoads, blockades, buildRoad, fitPieces, nearest, onRoad } from './roads';
import { closed, cushions, filed, slips, traces, treeKind, type Trace } from './spuren';
import type { MapDef, ObstacleDef, PieceDef, PropDef, SourceDef } from './types';

const roads = [
  buildRoad({ id: 'hof', from: 'start', to: 'gabel', w: 3.9, surface: 'road', pts: [[-4, 2, 0], [-20, 2, 0], [-36, 7, 0.2], [-46, 20, 0.3], [-44, 36, 0.3], [-32, 47, 0.3], [-14, 52, 0.3], [4, 53, 0.4], [16, 51, 0.5]] }),
  buildRoad({ id: 'zufahrt', from: 'gabel', to: 'bruecke1', w: 3.9, surface: 'road', pts: [[16, 51, 0.5], [25, 47.5, 0.7], [32, 40.5, 0.9], [36, 32, 1]] }),
  buildRoad({ id: 'bruecke', from: 'bruecke1', to: 'bruecke2', w: 3.1, surface: 'wood', deck: true, paint: 'none', pts: [[36, 32, 1], [39.5, 21.5, 1.05], [46, 13, 1.05], [56, 7.5, 1.05], [68, 5.5, 1]] }),
  buildRoad({ id: 'anschluss', from: 'bruecke2', to: 'weiler', w: 3.9, surface: 'road', pts: [[68, 5.5, 1], [82, 3, 1.1], [100, 2, 1.2]] }),
  buildRoad({ id: 'mais', from: 'gabel', to: 'weiler', w: 5.2, surface: 'corn', cost: 1.25, paint: 'none', pts: [[16, 51, 0.5], [26.5, 56.5, 0.42], [37, 58.6, -1.15], [46, 57.6, -2.5], [55, 55, -1.3], [67, 51.4, 0.6], [84, 46, 1], [96, 36, 1.1], [100, 20, 1.2], [100, 2, 1.2]] }),
  buildRoad({ id: 'land1', from: 'weiler', to: 'nord', w: 4, surface: 'road', pts: [[100, 2, 1.2], [118, -6, 1.6], [133, -24, 2.4], [139, -48, 3.2], [130, -72, 3.6], [108, -88, 3.4], [80, -96, 3], [50, -98, 2.6], [24, -100, 2.6]] }),
  buildRoad({ id: 'muehle1', from: 'bruecke2', to: 'muehle_o', w: 3.2, surface: 'dirt', needs: 'mill', paint: 'none', pts: [[68, 5.5, 1], [77, 0, 1.12], [79, -12, 1.7], [73, -22, 2.1], [66, -25, 2.2]] }),
  buildRoad({ id: 'muehlbruecke', from: 'muehle_o', to: 'muehle_w', w: 2.7, surface: 'wood', deck: true, needs: 'mill', paint: 'none', pts: [[66, -25, 2.2], [57, -26, 2.25], [48, -27.5, 2.3]] }),
  buildRoad({ id: 'muehle2', from: 'muehle_w', to: 'nord', w: 3.2, surface: 'dirt', needs: 'mill', paint: 'none', pts: [[48, -27.5, 2.3], [39, -33, 2.5], [35, -48, 2.7], [33, -70, 2.7], [30, -88, 2.6], [24, -100, 2.6]] }),
  buildRoad({ id: 'land2', from: 'nord', to: 'ziel', w: 4, surface: 'road', pts: [[24, -100, 2.6], [-8, -106, 2.6], [-40, -104, 2.4], [-70, -90, 2], [-92, -66, 1.4], [-104, -36, 1], [-108, -4, 0.6], [-104, 26, 0.3], [-108, 54, 0.2], [-120, 76, 0], [-128, 88, 0]] }),
  // hinter dem Tor geht es weiter: der Feldweg verschwindet im Berg
  buildRoad({ id: 'heimweg', from: 'ziel', to: 'stollen', w: 3.4, surface: 'dirt', side: true, paint: 'none', pts: [[-128, 88, 0], [-134, 95.5, 0.1], [-142, 101, 0.3], [-150, 104, 0.4]] }),
];

const channel: [number, number, number][] = [[76, -74, 5], [70, -58, 6], [62, -42, 7], [57, -24, 7.5], [52, -6, 8], [45, 12, 11], [43, 26, 9.5], [46, 54, 7], [52, 82, 7], [58, 122, 7]];
export function channelAt(x: number, z: number): { d: number; w: number } {
  let best = Infinity, w = 6;
  for (let i = 0; i < channel.length - 1; i++) {
    const [ax, az, aw] = channel[i], [bx, bz, bw] = channel[i + 1];
    const dx = bx - ax, dz = bz - az, t = clamp(((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz), 0, 1);
    const q = Math.hypot(ax + dx * t - x, az + dz * t - z);
    if (q < best) { best = q; w = lerp(aw, bw, t); }
  }
  return { d: best, w };
}
const HZ: [number, number][] = [[2, 0], [-0.7, 1.7], [-5, 2.7], [-9.5, 4.1], [-12, 5], [-15.5, 6.5], [-18.6, 8.1], [-20, 8.3], [-36, 8.3], [-48, 4.5], [-66, 0]];
const profile = (z: number) => {
  if (z >= -0.7) return 0;
  for (let i = 1; i < HZ.length; i++) if (z >= HZ[i][0]) { const t = (HZ[i - 1][0] - z) / (HZ[i - 1][0] - HZ[i][0]); return lerp(HZ[i - 1][1], HZ[i][1], t); }
  return 0;
};
function natural(x: number, z: number) {
  let y = fbm(x * 0.013 + 3, z * 0.013) * 3.4 * smooth(26, 80, Math.hypot(x + 4, z - 14)) + fbm(x * 0.07, z * 0.07) * 0.35 * smooth(10, 30, Math.hypot(x + 6, z - 3));
  // Bankhügel mit Stützmauer am Ladeplatz
  const S = smooth(-30, -13, x) * (1 - smooth(17, 31, x));
  const wall = smooth(-13.5, -11.5, x) * (1 - smooth(2.4, 4.4, x));
  const slope = 1.7 * (1 - smooth(-0.7, 9, z)) * (z > -0.7 ? 1 : 0);
  y += Math.max(profile(z), slope * (1 - wall)) * S;
  if (z > 40) y += smooth(70, 100, z) * 7;
  y += smooth(148, 172, x) * 14 + smooth(-138, -160, x) * 12 + smooth(-118, -140, z) * 13;
  const c = channelAt(x, z), k = 1 - smooth(c.w * 0.55, c.w + 1.6, c.d);
  return lerp(y, -2.7 + fbm(x * 0.1, z * 0.1) * 0.3, k);
}
const blended = blendRoads(roads, natural);
const pieces: PieceDef[] = [
  // Weg A: die lange Rinne
  { id: 'A1', a: [6, 9.35, -18.2], b: [11.2, 7.5, -15.95], w: 1.35, l: 0.5, r: 0.5, floor: true, mat: 'wood' },
  { id: 'A1e', a: [11.2, 7.4, -15.95], b: [12.55, 7.0, -15.36], w: 1.5, l: 0.85, r: 0.85, end: 1.15, mat: 'board', slot: { kind: 'wall', cost: 2, name: 'Aussenkurve', route: 'A', needed: true } },
  { id: 'A2a', a: [12.9, 6.41, -15.56], b: [10.2, 5.76, -13.9], w: 1.8, l: 0.6, r: 0.85, floor: true, mat: 'wood' },
  { id: 'A2x', a: [11.9, 6.17, -14.95], b: [12.92, 6.41, -15.57], w: 1.7, l: 0, r: 0, end: 0.75, mat: 'board', link: 'A1e' },
  { id: 'A2b', a: [10.5, 5.74, -14.1], b: [6.6, 4.87, -11.9], w: 1.6, l: 0.5, r: 0.5, floor: true, mat: 'wood', weak: 'A2s' },
  { id: 'A2s', a: [8.7, 5.1, -13.1], b: [8.3, 5.1, -12.87], w: 1.4, l: 0, r: 0, mat: 'board', slot: { kind: 'support', cost: 1, name: 'Wackliges Brett', route: 'A', needed: true } },
  { id: 'A2c', a: [6.9, 4.85, -12.1], b: [3.1, 4.08, -10.35], w: 1.6, l: 0.5, r: 0.5, floor: true, mat: 'wood' },
  { id: 'A3', a: [3.55, 3.68, -11.5], b: [-3.5, 2.05, 0.3], w: 2, l: 0.6, r: 0.5, floor: true, mat: 'wood' },
  { id: 'A3b', a: [4.0, 3.85, -12.3], b: [3.45, 3.72, -11.3], w: 2.2, l: 0, r: 0.5, mat: 'wood' },
  { id: 'A2r', a: [3.55, 3.68, -11.5], b: [1.35, 3.17, -7.85], w: 2.06, l: 0, r: 1.15, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Niedrige Bordwand', route: 'A', needed: false } },
  // Weg B: der gegrabene Kanal
  { id: 'B0', a: [5.4, 9.35, -18.4], b: [2.6, 7.15, -15.2], w: 1.3, l: 0.5, r: 0.5, floor: true, mat: 'wood' },
  { id: 'B1', a: [2.9, 7.2, -15.5], b: [-0.6, 5.35, -12.1], w: 1.45, l: 0.45, r: 0.45, floor: true, mat: 'earth', slot: { kind: 'dig', cost: 0, name: 'Oberer Graben', route: 'B', needed: true } },
  { id: 'B2', a: [-0.3, 5.42, -12.4], b: [-2.9, 4.45, -9.3], w: 1.5, l: 0.45, r: 0.35, floor: true, mat: 'earth', slot: { kind: 'dig', cost: 0, name: 'Kurvengraben', route: 'B', needed: true } },
  { id: 'B2w', a: [-0.9, 5.2, -11.7], b: [-3.2, 4.4, -8.9], w: 1.5, l: 0, r: 1.15, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Aussenwand oben', route: 'B', needed: true } },
  { id: 'B3', a: [-2.75, 4.5, -9.6], b: [-4.1, 3.6, -5.9], w: 1.5, l: 0.45, r: 0.35, floor: true, mat: 'earth', slot: { kind: 'dig', cost: 0, name: 'Unterer Graben', route: 'B', needed: true } },
  { id: 'B3w', a: [-2.85, 4.4, -9.3], b: [-4.1, 3.6, -5.8], w: 1.5, l: 0, r: 1.05, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Aussenwand unten', route: 'B', needed: true } },
  { id: 'B4', a: [-4.0, 3.68, -6.2], b: [-4.52, 2.72, -2.6], w: 1.5, l: 0.55, r: 0.75, floor: true, mat: 'earth', slot: { kind: 'dig', cost: 0, name: 'Auslauf', route: 'B', needed: true } },
  { id: 'B5', a: [-4.5, 2.76, -2.9], b: [-4.7, 2.05, 0.3], w: 1.55, l: 0.6, r: 0.6, floor: true, mat: 'board', slot: { kind: 'floor', cost: 1, name: 'Auslaufbrett', route: 'B', needed: true } },
];

const height = fitPieces(pieces, blended);

const bridge = roads.find((r) => r.id === 'bruecke')!;
const GAP: [number, number] = [9.5, 21];
const obstacles: ObstacleDef[] = [];
{
  const step = 2.3, n = Math.floor(bridge.length / step);
  for (const side of [-1, 1] as const) for (let i = 0; i < n; i++) {
    const s0 = i * step, s1 = s0 + step, mid = (s0 + s1) / 2, gap = side < 0 && mid > GAP[0] && mid < GAP[1];
    const a = onRoad(bridge, mid, side * (bridge.w - 0.05), 0.55);
    obstacles.push({ id: gap ? 'bruestung' : side < 0 ? 'gelaender-l' : 'gelaender-r', kind: gap ? 'railgap' : 'rail', shape: 'box', p: a.p, yaw: a.yaw, s: [0.12, 0.55, step / 2], source: gap ? 'bruestung' : undefined });
  }
  const h = onRoad(bridge, GAP[1] + 0.5, -(bridge.w - 0.05), 0);
  obstacles.push({ id: 'warnpfosten', kind: 'hazard', shape: 'cyl', p: h.p, yaw: h.yaw, s: [0.3, 1.35, 0.3] });
}
const gapMid = onRoad(bridge, (GAP[0] + GAP[1]) / 2, -(bridge.w - 0.3));
const sources: SourceDef[] = [
  { id: 'bruestung', p: gapMid.p, yaw: gapMid.yaw, boards: 3, name: 'Brückengeländer', kind: 'railing', opens: 'bruestung', radius: 6.5 },
  { id: 'zaun', p: [-15.5, 0, 9.5], yaw: 0.2, boards: 1, name: 'Gartenzaun', kind: 'fence', radius: 2.4 },
  { id: 'kiste', p: [4.5, 0, 9.4], yaw: 0.6, boards: 1, name: 'Alte Kiste', kind: 'crate', radius: 2 },
];
obstacles.push({ id: 'zaun', kind: 'fence', shape: 'box', p: [-15.5, 0.5, 9.5], yaw: 0.2, s: [1.7, 0.5, 0.1], source: 'zaun' });
obstacles.push({ id: 'kiste', kind: 'crate', shape: 'box', p: [4.5, 0.5, 9.4], yaw: 0.6, s: [0.55, 0.5, 0.55], source: 'kiste' });

const at = (x: number, z: number, up = 0): V3 => [x, height(x, z) + up, z];
const box = (id: string, kind: string, x: number, z: number, s: V3, yaw = 0, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'box', p: at(x, z, s[1]), yaw, s, ...extra });
const cyl = (id: string, kind: string, x: number, z: number, r: number, h: number, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'cyl', p: at(x, z), yaw: 0, s: [r, h, r], ...extra });
box('bank', 'bank', 6, -25.6, [4.6, 3.4, 3.4]);
box('muehle', 'mill', 47.5, -17, [3.2, 4, 3.4], 0.1);
cyl('blechtonne', 'barrel', 15.6, -14.1, 0.45, 1.05);
obstacles.push({ id: 'stuetzmauer', kind: 'wall', shape: 'box', p: [-4.6, 0.82, -0.85], yaw: 0, s: [6.6, 0.82, 0.25], hidden: true });
box('hof-silo', 'silo', -26, -10, [2.2, 4, 2.2]);
// Mais: Heuballen lassen eine breite Gasse
for (const [i, s, off] of [[0, 62, 3.6], [1, 78, -3.7], [2, 97, 3.4]] as const) { const q = onRoad(roads.find((r) => r.id === 'mais')!, s, off); cyl(`ballen-${i}`, 'bale', q.p[0], q.p[2], 0.95, 1.7); }
// Landstrasse: Dinge, an denen man vorbeimuss
{
  const l1 = roads.find((r) => r.id === 'land1')!, l2 = roads.find((r) => r.id === 'land2')!;
  const on = (r: typeof l1, s: number, off: number) => onRoad(r, s, off);
  let q = on(l1, 96, 3.2); box('karren', 'cart', q.p[0], q.p[2], [0.95, 0.75, 1.5], q.yaw + 0.25);
  q = on(l1, 168, -3.3); cyl('ballen-l1', 'bale', q.p[0], q.p[2], 0.95, 1.7);
  q = on(l2, 62, 3.1); cyl('ballen-l2', 'bale', q.p[0], q.p[2], 0.95, 1.7);
  q = on(l2, 118, -3.2); box('holzstoss', 'logs', q.p[0], q.p[2], [0.9, 0.6, 1.7], q.yaw);
  q = on(l2, 188, 3.3); box('milchkannen', 'milk', q.p[0], q.p[2], [0.6, 0.6, 0.9], q.yaw);
}

const props: PropDef[] = [];
const rnd = new Rng(7331);
const free = (x: number, z: number, m: number) => {
  if (roads.some((r) => nearest(r, x, z).d < r.w + m)) return false;
  if (x > -20 && x < 24 && z > -40 && z < 14) return false;
  return Math.hypot(x - 47.5, z + 17) > 8;
};
// Maisfeld beidseits der Umfahrung
const maize = roads.find((r) => r.id === 'mais')!, field = (x: number, z: number) => { const q = nearest(maize, x, z); return q.s > 40 && q.s < maize.length - 12 && q.d < maize.w + 13; };
let trees = 0;
for (let i = 0; i < 2600 && trees < 330; i++) {
  const x = rnd.range(-155, 168), z = rnd.range(-134, 112);
  if (!free(x, z, 3.2) || channelAt(x, z).d < channelAt(x, z).w + 1.5 || fbm(x * 0.03 + 9, z * 0.03) < -0.02) continue;
  if (field(x, z)) continue;
  const s = rnd.range(1.5, 2.9), puff = fbm(x * 0.02 - 5, z * 0.02) > 0.05;
  props.push({ asset: treeKind(roads, x, z, puff ? 'puff' : 'pine', rnd.int(2)), p: at(x, z, -0.1), yaw: rnd.range(0, 6.28), s });
  trees++;
}
for (let i = 0, n = 0; i < 900 && n < 150; i++) {
  const x = rnd.range(-150, 160), z = rnd.range(-130, 105);
  if (!free(x, z, 2.1) || field(x, z)) continue;
  const inCh = channelAt(x, z).d < channelAt(x, z).w * 0.8;
  props.push({ asset: inCh || rnd.next() < 0.35 ? `rock${rnd.int(3)}` : 'bush', p: at(x, z, -0.05), yaw: rnd.range(0, 6.28), s: rnd.range(1.05, 1.9) });
  n++;
}
for (const [x, z] of [[-14, 14], [8.6, 15.8], [18.4, 2.6], [-18.5, 7.4], [22, -4]] as const) props.push({ asset: 'stump', p: at(x, z), yaw: x, s: 1.1 });
const put = (asset: string, x: number, z: number, yaw: number, s = 1) => props.push({ asset, p: at(x, z), yaw, s });
put('mascot', -27, 12.6, 1.2); put('scarecrow', 71, 44, 2.6); put('pipehead', 77, -76, 0.4); put('boat', 45.4, 39.5, 0.7);
for (let i = 0; i < 7; i++) { const q = onRoad(roads[9], 20 + i * 38, 6.2); put(i % 3 === 1 ? 'mast' : 'pole', q.p[0], q.p[2], q.yaw); }
for (let i = 0; i < 6; i++) { const q = onRoad(roads[5], 14 + i * 38, 6.2); put(i % 3 === 1 ? 'mast' : 'pole', q.p[0], q.p[2], q.yaw); }

// Spuren der Crew: Sie hat diese Strecke eingerichtet, gesichert und mehrmals verlassen
props.push(...filed(props, roads, [['land1', 46], ['land2', 70], ['land2', 200]], at), ...traces([
  ['tafel2', 'hof', 15, 1.9, 0.1], ['stativ', 'hof', 66, 2.6, 0.6], ['felsgurt', 'hof', 82, 3.6, 0.3], ['tafel0', 'hof', 99, 1.7, -0.1], ['spule', 'hof', 116, -2.6, 0.9],
  ['tafel6', 'zufahrt', 13, 1.9, -0.12], ['tafel5', 'mais', 17, -2.2, 0.15],
  ['felsgurt', 'land1', 34, 3.4, 0.2], ['tafel1', 'land1', 60, 1.8, -0.1], ['pause', 'land1', 116, 3.6, 0.5], ['spule', 'land1', 143, -2.8, 2.2],
  ['tafel2', 'land2', 26, 1.8, -0.1], ['stativ', 'land2', 52, 2.4, 2], ['spule', 'land2', 98, 2.8, 0.7], ['felsgurt', 'land2', 152, 3.4, -0.2], ['tafel1', 'land2', 206, 1.8, -0.1], ['pause', 'land2', 243, 3.4, -0.6],
] satisfies Trace[], roads, at));
put('pause', -10.4, 9.4, 2.5); put('spule', 9.6, 6.4, 0.5); put('stativ', 8.4, 0.6, 2.4);
const slip = slips([['hof', 53, 1], ['land1', 86, 1], ['land2', 116, 1], ['land2', 232, -1]], roads, at); props.push(...slip.props);
props.push(...cushions({ roads, bounds: [-160, 172, -138, 116], height, seed: 611, keep: (x, z) => !(x > -20 && x < 24 && z > -40 && z < 14) && Math.hypot(x - 47.5, z + 17) > 7 && channelAt(x, z).d > channelAt(x, z).w * 0.55 && props.every((p) => Math.hypot(p.p[0] - x, p.p[2] - z) > (p.asset === 'corn' ? 0.8 : 2.4)) }));
obstacles.push(...closed(roads.find((r) => r.id === 'muehle1')!, 10, 'mill', height, 1, 'tafel4'), ...closed(roads.find((r) => r.id === 'muehle2')!, 71, 'mill', height, -1, 'tafel4'));

const corn = cornfield({ road: maize, roads, from: 44, to: maize.length - 16, deep: 11.5, keep: (x, z) => { const c = channelAt(x, z); return c.d > c.w + 0.8 && Math.hypot(x - 71, z - 44) > 1.4; }, at: (x, z) => at(x, z), id: 'maisfeld', seed: 5150 });
props.push(...corn.props); obstacles.push(...corn.obstacles);
obstacles.push(...bodies(props));

const gate = roads.find((r) => r.id === 'land2')!, end = onRoad(gate, gate.length - 6);
box('tor-l', 'gatepost', ...((): [number, number, V3] => { const q = add(end.p, mul(onRoad(gate, gate.length - 6).t, 0)); const n = [end.t[2], 0, -end.t[0]] as V3; return [q[0] + n[0] * 5.2, q[2] + n[2] * 5.2, [0.6, 2.6, 0.6]]; })(), end.yaw, { hidden: true });
box('tor-r', 'gatepost', ...((): [number, number, V3] => { const n = [end.t[2], 0, -end.t[0]] as V3; return [end.p[0] - n[0] * 5.2, end.p[2] - n[2] * 5.2, [0.6, 2.6, 0.6]]; })(), end.yaw, { hidden: true });

const ground = (x: number, z: number): SurfaceId => (channelAt(x, z).d < channelAt(x, z).w * 0.75 ? 'riverbed' : 'grass');

const roadblocks: MapDef['roadblocks'] = [{ id: 'sperre-1', road: 'land2', at: 140, side: 1 }];
obstacles.push(...blockades(roadblocks, roads, height));

export const smalltown: MapDef = {
  id: 'smalltown', name: 'Small Town Savings',
  bounds: [-160, 172, -138, 116], fine: [-18, 24, -40, 12], fineCell: 0.7, cell: 2.2,
  height, ground, roads,
  truck: { p: [-6.05, 0.05, 2], yaw: Math.PI / 2 },
  spawn: [-1.5, 0.6, 5.2], spawnYaw: yawTo(6, -20),
  mouths: { A: { p: [6.2, 9.75, -18.3], v: [3.4, 0, 1.45] }, B: { p: [5.2, 9.75, -18.2], v: [-1.6, 0, 1.8] } },
  vault: { p: [6, 8.5, -22.1], yaw: Math.PI }, vault2: { p: [9.1, 8.5, -22.1], yaw: Math.PI },
  lever: { p: [0.9, 0, 3.4] }, diverter: { p: [3.4, 0, 4.4] },
  barrel: [15.6, 6, -14.1],
  pieces, sources, obstacles, props, skids: slip.skids,
  gate: { p: end.p, yaw: end.yaw, half: 4.6 },
  startNode: 'start', goalNode: 'ziel',
  police: [{ p: [14, 0.6, 9.6], yaw: 1.25 }, { p: [100, 1.9, 15], yaw: 0 }],
  traffic: [
    { path: [{ road: 'land2', rev: true }, { road: 'land1', rev: true }], speed: 9, asset: 'car0', start: 60 },
    { path: [{ road: 'land2', rev: true }, { road: 'land1', rev: true }], speed: 10, asset: 'car1', start: 210 },
    { path: [{ road: 'land1' }, { road: 'land2' }], speed: 5.5, asset: 'tractor', start: 215 },
  ],
  roadblocks,
  tunnels: ['heimweg'],
  routeNames: { A: 'Lange Rinne', B: 'Steiler Kanal' },
  soil: (x, z) => Math.max(smooth(-16, -11, x) * (1 - smooth(5, 10, x)) * smooth(-1.2, 0.4, z) * (1 - smooth(6.5, 10, z)) * 0.9, field(x, z) ? 0.9 : 0),
  water: { pts: channel, y: -1.75 },
};
