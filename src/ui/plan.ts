import { MAPS } from '../sim/maps';
import type { MapId, UpgradeId } from '../config';
import { findPath } from '../sim/maps/roads';

/** Randnotizen der Crew: Ort auf der Karte in Metern, Text, Ausrichtung */
const NOTES: Record<string, [number, number, string, string][]> = {
  smalltown: [[76, 38, 'Mais. Sieht weich aus.', 'middle'], [-60, 6, 'Landstrasse', 'middle']],
  downtown: [[-34, -52, 'Baustelle. Unsere.', 'middle'], [40, -42, 'Hauptstrasse', 'middle']],
};
const done = new Map<string, string>();
/** Fluchtplan als Zeichnung, erzeugt aus denselben Strassen, Häusern und Bäumen, durch die man nachher fährt */
export function plan(id: MapId, ups: readonly UpgradeId[]): string {
  const key = `${id}|${ups.includes('mill')}`, was = done.get(key); if (was) return was;
  const m = MAPS[id], n = (x: number) => x.toFixed(1), open = m.roads.filter((r) => !r.needs || ups.includes(r.needs as UpgradeId)), all = m.roads.filter((r) => r.id !== 'heimweg').flatMap((r) => r.samples.map((s) => s.p));
  let x0 = Math.min(...all.map((p) => p[0])) - 24, x1 = Math.max(...all.map((p) => p[0])) + 24, z0 = Math.min(...all.map((p) => p[2])) - 22, z1 = Math.max(...all.map((p) => p[2])) + 22;
  const want = 1.42, w = x1 - x0, h = z1 - z0; if (w / h < want) { const d = (h * want - w) / 2; x0 -= d; x1 += d; } else { const d = (w / want - h) / 2; z0 -= d; z1 += d; } const W = x1 - x0, H = z1 - z0, inside = (p: readonly number[]) => p[0] > x0 + 6 && p[0] < x1 - 6 && p[2] > z0 + 6 && p[2] < z1 - 6;
  const line = (r: (typeof m.roads)[number], rev = false) => { const s = r.samples.filter((_, i, a) => i % 5 === 0 || i === a.length - 1).map((q) => `${n(q.p[0])} ${n(q.p[2])}`); return 'M' + (rev ? s.reverse() : s).join('L'); };
  let trees = '', houses = '', corn = '', k = 0;
  for (const o of m.obstacles) {
    if (!inside(o.p)) continue; const [x, , z] = o.p;
    if (o.kind === 'tree') { if (k++ % 2) continue; trees += `M${n(x - 3)} ${n(z + 2.6)}L${n(x)} ${n(z - 3.6)}L${n(x + 3)} ${n(z + 2.6)}Z`; }
    else if (o.kind === 'corn') corn += `M${n(x)} ${n(z + 1.6)}v-3.4`;
    else if (o.kind === 'house' || o.kind === 'mill' || o.kind === 'bank' || o.kind === 'silo') { const c = Math.cos(o.yaw ?? 0), s = Math.sin(o.yaw ?? 0), q = [[-1, -1], [1, -1], [1, 1], [-1, 1]].map(([a, b]) => { const u = a * Math.max(2.4, o.s[0]), v = b * Math.max(2.4, o.s[2] || o.s[0]); return `${n(x + u * c + v * s)} ${n(z - u * s + v * c)}`; }); houses += `M${q.join('L')}Z`; }
  }
  const way = findPath(open, m.startNode, m.goalNode, () => true) ?? [], route = way.map((e) => line(e.road, e.rev)).join(''), a = way[0]?.road.samples[0].p ?? [0, 0, 0], last = way[way.length - 1], z = last ? last.road.samples[last.rev ? 0 : last.road.samples.length - 1].p : [0, 0, 0];
  const text = (x: number, y: number, t: string, an = 'middle', f = '') => `<text x="${n(x)}" y="${n(y)}" text-anchor="${an}"${f}>${t}</text>`;
  const svg = `<svg viewBox="${n(x0)} ${n(z0)} ${n(W)} ${n(H)}" aria-hidden="true"><g fill="none" stroke-linecap="round" stroke-linejoin="round">
<path d="${houses}" fill="#d9b9a0" stroke="#8a6a5c" stroke-width="1.2"/><path d="${trees}" fill="#a9b98c" stroke="#74845f" stroke-width=".9"/><path d="${corn}" stroke="#c39a2b" stroke-width="1.7"/>
${open.map((r) => `<path d="${line(r)}" stroke="#3b2a2c" stroke-width="8.500"/>`).join('')}${open.map((r) => `<path d="${line(r)}" stroke="${r.surface === 'wood' ? '#c79a7c' : r.surface === 'corn' || r.surface === 'dirt' ? '#e3c3a4' : '#fffaf0'}" stroke-width="5.400"/>`).join('')}
<path d="${route}" stroke="#d3341f" stroke-width="3" stroke-dasharray="7 4.500"/>
<circle cx="${n(a[0])}" cy="${n(a[2])}" r="9" fill="#ffb61a" stroke="#3b2a2c" stroke-width="2.200"/><path d="M${n(a[0] - 1.9)} ${n(a[2] - 3.4)}v6.800m3.800 -6.800v6.800" stroke="#8a5200" stroke-width="2.200"/>
<path d="M${n(z[0] - 8)} ${n(z[2] - 8)}l16 16m0 -16l-16 16" stroke="#fffaf0" stroke-width="9"/><path d="M${n(z[0] - 8)} ${n(z[2] - 7.5)}q7 6 16 15m.500 -15.500q-9 7 -16.500 16" stroke="#d3341f" stroke-width="4.800"/></g>
<g fill="#3b2a2c" stroke="#f1e2c4" stroke-width="4" paint-order="stroke" stroke-linejoin="round" font-size="11" font-weight="700">${text(a[0], a[2] + 22, 'Bank')}${text(z[0], z[2] + (z[2] > (z0 + z1) / 2 ? -14 : 23), 'Versteck')}${(NOTES[id] ?? []).map(([x, y, t, an]) => text(x, y, t, an, ' font-weight="500" font-size="9.500"')).join('')}</g></svg>`;
  done.set(key, svg); return svg;
}
