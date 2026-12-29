// Legt einen Crew-Stand mit laufendem Überfall an, damit Koop-Prüfungen nicht jedes Mal vorne beginnen.
// npx tsx tools/pruefung/crew.ts <prüfzustand> <raumcode> [datenordner]
import { Files } from '../../server/disk';
import { STATES } from '../../src/game/states';
import { newCareer } from '../../src/sim/career';
import { initPhysics } from '../../src/sim/phys';
import { World } from '../../src/sim/world';
const [name = 'ziel', code = 'TESTA', dir = 'server-data'] = process.argv.slice(2), S = STATES[name]; if (!S) throw new Error(`Unbekannt: ${name}. Möglich: ${Object.keys(STATES).join(', ')}`);
await initPhysics(); const w = new World({ map: S.map, seed: 1, upgrades: (S.upgrades ?? []) as never, vehicle: S.vehicle ?? 'pickup', run: `${code}-pruefung` }); w.addPlayer('x'); S.make(w); const run = w.save(); run.players = []; run.driver = '';
new Files(dir).write({ v: 1, code, career: newCareer(`crew-${code}`), run, members: [], next: 1 }); console.log(`Crew ${code} steht bei «${S.about}»`);
