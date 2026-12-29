import type { UpgradeId, VehicleId, MapId } from '../config';
import type { Career } from '../sim/career';
import { idle, type Cmd, type Ev, type Input, type Result, type View } from '../sim/types';

/** Bei Änderungen am Format hochzählen: alte Browserfenster bekommen dann einen klaren Hinweis statt Unsinn */
export const PROTO = 1, SNAP_HZ = 30, SEATS = 4;
/** ohne verwechselbare Zeichen, der Code wird vorgelesen */
export const LETTERS = 'ABCDEFGHJKMNPQRSTUVWXYZ23456789', CODE = /^[A-HJKMNP-Z2-9]{5}$/;

export type Lead = { a: 'heist'; map: MapId } | { a: 'home' } | { a: 'buy'; id: UpgradeId } | { a: 'vehicle'; id: VehicleId } | { a: 'trial'; id: UpgradeId } | { a: 'reset' };
export type Up =
  | { t: 'hi'; v: number; code: string | null; name: string; temper: number; key: string; again: boolean }
  | { t: 'in'; i: Input } | { t: 'do'; n: number; c: Cmd } | { t: 'lead'; n: number; run: string; a: Lead } | { t: 'ping'; n: number };
export type Down =
  | { t: 'da'; code: string; me: string; key: string }
  | { t: 'raum'; leader: string; career: Career; settle: Result | null }
  | { t: 'voll'; v: View } | { t: 's'; d: Partial<View>; e: Ev[] } | { t: 'pong'; n: number } | { t: 'sag'; text: string } | { t: 'nein'; why: string };

const num = (x: unknown, lo: number, hi: number) => (typeof x === 'number' && Number.isFinite(x) ? Math.min(hi, Math.max(lo, x)) : 0);
/** Eingaben von aussen sind Vorschläge: Bereich begrenzen, Unbekanntes verwerfen */
export function cleanInput(x: unknown): Input {
  const o = (x && typeof x === 'object' ? x : {}) as Record<string, unknown>, r = idle() as unknown as Record<string, number | boolean>;
  for (const k of Object.keys(r)) r[k] = typeof r[k] === 'boolean' ? o[k] === true : k === 'yaw' ? num(o[k], -1e4, 1e4) : k === 'pitch' ? num(o[k], -2, 2) : k === 'gas' || k === 'brake' ? num(o[k], 0, 1) : num(o[k], -1, 1);
  return r as unknown as Input;
}
const PLAIN = new Set(['interact', 'toss', 'rotate', 'undo', 'flee', 'bonus', 'upright', 'leave']);
export function cleanCmd(x: unknown): Cmd | null {
  if (!x || typeof x !== 'object') return null; const o = x as Record<string, unknown>, t = o.t as string, id = (v: unknown) => typeof v === 'string' && v.length <= 24;
  if (PLAIN.has(t)) return { t } as Cmd; if (t === 'tool') return { t, d: num(o.d, -1, 1) < 0 ? -1 : 1 }; if (t === 'temper') return { t, v: Math.round(num(o.v, 0, 3)) };
  if (t === 'mark') return o.road === null || id(o.road) ? { t, road: o.road as string | null } : null;
  if (t === 'vote') return (o.what === 'driver' || o.what === 'swap') && id(o.who) ? { t, what: o.what, who: o.who as string } : null; return null;
}
export const cleanName = (x: unknown) => (typeof x === 'string' ? x.replace(/[\p{C}<>&"'`]/gu, '').replace(/\s+/g, ' ').trim().slice(0, 14) : '') || 'Biber';
/** Nur geänderte Felder schicken. `last` hält den zuletzt gesendeten Stand je Feld. */
export function diff(v: View, last: Map<string, string>): Partial<View> {
  const d: Record<string, unknown> = {}; for (const [k, x] of Object.entries(v)) { const s = JSON.stringify(x) ?? 'null'; if (last.get(k) !== s) { last.set(k, s); d[k] = x; } } return d as Partial<View>;
}
