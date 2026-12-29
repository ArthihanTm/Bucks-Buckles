// Prüft, ob der Gegenverkehr irgendwo durch Hindernisse, Sperren oder Häuser fährt
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { Traffic } from '../src/sim/npc';
await initPhysics();
for (const map of ['smalltown', 'downtown'] as const) {
  const w = new World({ map, seed: 1, upgrades: [], vehicle: 'pickup', run: 'v' }), seen = new Set<string>();
  w.map.traffic.forEach((d, i) => { const t = new Traffic(w, `t${i}`, i); for (let s = 0; s < t.len; s += 0.5) { const a = t.at(s); for (const o of w.map.obstacles) { if (o.kind === 'gatebar' || o.dynamic) continue; const dx = a.p[0] - o.p[0], dz = a.p[2] - o.p[2], y = o.yaw ?? 0, lx = Math.abs(dx * Math.cos(y) - dz * Math.sin(y)), lz = Math.abs(dx * Math.sin(y) + dz * Math.cos(y)); if (Math.abs(a.p[1] - o.p[1]) < 4 && lx < o.s[0] + 1 && lz < (o.shape === 'cyl' ? o.s[0] : o.s[2]) + 1) { const k = `${map} Wagen ${i + 1} (${d.path.map((p) => p.road).join('>')}) trifft ${o.id}`; if (!seen.has(k)) { seen.add(k); console.log(k, 'bei', s.toFixed(0), 'm', a.p.map((x) => x.toFixed(1)).join()); } } } } });
  if (!seen.size) console.log(map, 'frei');
}
