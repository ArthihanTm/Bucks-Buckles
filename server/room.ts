import { createHash, randomBytes } from 'node:crypto';
import { DT, UPGRADES, type MapId, type UpgradeId } from '../src/config';
import { CODE, LETTERS, SEATS, SNAP_HZ, cleanCmd, cleanInput, cleanName, diff, type Down, type Lead } from '../src/net/protocol';
import { book, buy, downtownOpen, newCareer, nextSeed, type Career } from '../src/sim/career';
import { MAPS } from '../src/sim/maps';
import { idle, type Ev, type Result } from '../src/sim/types';
import { World, type Save } from '../src/sim/world';

export interface Conn { send(s: string): void; close(): void; load(): number }
export interface Member { id: string; hash: string; name: string; temper: number }
export interface Saved { v: 1; code: string; career: Career; run: Save | null; members: Member[]; next: number }
export interface Disk { read(code: string): Saved | null; write(s: Saved): void; has(code: string): boolean }
const hash = (k: string) => createHash('sha256').update(k).digest('hex').slice(0, 32);
export const newCode = () => [...randomBytes(5)].map((b) => LETTERS[b % LETTERS.length]).join('');

/** Ein privater Raum. Hier läuft die einzige gültige Simulation, Clients schicken nur Eingaben und Wünsche. */
export class Room {
  world!: World; career: Career; members: Member[]; next: number; conns = new Map<string, Conn>(); leader = ''; settle: Result | null = null;
  private last = new Map<string, string>(); private events: Ev[] = []; private acc = 0; private snap = 0; private heard = new Map<string, number>(); private done = new Map<string, number>(); private saveT = 0; private homeT = -1; private phase = ''; empty = 0; now = 0; steps = 0;

  constructor(readonly code: string, readonly disk: Disk, s: Saved | null = null) {
    this.career = s?.career ?? newCareer(`crew-${code}`); this.members = s?.members ?? []; this.next = s?.next ?? 1;
    if (s?.run) { try { this.use(World.load(s.run)); for (const p of [...this.world.players]) this.world.setOn(p.id, false); } catch (e) { console.warn(`Raum ${code}: laufender Überfall nicht lesbar, neuer Start.`, (e as Error).message); this.start(this.career.earned > 0 ? 'home' : 'smalltown'); } } else this.start(this.career.earned > 0 ? 'home' : 'smalltown');
  }
  private use(w: World) { if (this.world) this.world.dispose(); this.world = w; this.phase = w.phase; this.last.clear(); this.events = []; this.acc = 0; this.homeT = -1; }
  /** Neue Runde. Wer gerade fehlt, bleibt als Mitglied vermerkt, belegt aber keinen Platz mehr. */
  start(map: MapId, trial: UpgradeId | null = null) {
    const c = this.career, up = trial && !c.upgrades.includes(trial) ? [...c.upgrades, trial] : [...c.upgrades], vehicle = trial === 'van' ? 'van' : c.vehicle;
    this.use(new World({ map, seed: nextSeed(c), upgrades: up, vehicle, run: `${this.code}-${c.runs + 1}-${Date.now().toString(36)}-${randomBytes(2).toString('hex')}`, ...(map === 'home' ? { balance: c.balance } : {}) }));
    for (const m of this.members) if (this.conns.has(m.id)) this.world.addPlayer(m.id, m.name, m.temper); if (trial && this.leader) this.world.lapStart(this.leader); this.trial = !!trial; if (map !== 'home') this.settle = null;
    this.room(); this.full(); if (this.conns.size) this.save();
  }
  private trial = false;

