// Was bringt Mitfahren? Dieselbe zügige Fahrt mit voller Ladung, einmal mit untätigem, einmal mit helfendem Biber daneben. npx tsx tools/mitfahren.ts [tempo]
// Hilfe heisst hier: Sauger halten und sich vor Kurven nach aussen stützen, alle 0,8 s neu. Der Fahrer ist beide Male derselbe Autopilot.
import { initPhysics } from '../src/sim/phys'; import { World } from '../src/sim/world'; import { drive, run } from '../tests/bot';
await initPhysics(); const vmax = +(process.argv[2] ?? 17); let sum = [0, 0], n = 0; console.log('Karte      Anordnung  untätig $   mit Hilfe $   gerettet $   abgestützt');
for (const map of ['smalltown', 'downtown'] as const) for (const seed of [1, 2, 3, 4]) {
  const paid: number[] = []; let braced = 0, back = 0;
  for (const help of [false, true]) {
    const w = new World({ map, seed, upgrades: map === 'downtown' ? ['buckle2', 'mill'] : [], vehicle: 'pickup', run: 'm' }); w.addPlayer('a'); w.addPlayer('b'); run(w, 0.3); w.led.release(30000); w.led.move('flow', 'loose', 30000); w.phase = 'decide'; w.command('a', { t: 'vote', what: 'driver', who: 'a' }); w.command('b', { t: 'vote', what: 'driver', who: 'a' }); w.command('a', { t: 'flee' }); w.command('b', { t: 'flee' }); let t = 0, tick = 0;
    while (w.phase !== 'end' && t < 220) { if (w.phase === 'drive') { const s = w.driver || 'a', o = s === 'a' ? 'b' : 'a'; drive(w, vmax, s); if (help) { const i = w.player(o)!.input, k = w.player(s)!.input.steer; i.suck = true; tick = (tick + 1) % 48; i.brace = tick < 2 || Math.abs(k) < 0.12 ? 0 : k > 0 ? -1 : 1; } } w.step(); t += 1 / 60; for (const e of w.takeEvents()) if (e.k === 'braced' && help) braced++; }
    w.led.check(); paid.push(w.result?.paid ?? 0); if (help) back = w.result?.back ?? 0;
  }
  sum = [sum[0] + paid[0], sum[1] + paid[1]]; n++; console.log(map.padEnd(10), String(seed).padStart(9), String(paid[0]).padStart(10), String(paid[1]).padStart(13), String(back).padStart(12), String(braced).padStart(12));
}
console.log('Mittel', Math.round(sum[0] / n), '$ gegen', Math.round(sum[1] / n), '$');
