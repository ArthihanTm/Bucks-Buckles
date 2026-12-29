import { UPGRADES } from '../config';
import { newCareer, type Career } from '../sim/career';
import type { Save } from '../sim/world';
import type { Binds } from '../input/controls';
export interface Options { master: number; sfx: number; voice: number; sens: number; invert: boolean; calm: boolean; assist: boolean; quality: 'auto' | '0' | '1' | '2'; big: boolean; binds: Binds; name: string; temper: number; room: string; crewId: string; token: string }
const defaults = (): Options => ({ master: 0.8, sfx: 0.9, voice: 0.9, sens: 1, invert: false, calm: matchMedia('(prefers-reduced-motion: reduce)').matches, assist: false, quality: 'auto', big: false, binds: {}, name: '', temper: 0, room: '', crewId: '', token: '' });
const read = <T>(k: string): T | null => { try { return JSON.parse(localStorage.getItem(k) ?? 'null') as T; } catch { return null; } };
const write = (k: string, v: unknown) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } };
/** Solo-Stand. Kasse und laufender Überfall liegen in einem Eintrag, damit eine Auszahlung nie halb gespeichert ist. */
export class Store {
  opt: Options; career: Career; run: Save | null = null; ok = true;
  constructor(readonly persist = true) {
    this.opt = { ...defaults(), ...(persist ? read<Options>('bb.optionen') : null) }; const s = persist ? read<{ career: Career; run: Save | null }>('bb.solo') : null; this.career = s?.career?.v === 1 ? { ...newCareer('solo'), ...s.career, upgrades: (s.career.upgrades ?? []).filter((u) => u in UPGRADES) } : newCareer('solo'); this.run = s?.run ?? null;
  }
  options() { if (this.persist) write('bb.optionen', this.opt); }
  save(run: Save | null) { this.run = run; if (this.persist) this.ok = write('bb.solo', { career: this.career, run }); }
  reset() { this.career = newCareer('solo'); this.save(null); }
}