  // ---------------------------------------------------------------- Verbindungen
  /** Gibt einen Grund zurück, wenn der Beitritt nicht geht. */
  join(conn: Conn, q: { name: unknown; temper: unknown; key: unknown; again: boolean }): { id: string; key: string } | string {
    let key = typeof q.key === 'string' && q.key.length >= 16 && q.key.length <= 80 ? q.key : ''; let m = key ? this.members.find((x) => x.hash === hash(key)) : undefined;
    // Dasselbe Gerät in einem zweiten Fenster: eigener Biber, ausser das alte Fenster meldet sich zurück
    if (m && this.conns.has(m.id)) { if (q.again) { const old = this.conns.get(m.id)!; this.conns.delete(m.id); old.close(); } else { m = undefined; key = ''; } }
    if (!m) {
      const w = this.world; if (w.players.length >= SEATS) { const gone = w.players.find((p) => !p.on); if (gone && w.phase !== 'drive' && w.phase !== 'board') w.forget(gone.id); }
      if (w.players.length >= SEATS) return this.conns.size >= SEATS ? 'Der Raum ist voll. Vier Biber, mehr passt nicht auf den Pickup.' : 'Ein Platz ist für jemanden reserviert, der gerade die Verbindung verloren hat. Nach der Fahrt geht es wieder.';
      key = randomBytes(18).toString('base64url'); m = { id: `b${this.next++}`, hash: hash(key), name: cleanName(q.name), temper: this.free(q.temper) }; this.members = [...this.members.slice(-11), m];
    } else { m.name = cleanName(q.name); }
    this.conns.set(m.id, conn); this.done.delete(m.id); this.heard.set(m.id, this.now); this.empty = 0; this.leader = this.first();
    const back = this.world.player(m.id); if (back) { back.name = m.name; this.world.setOn(m.id, true); } else this.world.addPlayer(m.id, m.name, m.temper);
    this.to(conn, { t: 'da', code: this.code, me: m.id, key }); this.room(); this.full(); this.say(`${m.name} ist ${back ? 'wieder ' : ''}dabei`, m.id); this.save(); return { id: m.id, key };
  }
  /** Wunschfarbe, falls noch frei: vier Biber sollen sich unterscheiden */
  private free(t: unknown) { const used = this.world.players.map((p) => p.temper), w = typeof t === 'number' && t >= 0 && t <= 3 ? Math.round(t) : 0; return used.includes(w) ? ([0, 1, 2, 3].find((x) => !used.includes(x)) ?? w) : w; }
  leave(id: string, conn: Conn) {
    if (this.conns.get(id) !== conn) return; this.conns.delete(id); this.world.setOn(id, false); const m = this.members.find((x) => x.id === id);
    this.leader = this.first(); this.room(); if (m) this.say(`${m.name} ist weg. Der Platz bleibt reserviert.`, id); this.save();
  }
  /** Die Leitung hat, wer von den Anwesenden am längsten zur Crew gehört */
  private first() { return this.members.find((m) => this.conns.has(m.id))?.id ?? ''; }
  private to(c: Conn, m: Down) { c.send(JSON.stringify(m)); }
  private all(m: Down, except = '') { const s = JSON.stringify(m); for (const [id, c] of this.conns) if (id !== except) c.send(s); }
  private say(text: string, except = '') { this.all({ t: 'sag', text }, except); }
  private room() { this.all({ t: 'raum', leader: this.leader, career: this.career, settle: this.settle }); }
  private full() { const v = this.world.view(); this.last.clear(); diff(v, this.last); this.all({ t: 'voll', v }); }

  // ---------------------------------------------------------------- Nachrichten
  handle(id: string, m: Record<string, unknown>) {
    const p = this.world.player(id), c = this.conns.get(id); if (!c) return; this.heard.set(id, this.now);
    if (m.t === 'in') { if (p?.on) p.input = cleanInput(m.i); return; } if (m.t === 'ping') return this.to(c, { t: 'pong', n: Number(m.n) || 0 });
    if (m.t !== 'do' && m.t !== 'lead') return; const n = Number(m.n); if (!Number.isSafeInteger(n) || n <= (this.done.get(id) ?? 0)) return; this.done.set(id, n); // jede Nummer wirkt genau einmal
    if (m.t === 'do') { const x = cleanCmd(m.c); if (x && p?.on) this.world.command(id, x); return; }
    if (id !== this.leader || m.run !== this.world.o.run) return; this.lead(m.a as Lead);
  }
  private lead(a: Lead) {
    const w = this.world; if (!a || typeof a !== 'object') return;
    if (a.a === 'heist') { if (!Object.hasOwn(MAPS, a.map) || a.map === 'home' || (a.map === 'downtown' && !downtownOpen(this.career))) return; return this.start(a.map); }
    if (a.a === 'home') { if (w.phase !== 'home') this.start('home'); return; }
    if (a.a === 'reset') { if (w.phase === 'prep') w.command(this.leader, { t: 'reset' }); return; }
    if (w.phase !== 'home' || !('id' in a) || typeof a.id !== 'string') return;
    if (a.a === 'trial') { if (Object.hasOwn(UPGRADES, a.id)) this.start('home', a.id); return; }
    if (a.a === 'buy') { if (!Object.hasOwn(UPGRADES, a.id) || buy(this.career, a.id) !== 'ok') return; w.o.upgrades = [...this.career.upgrades]; this.save(); this.room(); this.say(`Gekauft: ${UPGRADES[a.id].name}`); return; }
    if (a.a === 'vehicle' && (a.id === 'pickup' || (a.id === 'van' && this.career.upgrades.includes('van')))) { this.career.vehicle = a.id; this.start('home'); }
  }

