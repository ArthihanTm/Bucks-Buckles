import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { build, run, drive, fmt, BOARDS_A, BOARDS_B } from '../tests/bot';
await initPhysics();
const route = (process.argv[2] ?? 'A') as 'A' | 'B', full = process.argv[3] !== 'open', vmax = Number(process.argv[4] ?? 14), bonus = process.argv[5] === 'bonus', map = (process.argv[6] ?? 'smalltown') as 'smalltown';
const mk = () => { const w = new World({ map, seed: 1, upgrades: [], vehicle: 'pickup', run: 'r' }); w.addPlayer('a'); w.route = route; return w; };
const need = (w: World) => w.map.pieces.filter((p) => p.slot && (p.slot.needed || process.env.ALL) && p.slot.route === route).map((p) => p.id);
{ const w = mk(); console.log('mouth truck', fmt(w.truck.pos)); run(w, 1); console.log('truck settled', fmt(w.truck.pos), 'comp', w.truck.wheels.map((x) => x.comp.toFixed(2)).join());
  if (full) { w.boards = 20; build(w, need(w)); }
  w.toss(w.players[0]); let t = 0; const path: string[] = []; while (t < 16 && (w.coinState === 'air' || w.coinState === 'roll')) { run(w, 0.25); t += 0.25; const c = w.view().coin; if (c && w.coinState === 'roll') path.push(fmt(c)); }
  console.log('coin', w.coinState, t, path.slice(-24).join(' | ')); console.log(w.takeEvents().map((e) => e.k).join(' ')); }
const w = mk(); run(w, 0.5); w.boards = 20; if (full) build(w, need(w));
const t0 = performance.now(); w.openVault('main'); let mx = 0, steps = 0;
for (let s = 0; s < 22 && w.phase === 'flow'; s++) { run(w, 1); steps += 60; mx = Math.max(mx, w.groups.length); if (s % 3 === 0) console.log(s, 'flow', w.led.b.flow, 'loose', w.led.b.loose, 'n', w.groups.length, 'y>', w.groups.filter((g) => g.body.linvel().x ** 2 + g.body.linvel().z ** 2 < 0.1).length); }
console.log('phase', w.phase, 'loose', w.led.b.loose, 'lost', w.led.b.lost, 'max groups', mx, 'ms/step', ((performance.now() - t0) / steps).toFixed(2));
if (w.phase === 'flow') run(w, 2);
if (bonus && w.phase === 'decide') { w.command('a', { t: 'bonus' }); run(w, 18); console.log('nach bonus', w.phase, w.led.aboard, w.led.b.lost); } else w.command('a', { t: 'flee' });
if (process.argv[7]) w.command('a', { t: 'mark', road: process.argv[7] } as never); let t = 0; const log: string[] = [];
while (t < 200 && w.phase !== 'end') { if (w.phase === 'drive') drive(w, vmax); run(w, 1 / 60); t += 1 / 60; for (const e of w.takeEvents()) if (!['load', 'creak'].includes(e.k)) log.push(`${t.toFixed(1)} ${e.k} ${e.s ?? ''} ${e.v ?? ''} @${fmt(w.truck.pos)} ${(w.truck.speed * 3.6).toFixed(0)}km/h`); if (Math.round(t * 60) % 600 === 0) log.push(`${t.toFixed(0)}s @${fmt(w.truck.pos)} ${(w.truck.speed * 3.6).toFixed(0)}km/h nav ${w.navigate(w.truck.pos, w.truck.yaw)?.road} pol ${w.chasers.map((c) => c.car ? fmt(c.car.pos) : '-').join(' ')}`); }
console.log(log.slice(0, 70).join('\n')); console.log(JSON.stringify(w.result), w.led.b); w.led.check();
