import RAPIER from '@dimforge/rapier3d-compat';
export { RAPIER };
let ready: Promise<void> | null = null;
export const initPhysics = () => (ready ??= RAPIER.init());

/** Kollisionsgruppen. Obere 16 Bit: Mitgliedschaft, untere: womit kollidiert wird. */
export const G = { ground: 1, solid: 2, chute: 4, gold: 8, vehicle: 16, player: 32, npc: 64, bed: 128, shovel: 256, trench: 512 };
const g = (m: number, f: number) => ((m << 16) | f) >>> 0;
export const GROUPS = {
  ground: g(G.ground, 0xffff),
  solid: g(G.solid, G.gold | G.vehicle | G.player | G.npc | G.shovel),
  chute: g(G.chute, G.gold | G.player | G.shovel),
  trench: g(G.trench, G.gold | G.shovel),
  gold: g(G.gold, G.ground | G.solid | G.chute | G.trench | G.gold | G.bed | G.vehicle),
  vehicle: g(G.vehicle, G.ground | G.solid | G.npc | G.player | G.gold),
  axle: g(G.vehicle, G.solid), axleNpc: g(G.npc, G.solid),
  bed: g(G.bed, G.gold | G.shovel),
  npc: g(G.npc, G.ground | G.solid | G.vehicle | G.npc | G.player),
  shovel: g(G.shovel, G.ground | G.solid | G.chute | G.trench | G.bed),
  rayGround: g(0xffff, G.ground),
  rayBuild: g(0xffff, G.ground | G.chute | G.trench | G.solid),
  raySight: g(0xffff, G.solid | G.ground),
  player: g(G.player, G.ground | G.solid | G.chute | G.vehicle | G.npc),
};