  // ---------------------------------------------------------------- Takt
  tick(dt: number) {
    this.now += dt; if (!this.conns.size) { this.empty += dt; return; } // Ohne Zuschauer bleibt die Zeit stehen
    this.acc += Math.min(dt, 0.25); let n = 0; while (this.acc >= DT - 1e-9 && n < 12) { this.silence(); this.world.step(); this.steps++; this.acc -= DT; n++; this.events.push(...this.world.takeEvents()); this.watch(); } if (n === 12) this.acc = 0;
    this.snap += dt; if (this.snap >= 1 / SNAP_HZ - 0.002) { this.snap = Math.min(this.snap - 1 / SNAP_HZ, 1 / SNAP_HZ); this.push(); }
    this.saveT += dt; if (this.saveT > 5) this.save();
    if (this.homeT >= 0 && (this.homeT -= dt) < 0) { this.homeT = -1; this.start('home'); }
  }
  /** Bleiben Eingaben aus, geht der Fuss vom Gas */
  private silence() { for (const [id, t] of this.heard) if (this.now - t > 0.5) { const p = this.world.player(id); if (p?.on && (p.input.gas || p.input.steer || p.input.mx || p.input.mz || p.input.use)) p.input = { ...idle(), yaw: p.input.yaw }; } }
  private watch() {
    const w = this.world; if (this.trial && this.events.some((e) => e.k === 'leave')) { this.start('home'); return; }
    if (w.phase === this.phase) return; this.phase = w.phase;
    if (w.phase === 'end' && w.result) { book(this.career, w.result); this.settle = w.result; this.save(); this.room(); if (w.result.kind === 'paid') this.homeT = 3.4; } else this.saveT = 9;
  }
  private push() {
    const d = diff(this.world.view(), this.last), s = JSON.stringify({ t: 's', d, e: this.events } satisfies Down); this.events = [];
    for (const [id, c] of this.conns) { if (c.load() > 4e6) { c.close(); continue; } void id; c.send(s); }
  }
  /** Kasse und laufender Überfall liegen in einer Datei, damit eine Auszahlung nie halb gespeichert ist */
  save() { this.saveT = 0; const p = this.world.phase; this.disk.write({ v: 1, code: this.code, career: this.career, run: p === 'home' || p === 'end' ? null : this.world.save(), members: this.members, next: this.next }); }
  dispose() { this.world.dispose(); }
}

/** Hält alle offenen Räume und den gemeinsamen Takt */
export class Rooms {
  open = new Map<string, Room>();
  constructor(readonly disk: Disk) {}
  make(): Room { let c = newCode(); while (this.open.has(c) || this.disk.has(c)) c = newCode(); const r = new Room(c, this.disk); this.open.set(c, r); return r; }
  find(code: unknown): Room | null { if (typeof code !== 'string') return null; const c = code.toUpperCase(); if (!CODE.test(c)) return null; const o = this.open.get(c); if (o) return o; const s = this.disk.read(c); if (!s) return null; const r = new Room(c, this.disk, s); this.open.set(c, r); return r; }
  tick(dt: number) { for (const [c, r] of this.open) { r.tick(dt); if (r.empty > 30) { r.dispose(); this.open.delete(c); } } }
}
