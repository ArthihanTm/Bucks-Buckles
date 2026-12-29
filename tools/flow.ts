// Verteilung des Goldes über die Rinnenstücke, für die Suche nach Engstellen
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { build, run, fmt } from '../tests/bot';
await initPhysics();
const route = (process.argv[2] ?? 'A') as 'A' | 'B', map = (process.argv[3] ?? 'smalltown') as 'smalltown', veh = (process.argv[4] ?? 'pickup') as 'pickup';
const w = new World({ map, seed: 1, upgrades: [], vehicle: veh, run: 'r' }); w.addPlayer('a'); w.route = route; w.boards = 30;
build(w, w.map.pieces.filter((p) => p.slot && p.slot.route === route && (p.slot.needed || process.env.ALL)).map((p) => p.id));
run(w, 0.3); w.toss(w.players[0]); let t = 0; const path: string[] = []; while (t < 16 && (w.coinState === 'air' || w.coinState === 'roll')) { run(w, 0.25); t += 0.25; const c = w.view().coin; if (c && w.coinState === 'roll') path.push(fmt(c)); }
console.log('Münze', w.coinState, t, path.slice(-Number(process.env.N ?? 8)).join(' | '));
w.openVault('main'); w.takeEvents();
for (let s = 0; s < 22 && w.phase === 'flow'; s++) {
  run(w, 1); if (s % 4 !== 3) continue; const m = new Map<string, number>(); let off: string[] = [];
  for (const g of w.groups) { const q = g.body.translation(), p = [q.x, q.y, q.z] as [number, number, number]; const h = w.pieces.find((x) => x.def.floor && x.holds(p)); const k = h?.def.id ?? 'daneben'; m.set(k, (m.get(k) ?? 0) + 1); if (!h && off.length < 6) off.push(fmt(p)); }
  console.log(s + 1, 'an Bord', w.led.aboard, [...m].map(([a, b]) => `${a}:${b}`).join(' '), off.join(' | '));
}
if (w.phase === 'flow') run(w, 2);
console.log(w.phase, w.led.aboard, 'verloren', w.led.b.lost, w.takeEvents().filter((e) => e.k !== 'load').map((e) => e.k).join(' '));
if (process.env.LEAK) {
  const v = new World({ map, seed: 1, upgrades: [], vehicle: veh, run: 'r' }); v.addPlayer('a'); v.route = route; v.boards = 30;
  build(v, v.map.pieces.filter((p) => p.slot && p.slot.route === route && (p.slot.needed || process.env.ALL)).map((p) => p.id)); run(v, 0.3); v.openVault('main');
  const last = new Map<number, string>(), out = new Map<number, number>(), hist = new Map<string, number>();
  for (let s = 0; s < 60 * 20; s++) { v.step(); for (const g of v.groups) { const q = g.body.translation(), p = [q.x, q.y, q.z] as [number, number, number]; const h = v.pieces.find((x) => x.def.floor && x.holds(p)); if (h) { last.set(g.id, `${h.def.id}@${p.map((x) => x.toFixed(0))}`); out.set(g.id, 0); } else { const n = (out.get(g.id) ?? 0) + 1; out.set(g.id, n); if (n === 40) { const k = last.get(g.id) ?? '-'; hist.set(k, (hist.get(k) ?? 0) + 1); } } } }
  console.log([...hist].sort((a, b) => b[1] - a[1]).slice(0, 14).map((x) => x.join(' ×')).join('\n'));
}
