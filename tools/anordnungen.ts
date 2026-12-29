// Prüft für viele Startwerte, ob beide Goldwege nach dem Bau funktionieren. npx tsx tools/anordnungen.ts <karte> <von> <bis>
import { initPhysics } from '../src/sim/phys'; import { World } from '../src/sim/world'; import type { UpgradeId } from '../src/config';
const map = (process.argv[2] ?? 'downtown') as 'downtown', from = +(process.argv[3] ?? 1), to = +(process.argv[4] ?? 4), up = (process.argv[5]?.split(',') ?? []) as UpgradeId[]; await initPhysics(); let bad = 0;
for (let seed = from; seed <= to; seed++) for (const route of ['A', 'B'] as const) {
  const w = new World({ map, seed, upgrades: up, vehicle: up.includes('van') ? 'van' : 'pickup', run: 't' }); w.addPlayer('a'); for (let i = 0; i < 20; i++) w.step(); w.route = route; const need: string[] = []; let cost = 0;
  for (const p of w.pieces) { const s = p.def.slot; if (s && s.route === route && s.needed && p.state !== 'built') { need.push(p.def.id); cost += p.cost; p.state = 'built'; p.sync(w.w); } } const src = w.boards + w.map.sources.reduce((a, s) => a + s.boards, 0);
  const p0 = w.players[0]; w.toss(p0); let t = 0; while (w.coinState !== 'hit' && w.coinState !== 'miss' && t < 20) { w.step(); t += 1 / 60; } const at = w.coin?.p ?? null, coin = `${w.coinState} ${t.toFixed(1)} s`; void at; let end: number[] = []; if (w.coinState !== 'hit') { w.toss(p0); for (let i = 0; i < 60 * 14 && w.coin; i++) { end = [...(w.view().coin ?? end)]; w.step(); } }
  w.openVault('main'); let max = 0; for (let i = 0; i < 60 * 30 && w.phase === 'flow'; i++) { w.step(); max = Math.max(max, w.groups.length); } const ok = coin.startsWith('hit') && w.led.aboard > w.led.released * 0.8 && cost <= src; if (!ok) bad++;
  console.log(`${ok ? '   ' : '!! '}${map} ${seed}${route} Münze ${coin} Gold ${w.led.aboard} von ${w.led.released} (${w.phase}) Bretter ${cost} von ${src} ${need.join(',')} ${end.map((x) => x.toFixed(1)).join(' ')}`); w.dispose();
}
console.log(bad ? `${bad} Anordnungen auffällig` : 'alle gut');
