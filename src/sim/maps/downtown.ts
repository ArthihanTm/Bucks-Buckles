import type { SurfaceId } from '../../config';
import { add, clamp, lerp, mul, smooth, yawTo, type V3 } from '../../core/math';
import { Rng, fbm } from '../../core/rng';
import { bodies } from './koerper';
import { blendRoads, blockades, buildRoad, fitPieces, nearest, onRoad, project } from './roads';
import { apart, cushions, filed, slips, traces, treeKind, type Trace } from './spuren';
import type { MapDef, ObstacleDef, PieceDef, PropDef, SourceDef } from './types';

const roads = [
  buildRoad({ id: 'lade', from: 'start', to: 'k1', w: 5, surface: 'road', pts: [[18, 5.2, 0], [4, 5.2, 0], [-10, 5.2, 0], [-21, 5.2, 0]] }),
  buildRoad({ id: 'ausfahrt', from: 'park', to: 'start', w: 2.5, surface: 'concrete', side: true, paint: 'none', pts: [[22.4, -8, 0], [22.3, -3, 0], [21.2, 1.6, 0], [18, 5.2, 0]] }),
  buildRoad({ id: 'ost', from: 'start', to: 'ostrand', w: 5, surface: 'road', side: true, pts: [[18, 5.2, 0], [36, 5.2, 0], [56, 4.4, 0], [78, 2, 0]] }),
  // kurz: durch die Gasse am Waschsalon, vorbei am drehenden Werbeschild
  buildRoad({ id: 'gasse', from: 'k1', to: 'k2', w: 2.75, surface: 'concrete', paint: 'none', pts: [[-21, 5.2, 0], [-21, -6, 0], [-21, -22, 0], [-20.6, -38, 0], [-23, -51, 0], [-31, -62, 0], [-42, -68, 0]] }),
  // lang: Hauptstrasse mit Gegenverkehr
  buildRoad({ id: 'haupt', from: 'k1', to: 'k2', w: 5, surface: 'road', pts: [[-21, 5.2, 0], [-38, 5.4, 0], [-54, 2.5, 0], [-65, -7, 0], [-69, -22, 0], [-68, -40, 0], [-64, -55, 0], [-55, -65, 0], [-42, -68, 0]] }),
  buildRoad({ id: 'quer', from: 'k2', to: 'querrand', w: 4.4, surface: 'road', side: true, pts: [[-42, -68, 0], [-24, -73, 0], [-2, -76, 0], [24, -76, 0], [50, -73, 0], [74, -71, 0]] }),
  buildRoad({ id: 'nord', from: 'k2', to: 'bau', w: 4.6, surface: 'road', pts: [[-42, -68, 0], [-42, -82, 0.1], [-46, -98, 0.4], [-58, -111, 0.8], [-78, -117, 1.2], [-98, -114, 1.6], [-114, -104, 2]] }),
  buildRoad({ id: 'west', from: 'bau', to: 'westrand', w: 4.4, surface: 'road', side: true, pts: [[-114, -104, 2], [-132, -113, 2.6], [-152, -114, 3.2], [-172, -112, 3.4]] }),
  buildRoad({ id: 'ring', from: 'bau', to: 'ziel', w: 4, surface: 'road', pts: [[-114, -104, 2], [-129, -88, 2.4], [-137, -66, 2.4], [-136, -42, 1.8], [-130, -18, 1.2], [-130, 6, 0.8], [-137, 28, 0.5], [-148, 46, 0.2], [-157, 60, 0]] }),
  buildRoad({ id: 'heimweg', from: 'ziel', to: 'stollen', w: 3.4, surface: 'dirt', side: true, paint: 'none', pts: [[-157, 60, 0], [-163, 68, 0.1], [-170, 73.5, 0.3], [-177, 76.5, 0.4]] }),
];
const road = (id: string) => roads.find((r) => r.id === id)!;

