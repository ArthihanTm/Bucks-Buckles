import { existsSync, mkdirSync, readFileSync, renameSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { UPGRADES } from '../src/config';
import { CODE } from '../src/net/protocol';
import { newCareer } from '../src/sim/career';
import type { Disk, Saved } from './room';

/** Eine Datei je Crew. Erst vollständig daneben schreiben, dann umbenennen: Es gibt nie einen halben Stand. */
export class Files implements Disk {
  constructor(readonly dir: string) { mkdirSync(dir, { recursive: true }); }
  private path(code: string) { if (!CODE.test(code)) throw new Error('ungültiger Raumcode'); return join(this.dir, `${code}.json`); }
  has(code: string) { return existsSync(this.path(code)); }
  read(code: string): Saved | null {
    if (!this.has(code)) return null;
    try { const s = JSON.parse(readFileSync(this.path(code), 'utf8')) as Saved; if (s?.v !== 1 || s.career?.v !== 1) return null; const base = newCareer(`crew-${code}`); return { ...s, career: { ...base, ...s.career, upgrades: s.career.upgrades.filter((u) => Object.hasOwn(UPGRADES, u)) } }; }
    catch (e) { console.warn(`Crew ${code}: Spielstand nicht lesbar.`, (e as Error).message); return null; }
  }
  write(s: Saved) { const p = this.path(s.code); try { writeFileSync(`${p}.neu`, JSON.stringify(s)); renameSync(`${p}.neu`, p); } catch (e) { console.error(`Crew ${s.code}: Speichern fehlgeschlagen.`, (e as Error).message); } }
}
