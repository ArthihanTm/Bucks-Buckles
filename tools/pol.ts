import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';
import { run, drive, fmt } from '../tests/bot';
await initPhysics();
const w = new World({ map: 'smalltown', seed: 1, upgrades: [], vehicle: 'pickup', run: 'r' }); w.addPlayer('a'); run(w, 0.3);
w.led.release(18000); w.led.move('flow', 'loose', 18000); w.phase = 'decide'; w.command('a', { t: 'flee' });
for (let t = 0; t < 40; t += 1 / 60) { drive(w, 14); w.step(); if (Math.round(t * 60) % 45 === 0 && w.chasers[0]?.car) { const c = w.chasers[0].car!, i = w.chasers[0].inp; console.log(t.toFixed(1), fmt(w.truck.pos), 'pol', fmt(c.pos), 'yaw', c.yaw.toFixed(2), 'v', c.speed.toFixed(1), 'in', i.throttle.toFixed(1), i.brake.toFixed(1), i.steer.toFixed(1), 'up', c.up[1].toFixed(2), w.locate(c.pos).road.id, 'gr', c.grounded); } }
