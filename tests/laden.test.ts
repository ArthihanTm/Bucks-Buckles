import { beforeAll, describe, expect, it } from 'vitest';
import type { UpgradeId } from '../src/config';
import { initPhysics } from '../src/sim/phys';
import { World } from '../src/sim/world';

beforeAll(() => initPhysics());

describe('Laden mit jedem Aufbau', () => {
  for (const map of ['smalltown', 'downtown'] as const) for (const up of [['sideboards'], ['van']] as UpgradeId[][]) it(`${map} mit ${up[0]}: Münze und Gold landen auf beiden Wegen auf der Ladefläche`, () => {
    for (const route of ['A', 'B'] as const) {
      const w = new World({ map, seed: 1, upgrades: up, vehicle: up[0] === 'van' ? 'van' : 'pickup', run: 'lade' }); w.addPlayer('a'); for (let i = 0; i < 10; i++) w.step(); w.route = route;
      for (const p of w.pieces) if (p.def.slot?.route === route && p.def.slot.needed) { p.state = 'built'; p.sync(w.w); }
      w.toss(w.players[0]); for (let i = 0; i < 60 * 14 && w.coinHits === 0; i++) w.step(); expect(w.coinHits, `${route} Münze`).toBe(1);
      w.openVault('main'); for (let i = 0; i < 60 * 30 && w.phase !== 'decide'; i++) w.step(); expect(w.led.aboard, `${route} Gold`).toBeGreaterThan(w.led.released * 0.78); w.dispose();
    }
  }, 30000);
});
