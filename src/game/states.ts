import { mul, yawQ, xyz, type V3 } from '../core/math';
import { onRoad } from '../sim/maps/roads';
import type { World } from '../sim/world';

/** Nachstellbare Prüfzustände, aufrufbar mit ?test=name. Beträge laufen über die normale Buchhaltung. */
export interface TestState { map: 'smalltown' | 'downtown' | 'home'; upgrades?: string[]; vehicle?: 'pickup' | 'van'; about: string; make: (w: World) => void }
const steps = (w: World, s: number) => { for (let i = 0; i < Math.round(s * 60); i++) w.step(); };
export const built = (w: World, ids: string[]) => { for (const id of ids) { const p = w.byId.get(id); if (!p) continue; p.state = 'built'; p.sync(w.w); } };
export const load = (w: World, loose: number, strapped: number) => { w.led.release(loose + strapped); w.led.move('flow', 'loose', loose); w.led.move('flow', 'strapped', strapped); };
/** Fahrzeug auf eine Strasse setzen: Meter s, Tempo in m/s, Querversatz */
export function onto(w: World, road: string, s: number, speed: number, off = 0, rev = false) {
  const r = w.map.roads.find((x) => x.id === road)!, q = onRoad(r, s, off), t: V3 = rev ? mul(q.t, -1) : q.t, yaw = rev ? q.yaw + Math.PI : q.yaw;
  w.truck.place([q.p[0], q.p[1] + 0.06, q.p[2]], yaw); w.truck.body.setLinvel(xyz(mul(t, speed)), true); w.truck.vel = mul(t, speed); w.truck.safe = { p: [q.p[0], q.p[1] + 0.1, q.p[2]], yaw }; void yawQ;
}
const go = (w: World, loose: number, strapped: number, bonus = false) => { load(w, loose, strapped); w.bonusTaken = bonus; w.phase = 'decide'; w.board(); w.led.move('strapped', 'loose', w.led.b.strapped - strapped > 0 ? w.led.b.strapped - strapped : 0); steps(w, 1.9); };
const gnawed = (w: World) => { w.sources.bruestung = 1; w.command(w.players[0].id, { t: 'temper', v: w.players[0].temper }); };
export const STATES: Record<string, TestState> = {
  hof: { map: 'smalltown', about: 'Spielbeginn im Hof', make: () => {} },
  probe: { map: 'smalltown', about: 'Probemünze rollt durch die fertige Rinne', make: (w) => { built(w, ['A1e', 'A2s']); w.toss(w.players[0]); steps(w, 2.3); } },
  fehlwurf: { map: 'smalltown', about: 'Erste Probe trifft die Blechtonne', make: (w) => { w.toss(w.players[0]); steps(w, 1.8); } },
  strom: { map: 'smalltown', about: 'Goldwelle nach sieben Sekunden', make: (w) => { built(w, ['A1e', 'A2s']); w.openVault('main'); steps(w, 8); } },
  leck: { map: 'smalltown', about: 'Offene Aussenkurve, das Geld läuft daneben', make: (w) => { built(w, ['A2s']); w.openVault('main'); steps(w, 6); } },
  bruch: { map: 'smalltown', about: 'Unabgestützte Rinne bricht gleich', make: (w) => { built(w, ['A1e']); w.openVault('main'); steps(w, 5.2); } },
  wahl: { map: 'smalltown', about: 'Entscheidung nach dem ersten Tresor', make: (w) => { built(w, ['A1e', 'A2s']); load(w, 17880, 0); w.phase = 'decide'; } },
  bruecke30: { map: 'smalltown', about: 'Prüfszene 1: 30’000 $ an Bord, 54 km/h, Geländer weg', make: (w) => { gnawed(w); go(w, 24000, 6000, true); onto(w, 'bruecke', 3, 15, 0.4); steps(w, 0.15); } },
  bruecke: { map: 'smalltown', about: 'Brückenanfahrt mit 18’000 $', make: (w) => { gnawed(w); go(w, 12000, 6000); onto(w, 'zufahrt', 6, 12, 0.6); steps(w, 0.1); } },
  landstrasse: { map: 'smalltown', about: 'Landstrasse mit Streife', make: (w) => { go(w, 12000, 6000); onto(w, 'land1', 30, 14, 1); steps(w, 0.1); } },
  mais: { map: 'smalltown', about: 'Umweg durch das Maisfeld', make: (w) => { go(w, 12000, 6000); onto(w, 'mais', 40, 12, 0); steps(w, 0.1); } },
  muehle: { map: 'smalltown', upgrades: ['mill'], about: 'Abkürzung über die Mühlenbrücke', make: (w) => { go(w, 12000, 6000); onto(w, 'muehle1', 12, 11, 0); steps(w, 0.1); } },
  ziel: { map: 'smalltown', about: 'Kurz vor der Einfahrt', make: (w) => { go(w, 11000, 6000); const r = w.map.roads.find((x) => x.id === 'land2')!; onto(w, 'land2', r.length - 40, 12, 1); steps(w, 0.1); } },
  vanhof: { map: 'smalltown', upgrades: ['van'], vehicle: 'van', about: 'Delivery Van mit offener Ladeklappe', make: (w) => { built(w, ['A1e', 'A2s']); } },
  vanstrom: { map: 'downtown', upgrades: ['van'], vehicle: 'van', about: 'Goldwelle in den Delivery Van', make: (w) => { w.route = 'A'; built(w, ['A1e', 'A2b', 'A2s']); w.openVault('main'); steps(w, 14); } },
  vanfahrt: { map: 'smalltown', upgrades: ['van', 'buckle2'], vehicle: 'van', about: 'Delivery Van mit 40’000 $ auf der Landstrasse', make: (w) => { go(w, 28000, 12000, true); onto(w, 'land1', 30, 13, 1); steps(w, 0.1); } },
  wandhof: { map: 'smalltown', upgrades: ['sideboards'], about: 'Höhere Bordwände, Ladeseite unten', make: (w) => { built(w, ['A1e', 'A2s']); load(w, 16000, 0); } },
  strom4: { map: 'smalltown', about: 'Grösster Goldstrom mit vier Bibern', make: (w) => { for (const n of ['Bo', 'Cem', 'Dina']) w.addPlayer(n, n); built(w, ['A1e', 'A2s']); w.openVault('main'); steps(w, 9); } },
  unfall4: { map: 'smalltown', about: 'Vier Biber, 30’000 $, gleich kracht es', make: (w) => { for (const n of ['Bo', 'Cem', 'Dina']) w.addPlayer(n, n); go(w, 24000, 6000, true); onto(w, 'land1', 30, 14, 3.4); steps(w, 0.1); } },
  stadt: { map: 'downtown', about: 'Downtown: Ladeplatz unter der Hochbank', make: () => {} },
  stadtprobe: { map: 'downtown', about: 'Probemünze im Fallrohr', make: (w) => { w.route = 'B'; built(w, ['B0w', 'B2', 'B3']); w.toss(w.players[0]); steps(w, 2.2); } },
  rampen: { map: 'downtown', about: 'Goldwelle über die Parkhausrampen', make: (w) => { w.route = 'A'; built(w, ['A1e', 'A2b', 'A2s']); w.openVault('main'); steps(w, 10); } },
  rohr: { map: 'downtown', about: 'Goldwelle durch den Waschsalon', make: (w) => { w.route = 'B'; built(w, ['B0w', 'B2', 'B3']); w.openVault('main'); steps(w, 8); } },
  gasse: { map: 'downtown', about: 'Enge Gasse mit drehendem Werbeschild', make: (w) => { go(w, 16000, 6000); onto(w, 'gasse', 12, 9, 0.6); steps(w, 0.1); } },
  haupt: { map: 'downtown', about: 'Hauptstrasse mit Gegenverkehr', make: (w) => { go(w, 16000, 6000); onto(w, 'haupt', 34, 12, 2.4); steps(w, 0.1); } },
  baustelle: { map: 'downtown', about: 'Baustelle verengt die eigene Spur', make: (w) => { go(w, 16000, 6000); onto(w, 'nord', 22, 12, 2); steps(w, 0.1); } },
  sperre: { map: 'downtown', about: 'Angekündigte Strassensperre nach dem Bonus', make: (w) => { go(w, 23000, 6000, true); onto(w, 'ring', 60, 12, 1.5); steps(w, 0.1); } },
  stadtziel: { map: 'downtown', about: 'Kurz vor der Einfahrt', make: (w) => { go(w, 15000, 6000); const r = w.map.roads.find((x) => x.id === 'ring')!; onto(w, 'ring', r.length - 40, 12, 1); steps(w, 0.1); } },
};