// Hochbank am Hang: das Gold fällt über mehrere Höhenstufen bis zur Ladefläche
const HZ: [number, number][] = [[2, 0], [-0.4, 1.2], [-4.4, 2.4], [-9, 4.1], [-12, 5.3], [-15.5, 7.3], [-19, 9.6], [-21.5, 10.25], [-38, 10.25], [-52, 4], [-62, 0]];
const profile = (z: number) => {
  if (z >= HZ[0][0]) return 0;
  for (let i = 1; i < HZ.length; i++) if (z >= HZ[i][0]) { const t = (HZ[i - 1][0] - z) / (HZ[i - 1][0] - HZ[i][0]); return lerp(HZ[i - 1][1], HZ[i][1], t); }
  return 0;
};
/** Boden des Waschsalons */
export const SALON = { x0: -12.4, x1: -1.9, z0: -12.6, z1: -4.4, y: 2.45 };
/** Wie weit der Hang an dieser Stelle steht: hinter dem Waschsalon weicht er zurück, damit die Häuser der Gasse auf Strassenhöhe stehen */
const flank = (x: number, z: number) => { const back = 1 - smooth(-15.5, -12.8, z); return smooth(lerp(-19, -10.4, back), lerp(-12.5, -5.4, back), x) * (1 - smooth(16.5, 22, x)); };
function natural(x: number, z: number) {
  let y = profile(z) * flank(x, z);
  const inS = smooth(SALON.x0 - 1.2, SALON.x0 - 0.2, x) * (1 - smooth(SALON.x1, SALON.x1 + 0.9, x)) * smooth(SALON.z0 - 1, SALON.z0 - 0.2, z) * (1 - smooth(SALON.z1, SALON.z1 + 0.8, z));
  y = lerp(y, SALON.y - 0.12, inS);
  // Stadtrand: sanfte Hügel, zum Kartenrand hin ein Wall
  const out = Math.max(smooth(-84, -120, x), smooth(-84, -112, z), smooth(24, 50, z));
  y += out * (fbm(x * 0.02 + 7, z * 0.02) * 3.2 + 1.1) + smooth(-158, -184, x) * 13 + smooth(-130, -152, z) * 13 + smooth(62, 88, z) * 11 + smooth(62, 84, x) * 9;
  return y;
}
const pieces: PieceDef[] = [
  // Weg A: der breite Umweg über die Parkhausrampen
  { id: 'A1', a: [6, 11.2, -20.2], b: [15, 9.25, -17], w: 1.9, l: 0.5, r: 0.5, floor: true, mat: 'concrete' },
  { id: 'A1e', a: [15, 9.15, -17], b: [16.45, 8.7, -16.4], w: 2, l: 1.1, r: 1.1, end: 1.9, mat: 'board', slot: { kind: 'wall', cost: 2, name: 'Rampenkurve', route: 'A', needed: true } },
  { id: 'A2a', a: [16.8, 8.12, -16.7], b: [11.7, 6.95, -13.6], w: 2.1, l: 0.6, r: 0.9, floor: true, mat: 'concrete' },
  { id: 'A2x', a: [15.7, 7.88, -16.05], b: [16.84, 8.14, -16.72], w: 1.9, l: 0, r: 0, end: 1.3, mat: 'board', link: 'A1e' },
  { id: 'A2b', a: [12, 6.93, -13.78], b: [8.1, 6.02, -11.45], w: 1.7, l: 0.55, r: 0.6, floor: true, mat: 'board', weak: 'A2s', slot: { kind: 'floor', cost: 2, name: 'Rampenlücke', route: 'A', needed: true } },
  { id: 'A2s', a: [10.3, 6.3, -12.8], b: [9.9, 6.3, -12.55], w: 1.4, l: 0, r: 0, mat: 'board', slot: { kind: 'support', cost: 1, name: 'Durchhängendes Brett', route: 'A', needed: true } },
  { id: 'A2c', a: [8.4, 6.02, -11.65], b: [3.0, 4.42, -9.9], w: 1.7, l: 0.5, r: 0.55, floor: true, mat: 'wood' },
  { id: 'A3', a: [3.55, 4.0, -11.2], b: [-3.5, 2.05, 0.3], w: 2, l: 0.6, r: 0.5, floor: true, mat: 'wood' },
  { id: 'A3b', a: [4.05, 4.2, -12.05], b: [3.45, 4.03, -11.05], w: 2.2, l: 0, r: 0.55, mat: 'wood' },
  { id: 'A2r', a: [3.55, 4.0, -11.2], b: [1.3, 3.38, -7.55], w: 2.06, l: 0, r: 1.2, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Niedrige Bordwand', route: 'A', needed: false } },
  // Weg B: das steile Fallrohr durch den Waschsalon
  { id: 'B0', a: [5.4, 11.2, -20.4], b: [2.5, 9.55, -17.2], w: 1.3, l: 0.5, r: 0.5, floor: true, mat: 'wood' },
  { id: 'B0w', a: [3.6, 10.1, -18.4], b: [1.7, 9.0, -16.2], w: 1.36, l: 0, r: 1.1, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Einlauf am Rohr', route: 'B', needed: true } },
  { id: 'B1', a: [2.8, 9.5, -17.5], b: [-3.1, 5.35, -11.7], w: 1.5, l: 1, r: 1, floor: true, roof: true, mat: 'pipe' },
  { id: 'B2', a: [-2.9, 5.2, -12.1], b: [-4.3, 4.0, -7.7], w: 1.7, l: 0.55, r: 0.6, floor: true, mat: 'board', slot: { kind: 'floor', cost: 2, name: 'Rutsche im Waschsalon', route: 'B', needed: true } },
  { id: 'B2w', a: [-3.0, 5.2, -11.9], b: [-4.3, 4.0, -7.7], w: 1.76, l: 0, r: 1.5, mat: 'board', slot: { kind: 'wall', cost: 1, name: 'Spritzschutz', route: 'B', needed: false } },
  { id: 'B3', a: [-4.2, 4.0, -8.0], b: [-4.7, 2.05, 0.3], w: 1.75, l: 0.6, r: 0.7, floor: true, mat: 'board', slot: { kind: 'floor', cost: 2, name: 'Fensterbrett', route: 'B', needed: true } },
];
const height = fitPieces(pieces, blendRoads(roads, natural, 0.12, 0.9, 3.4));

const obstacles: ObstacleDef[] = [];
const at = (x: number, z: number, up = 0): V3 => [x, height(x, z) + up, z];
const box = (id: string, kind: string, x: number, z: number, s: V3, yaw = 0, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'box', p: at(x, z, s[1]), yaw, s, ...extra });
const cyl = (id: string, kind: string, x: number, z: number, r: number, h: number, extra: Partial<ObstacleDef> = {}) => obstacles.push({ id, kind, shape: 'cyl', p: at(x, z), yaw: 0, s: [r, h, r], ...extra });

// ---------------------------------------------------------------- Bauten am Ladeplatz
obstacles.push({ id: 'bank', kind: 'house', asset: 'hochbank', shape: 'box', p: [6, 10.25 + 6, -27.6], yaw: 0, s: [6.2, 6, 3.4] });
obstacles.push({ id: 'parkhaus', kind: 'house', asset: 'parkhaus', shape: 'box', p: [27.4, 6, -19], yaw: 0, s: [7.4, 6, 11] });
obstacles.push({ id: 'waschsalon', kind: 'house', asset: 'waschsalon', shape: 'box', p: [-15, 4.2, -8.6], yaw: 0, s: [2.5, 4.2, 4.6] });
obstacles.push({ id: 'waschsalon-rueckwand', kind: 'house', hidden: true, shape: 'box', p: [-7.4, 4.9, -13.1], yaw: 0, s: [5.4, 2.4, 0.2] });
box('schranke', 'gatebar', 22.3, -3.4, [1.5, 0.55, 0.14], 0, { source: 'schranke', asset: 'schlagbaum' });
const sources: SourceDef[] = [
  { id: 'schranke', p: [22.3, 0, -3.4], yaw: 0, boards: 3, name: 'Ausfahrtsschranke', kind: 'gatebar', opens: 'ausfahrt', radius: 2.4 },
  { id: 'palette', p: [9.6, 0, 11.6], yaw: 0.4, boards: 1, name: 'Palettenstapel', kind: 'pallet', radius: 2 },
  { id: 'geruest', p: [-7.5, 0, 12.4], yaw: 0, boards: 2, name: 'Bauzaun', kind: 'sitefence', radius: 2.4 },
];
box('palette', 'pallet', 9.6, 11.6, [0.7, 0.4, 0.7], 0.4, { source: 'palette', asset: 'palette' });
box('geruest', 'sitefence', -7.5, 12.4, [1.8, 0.7, 0.16], 0, { source: 'geruest', asset: 'bauzaun' });
obstacles.push({ id: 'hydrant-lade', kind: 'hydrant', shape: 'cyl', p: at(13.6, 11.4), s: [0.3, 1, 0.3], asset: 'hydrant' });

// ---------------------------------------------------------------- Häuserzeilen: [Modell, x, z, Drehung, halbe Breite, halbe Tiefe, halbe Höhe]
const H: [string, number, number, number, number, number, number][] = [
  // Gasse, Ostseite
  ['haus_ziegel', -14.2, -20.4, -Math.PI / 2, 4.5, 3.2, 6], ['haus_rose', -13.8, -30.6, -Math.PI / 2, 4.5, 3.2, 6], ['laden_mint', -13.4, -41.6, -Math.PI / 2, 5, 3.6, 3.6],
  ['haus_sand', -12.4, -53.4, -0.95, 4.5, 3.2, 6],
  // Gasse, Westseite
  ['haus_sand', -29.4, -4.6, Math.PI / 2, 4.5, 3.4, 6], ['haus_pflaume', -29.2, -15.2, Math.PI / 2, 4.5, 3.4, 6], ['laden_rose', -32.0, -28.2, Math.PI / 2, 5, 3.6, 3.6], ['haus_ziegel', -30.2, -40.6, Math.PI / 2, 4.5, 3.4, 6], ['haus_mint', -34.6, -51.4, Math.PI / 2 + 0.5, 4.5, 3.2, 6],
  // Hauptstrasse, Innenseite
  ['laden_sand', -40, -5.4, 0, 5, 3.6, 3.6], ['haus_rose', -50.6, -7.8, 0.35, 4.5, 3.2, 6], ['haus_mint', -58.4, -18.4, Math.PI / 2 - 0.1, 4.5, 3.2, 6], ['haus_ziegel', -59.6, -29.6, Math.PI / 2, 4.5, 3.2, 6], ['laden_rose', -57.6, -41.4, Math.PI / 2 + 0.15, 5, 3.6, 3.6], ['haus_pflaume', -52.4, -52, Math.PI / 2 + 0.55, 4.5, 3.2, 6],
  ['hochhaus', -45, -28, 0, 5.2, 5.2, 11], ['haus_sand', -44.6, -42, 0, 4.5, 3.2, 6],
  // Hauptstrasse, Aussenseite
  ['haus_pflaume', -31.4, 16.6, Math.PI, 4.5, 3.4, 6], ['laden_mint', -42.4, 17.2, Math.PI, 5, 3.6, 3.6], ['haus_ziegel', -54.4, 16, Math.PI - 0.2, 4.5, 3.4, 6], ['haus_sand', -66.4, 9.6, Math.PI - 0.75, 4.5, 3.4, 6], ['haus_rose', -77.6, -4, -Math.PI / 2 - 0.25, 4.5, 3.4, 6], ['laden_sand', -81, -17, -Math.PI / 2 - 0.05, 5, 3.6, 3.6], ['haus_mint', -80.6, -29.4, -Math.PI / 2, 4.5, 3.4, 6], ['haus_pflaume', -79.8, -41.2, -Math.PI / 2, 4.5, 3.4, 6], ['haus_ziegel', -76.6, -53.4, -Math.PI / 2 + 0.3, 4.5, 3.4, 6], ['laden_rose', -68.4, -66.6, -Math.PI / 2 + 0.75, 5, 3.6, 3.6],
  // Ladestrasse gegenüber und Osten
  ['haus_mint', -18.6, 16.8, Math.PI, 4.5, 3.4, 6], ['laden_sand', 0.4, 18.2, Math.PI, 5, 3.6, 3.6], ['haus_rose', 17.6, 17.6, Math.PI, 4.5, 3.4, 6], ['haus_ziegel', 28.6, 17.2, Math.PI, 4.5, 3.4, 6], ['laden_mint', 40.6, 16.8, Math.PI, 5, 3.6, 3.6], ['haus_sand', 43, -6.6, 0, 4.5, 3.4, 6], ['haus_pflaume', 54, -7.4, 0.05, 4.5, 3.4, 6], ['hochhaus', 48, -24, 0, 5.2, 5.2, 11],
  // Querstrasse und Norden
  ['haus_rose', -23, -85.6, Math.PI + 0.2, 4.5, 3.4, 6], ['laden_sand', -10.4, -88.4, Math.PI + 0.1, 5, 3.6, 3.6], ['haus_mint', 2.4, -89, Math.PI, 4.5, 3.4, 6], ['haus_ziegel', 14, -89, Math.PI, 4.5, 3.4, 6], ['haus_sand', 0, -63.6, 0, 4.5, 3.4, 6], ['laden_rose', 13, -63.4, 0, 5, 3.6, 3.6], ['haus_pflaume', 26, -63.4, 0, 4.5, 3.4, 6], ['haus_rose', 37, -61.4, -0.1, 4.5, 3.4, 6],
  ['haus_sand', -56.4, -84.6, Math.PI / 2 - 0.15, 4.5, 3.4, 6], ['laden_mint', -31.2, -94.6, -Math.PI / 2 - 0.3, 5, 3.6, 3.6], ['haus_ziegel', -37.6, -107.4, -Math.PI / 2 - 0.6, 4.5, 3.4, 6],
];
/** Jede Front schaut zur nächsten Strasse, leicht schief wie die Häuser selbst */
const front = (x: number, z: number, i: number) => { let b = { d: 99, x: 0, z: 1 }; for (const r of roads) { if (r.id === 'ausfahrt') continue; const n = nearest(r, x, z), q = onRoad(r, n.s).p; if (n.d < b.d) b = { d: n.d, x: q[0] - x, z: q[2] - z }; } return Math.atan2(b.x, b.z) + Math.sin(i * 2.7) * 0.03; };
H.forEach(([a, x, z, , hw, hd, hh], i) => { const yaw = front(x, z, i); box(`haus-${i}`, 'house', x, z, [hw, hh, hd], yaw, { asset: a }); });

// ---------------------------------------------------------------- Engstelle: Schild mit vorauslaufendem Schatten
obstacles.push({ id: 'schild', kind: 'sign', shape: 'box', p: [-23.5, 2.2, -28.4], yaw: 0, s: [2.35, 1.35, 0.14], dynamic: 'sign' });
const put = (id: string, kind: string, r: string, s: number, off: number, asset: string, sz: V3 | [number, number], dy = 0) => { const q = onRoad(road(r), s, off); if (sz.length === 2) cyl(id, kind, q.p[0], q.p[2], sz[0], sz[1], { asset, yaw: q.yaw + dy }); else box(id, kind, q.p[0], q.p[2], sz, q.yaw + dy, { asset }); };
put('muell-gasse', 'bin', 'gasse', 47, -2.3, 'muell', [0.6, 0.55, 0.6]); put('einkaufswagen', 'cart', 'gasse', 74, -2.2, 'einkaufswagen', [0.45, 0.5, 0.65], 0.5);
// Hauptstrasse: geparkte Wagen verengen die eigene Spur
for (const [i, s, a] of [[0, 20, 'car1'], [1, 27, 'car3'], [2, 62, 'car2'], [3, 96, 'taxi']] as const) put(`parkauto-${i}`, 'parked', 'haupt', s, 4.2, a, [0.95, 0.75, 1.75]);
// Baustelle an der Nordkurve
put('bauzaun-1', 'site', 'nord', 42, 3.4, 'bauzaun', [1.8, 0.7, 0.2]); put('rohr', 'site', 'nord', 53, 3.5, 'rohre', [0.8, 0.6, 1.7]); put('bauzaun-2', 'site', 'nord', 63, 3.4, 'bauzaun', [1.8, 0.7, 0.2]);
for (const s of [34, 38, 47, 58, 68, 73]) put('kegel-bau', 'cone', 'nord', s, 1.75 + (s === 34 || s === 73 ? 1.6 : 0), 'kegel', [0.2, 0.7]);
put('container', 'site', 'nord', 52, 8.2, 'container', [1.3, 1.25, 3]); put('kiste-ring', 'crate', 'ring', 44, 3.1, 'crate', [0.55, 0.5, 0.55]); put('muell-ring', 'bin', 'ring', 96, 3.1, 'muell', [0.6, 0.55, 0.6]);
// Laternen: fest im Boden
let li = 0; const lamp = (r: string, s: number, side: number) => { const rd = road(r), q = onRoad(rd, s, side * (rd.w + 0.95)); cyl(`laterne-${li++}`, 'lamp', q.p[0], q.p[2], 0.13, 4, { asset: 'laterne', yaw: q.yaw + (side > 0 ? Math.PI / 2 : -Math.PI / 2) }); };
for (let s = 12; s < road('haupt').length - 6; s += 19) lamp('haupt', s, li % 2 ? 1 : -1); for (const s of [4, 24]) lamp('ost', s, 1); for (let s = 14; s < 88; s += 21) lamp('quer', s, 1); for (let s = 10; s < 38; s += 14) lamp('nord', s, 1); for (let s = 16; s < road('ring').length - 20; s += 34) lamp('ring', s, 1);
for (const [x, z, y] of [[-15.6, 10.9, Math.PI], [-26.8, -0.8, 0], [-36.4, -61.4, 0], [-47.6, -75, Math.PI]] as const) cyl('ampel', 'light', x, z, 0.14, 3.6, { asset: 'ampel', yaw: y });

const props: PropDef[] = [], rnd = new Rng(909);
const solid = obstacles.filter((o) => o.kind === 'house');
const free = (x: number, z: number, m: number) => !roads.some((r) => nearest(r, x, z).d < r.w + m) && !(x > -20 && x < 36 && z > -42 && z < 14) && !solid.some((o) => Math.abs(x - o.p[0]) < Math.hypot(o.s[0], o.s[2]) + 1 && Math.abs(z - o.p[2]) < Math.hypot(o.s[0], o.s[2]) + 1);
/** gepflasterte Innenstadt, 0 bis 1 */
const inner = (x: number, z: number) => smooth(-94, -84, x) * (1 - smooth(60, 72, x)) * smooth(-100, -88, z) * (1 - smooth(20, 27, z));
/** kleine Grünflächen zwischen den Häusern */
const park = (x: number, z: number) => Math.max(1 - smooth(7, 9, Math.hypot(x + 41, z + 16)), 1 - smooth(8, 10.5, Math.hypot(x - 2, z + 50)), 1 - smooth(9, 12, Math.hypot((x - 34) * 0.7, z + 44)));
/** Wiese am Hang unter der Hochbank, mit unregelmässigem Rand. Der Vorplatz oben und der Waschsalon bleiben gepflastert. */
const hang = (x: number, z: number) => smooth(0.7, 1.9, profile(z) * flank(x, z) + fbm(x * 0.22 + 3, z * 0.22) * 1.3) * Math.max(smooth(-21.8, -20, z), 1 - smooth(-37, -34.5, z)) * (1 - smooth(SALON.x0 - 1.6, SALON.x0 - 0.6, x) * (1 - smooth(SALON.x1 + 0.6, SALON.x1 + 1.6, x)) * smooth(SALON.z0 - 1.4, SALON.z0 - 0.4, z));
let trees = 0;
for (let i = 0; i < 2600 && trees < 240; i++) {
  const x = rnd.range(-178, 74), z = rnd.range(-144, 80), wild = 1 - inner(x, z); if (!free(x, z, 3.4) || (wild < 0.6 && park(x, z) < 0.5) || (wild > 0.6 && fbm(x * 0.03 + 9, z * 0.03) < -0.05)) continue;
  const s = rnd.range(1.5, 2.8), puff = wild < 0.6 || fbm(x * 0.02 - 5, z * 0.02) > 0;
  props.push({ asset: treeKind(roads, x, z, puff ? 'puff' : 'pine', rnd.int(2)), p: at(x, z, -0.1), yaw: rnd.range(0, 6.28), s }); trees++;
}
for (let i = 0, n = 0; i < 500 && n < 70; i++) { const x = rnd.range(-176, 70), z = rnd.range(-140, 76); if (!free(x, z, 2.1) || inner(x, z) > 0.4) continue; props.push({ asset: rnd.next() < 0.4 ? `rock${rnd.int(3)}` : 'bush', p: at(x, z, -0.05), yaw: rnd.range(0, 6.28), s: rnd.range(1.05, 1.8) }); n++; }
const deco = (asset: string, x: number, z: number, yaw: number, s = 1) => props.push({ asset, p: at(x, z), yaw, s });
for (const [x, z] of [[-26.4, 11.9], [-48.6, 11.8], [7.4, 12.6], [22.6, 11.9], [-47.8, -60.6], [33, -1.2]] as const) deco('kuebel', x, z, x, 1);
for (const [x, z, y] of [[-36.8, 11.9, Math.PI], [4.2, 13.2, Math.PI], [-9.8, -80.6, Math.PI], [-75.2, -23, -Math.PI / 2]] as const) deco('sitzbank', x, z, y);
for (const [x, z, y] of [[-13.4, 11.4, Math.PI], [-28.2, -0.9, 0], [11.6, -0.6, 0]] as const) deco('parkuhr', x, z, y);
deco('kran', -70, -98, 0.7); deco('geruestwand', -56.4, -84.6, Math.PI / 2 - 0.15); deco('schlauch', -88.5, -108.4, 0); deco('ordner', -63.4, -97.2, -2.6);
for (let i = 0; i < 5; i++) { const q = onRoad(road('ring'), 20 + i * 34, -6.2); deco(i % 3 === 1 ? 'mast' : 'pole', q.p[0], q.p[2], q.yaw); }

// Spuren der Crew: Häuser fachgerecht abgestützt, Umwege angeschrieben, alte Ausrutscher am Ring geflickt
H.forEach(([, x, z, , hw, hd], i) => {
  if (i % 3 !== 1) return; const o = obstacles.find((q) => q.id === `haus-${i}`)!, y = o.yaw!, c = Math.cos(y), s = Math.sin(y);
  for (const sd of i % 2 ? [1, -1] : [-1, 1]) { const u = sd * hw * 0.62, v = hd + 1.86, px = x + u * c + v * s, pz = z - u * s + v * c; if (roads.some((r) => project(r, px, pz).d < r.w + 1.0) || obstacles.some((q) => q !== o && Math.hypot(q.p[0] - px, q.p[2] - pz) < 1.6 + (q.kind === 'house' ? 3.2 : 0)) || props.some((q) => Math.hypot(q.p[0] - px, q.p[2] - pz) < 1.9)) continue; deco('stuetze', px, pz, y); break; }
});
props.push(...filed(props, roads, [['ring', 60], ['nord', 30]], at), ...traces([
  ['tafel0', 'haupt', 10, -1.6, 0.1], ['tafel5', 'nord', 24, 1.9, -0.1], ['spule', 'nord', 49, -2.6, 0.8], ['stativ', 'nord', 79, 2.4, 1.4],
  ['felsgurt', 'ring', 26, 3.4, 0.2], ['tafel1', 'ring', 45, 1.8, -0.1], ['pause', 'ring', 82, 3.4, 0.4], ['tafel2', 'ring', 110, 1.8, -0.1], ['spule', 'ring', 141, -2.6, 1.8],
] satisfies Trace[], roads, at));
const slip = slips([['ring', 74, -1], ['ring', 156, 1]], roads, at); props.push(...slip.props);
const platz = apart(props, () => 2.4), wide = apart(solid, () => 8);
props.push(...cushions({ roads, bounds: [-186, 82, -152, 90], height, seed: 612, keep: (x, z) => inner(x, z) < 0.25 && !(x > -22 && x < 26 && z > -42 && z < 14) && wide(x, z) && platz(x, z) }));
obstacles.push(...bodies(props));

const ring = road('ring'), end = onRoad(ring, ring.length - 6), nx = end.t[2], nz = -end.t[0];
for (const s of [1, -1]) box(s > 0 ? 'tor-l' : 'tor-r', 'gatepost', end.p[0] + nx * 5.2 * s, end.p[2] + nz * 5.2 * s, [0.6, 2.6, 0.6], end.yaw, { hidden: true });
const roadblocks: MapDef['roadblocks'] = [{ id: 'sperre-1', road: 'nord', at: 88, side: 1 }, { id: 'sperre-2', road: 'ring', at: 122, side: 1 }];
obstacles.push(...blockades(roadblocks, roads, height));
const ground = (x: number, z: number): SurfaceId => (inner(x, z) > 0.5 && park(x, z) < 0.5 && hang(x, z) < 0.5 ? 'concrete' : 'grass');
void add; void mul; void clamp;

export const downtown: MapDef = {
  id: 'downtown', name: 'Downtown',
  bounds: [-186, 82, -152, 90], fine: [-20, 24, -30, 10], fineCell: 0.7, cell: 2.4,
  height, ground, roads, boards: 4, city: true,
  truck: { p: [-6.05, 0.05, 2], yaw: Math.PI / 2 },
  spawn: [-1.5, 0.6, 5.4], spawnYaw: yawTo(6, -20),
  mouths: { A: { p: [6.2, 11.65, -20.3], v: [3.4, 0, 1.3] }, B: { p: [5.2, 11.6, -20.2], v: [-1.6, 0, 1.8] } },
  vault: { p: [6, 10.65, -24.1], yaw: Math.PI }, vault2: { p: [9.1, 10.65, -24.1], yaw: Math.PI },
  lever: { p: [0.9, 0, 3.4] }, diverter: { p: [3.4, 0, 4.4] },
  barrel: [18.6, 5.2, -15.4],
  pieces, sources, obstacles, props, skids: slip.skids,
  gate: { p: end.p, yaw: end.yaw, half: 4.6 },
  startNode: 'start', goalNode: 'ziel',
  police: [{ p: [46, 0.6, 7.6], yaw: Math.PI / 2 }, { p: [34, 0.6, -77.4], yaw: Math.PI / 2 }, { p: [-122.6, 3, -109.5], yaw: 2.5 }],
  traffic: [
    // Gegenverkehr auf der Hauptstrasse
    ...([['car0', 34, 8], ['taxi', 92, 8.5], ['car1', 150, 8], ['bus', 215, 6.5], ['car3', 268, 8.5], ['car0', 322, 8]] as const).map(([asset, start, speed]) => ({ path: [{ road: 'west', rev: true }, { road: 'nord', rev: true }, { road: 'haupt', rev: true }, { road: 'lade', rev: true }, { road: 'ost' }], speed, asset, start })),
    // Querverkehr an der zweiten Kreuzung: er biegt vor dem Pickup auf die Hauptstrasse ein
    ...([['car2', 24, 7], ['taxi', 150, 7.5]] as const).map(([asset, start, speed]) => ({ path: [{ road: 'quer', rev: true }, { road: 'haupt', rev: true }, { road: 'lade', rev: true }, { road: 'ost' }], speed, asset, start })),
    // Aus dem Parkhaus, sobald die Schranke abgenagt ist: sie stauen sich in der Gasse
    ...([['car1', 14, 66], ['car3', 8, 56], ['car2', 2, 19]] as const).map(([asset, start, s]) => ({ path: [{ road: 'ausfahrt' }, { road: 'lade', off: -2.6 }, { road: 'gasse', off: 1.35 }, { road: 'quer' }], speed: 4.6, asset, start, needs: 'schranke', hold: { road: 'gasse', s } })),
  ],
  roadblocks, tunnels: ['ost', 'quer', 'west', 'heimweg'],
  routeNames: { A: 'Parkhausrampen', B: 'Fallrohr' },
  soil: (x, z) => 1 - smooth(9, 14, Math.hypot(x + 68, z + 102)),
  pave: (x, z) => inner(x, z) * (1 - Math.max(park(x, z), hang(x, z))),
};
