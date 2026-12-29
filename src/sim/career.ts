import { UPGRADES, type MapId, type UpgradeId, type VehicleId } from '../config';
import type { Result } from './types';

export interface MapRecord { best: number; clean: number; runs: number; wins: number; fastest: number }
/** Dauerhafter Stand einer Crew. Jede Buchung trägt eine Kennung und wirkt genau einmal. */
export interface Career {
  v: 1; id: string; balance: number; earned: number; upgrades: UpgradeId[]; vehicle: VehicleId; runs: number; booked: string[]; last: Result | null;
  records: Partial<Record<MapId, MapRecord>>; smallest: number; statue: boolean; seen: string[];
}
export const newCareer = (id: string): Career => ({ v: 1, id, balance: 0, earned: 0, upgrades: [], vehicle: 'pickup', runs: 0, booked: [], last: null, records: {}, smallest: 0, statue: false, seen: [] });
export const workshopOpen = (c: Career) => c.earned > 0;
export const downtownOpen = (c: Career) => c.upgrades.includes('mill');
export const nextSeed = (c: Career) => c.runs + 1;

export function book(c: Career, r: Result): boolean {
  const key = `lohn:${r.run}`; if (c.booked.includes(key)) return false;
  c.booked = [...c.booked.slice(-199), key]; c.runs++; c.last = r;
  const m = (c.records[r.map] ??= { best: 0, clean: 0, runs: 0, wins: 0, fastest: 0 }); m.runs++;
  if (r.kind === 'paid') {
    c.balance += r.paid; c.earned += r.paid; m.wins++; m.best = Math.max(m.best, r.paid); if (r.clean) m.clean = Math.max(m.clean, r.paid);
    m.fastest = m.fastest ? Math.min(m.fastest, r.seconds) : r.seconds; c.smallest = c.smallest ? Math.min(c.smallest, r.paid) : r.paid; if (r.map === 'downtown') c.statue = true;
  }
  return true;
}
export type BuyResult = 'ok' | 'schon gekauft' | 'zu wenig Geld' | 'Werkstatt geschlossen';
export function buy(c: Career, id: UpgradeId): BuyResult {
  if (c.upgrades.includes(id)) return 'schon gekauft';
  if (!workshopOpen(c)) return 'Werkstatt geschlossen';
  if (c.balance < UPGRADES[id].price) return 'zu wenig Geld';
  c.balance -= UPGRADES[id].price; c.upgrades = [...c.upgrades, id]; c.booked = [...c.booked.slice(-199), `kauf:${id}`];
  return 'ok';
}
