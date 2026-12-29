import { mkdtempSync, readdirSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { afterAll, beforeAll, describe, expect, it } from 'vitest';
import { WebSocket } from 'ws';
import { Files } from '../server/disk';
import { Room, Rooms, type Conn, type Disk, type Saved } from '../server/room';
import { serve, type Running } from '../server/serve';
import { NetSession } from '../src/net/client';
import { CODE, cleanCmd, cleanInput, cleanName, type Down, type Lead } from '../src/net/protocol';
import { BUCKETS } from '../src/sim/ledger';
import { idle, type Cmd, type Ev, type Input, type View } from '../src/sim/types';
import { initPhysics } from '../src/sim/phys';
import { BOARDS_A, drive } from './bot';

beforeAll(async () => { await initPhysics(); });
class Mem implements Disk { m = new Map<string, string>(); writes = 0; has(c: string) { return this.m.has(c); } read(c: string) { const s = this.m.get(c); return s ? (JSON.parse(s) as Saved) : null; } write(s: Saved) { this.writes++; this.m.set(s.code, JSON.stringify(s)); } }
/** Client ohne Netz: wendet dieselben Nachrichten an wie der Browser */
class Fake implements Conn {
  v!: View; me = ''; key = ''; ev: Ev[] = []; said: string[] = []; room!: Extract<Down, { t: 'raum' }>; closed = false; n = 0; err = '';
  constructor(readonly r: Room, name: string, temper = 0, key = '', again = false) { const j = r.join(this, { name, temper, key, again }); if (typeof j === 'string') this.err = j; }
  send(s: string) { const m = JSON.parse(s) as Down; if (m.t === 'da') { this.me = m.me; this.key = m.key; } else if (m.t === 'raum') this.room = m; else if (m.t === 'voll') this.v = m.v; else if (m.t === 's') { this.v = { ...this.v, ...m.d }; this.ev.push(...m.e); } else if (m.t === 'sag') this.said.push(m.text); }
  close() { this.closed = true; } load() { return 0; }
  do(c: Cmd, n = ++this.n) { this.r.handle(this.me, { t: 'do', n, c }); } in(i: Partial<Input>) { this.r.handle(this.me, { t: 'in', i: { ...idle(), ...i } }); } lead(a: Lead, run = this.v.run, n = ++this.n) { this.r.handle(this.me, { t: 'lead', n, run, a }); }
  off() { this.r.leave(this.me, this); }
}
const wait = (r: Room, s: number, f?: () => void) => { for (let i = 0; i < Math.round(s * 60); i++) { f?.(); r.tick(1 / 60); } };
const crew = (n: number, disk = new Mem()) => { const r = new Room('BXBER', disk); const c = Array.from({ length: n }, (_, i) => new Fake(r, `Biber ${i + 1}`, i)); wait(r, 0.4, () => c.forEach((x) => x.in({}))); return { r, c, disk }; };
const stand = (r: Room, id: string, p: number[]) => r.world.player(id)!.body.setTranslation({ x: p[0], y: p[1], z: p[2] }, true);
const same = (r: Room, c: Fake[]) => { const w = r.world; expect(BUCKETS.reduce((s, k) => s + w.led.b[k], 0)).toBe(w.led.released); for (const x of c) { expect(x.v.money).toEqual(c[0].v.money); expect(BUCKETS.reduce((s, k) => s + x.v.money[k], 0)).toBe(x.v.released); } };
/** Bretter legen, einigen, Haupttresor leeren */
const loadUp = (r: Room, c: Fake[], who = 0) => {
  const w = r.world; w.boards = 9; for (const id of BOARDS_A) { const p = w.byId.get(id)!; w.boards -= p.cost; p.state = 'built'; p.sync(w.w); }
  c.forEach((x) => x.do({ t: 'vote', what: 'driver', who: c[who].me })); const l = w.map.lever.p; stand(r, c[0].me, [l[0], l[1] + 1, l[2] + 0.8]); wait(r, 0.2, () => c.forEach((x) => x.in({}))); c[0].do({ t: 'interact' });
  for (let i = 0; i < 60 * 24 && r.world.phase !== 'decide'; i++) { c.forEach((x) => x.in({})); r.tick(1 / 60); } expect(r.world.phase).toBe('decide');
};

describe('Koop: Regeln im Raum', () => {
  for (const n of [2, 4]) it(`${n} Biber: ein kompletter Überfall, eine Auszahlung, überall derselbe Betrag`, () => {
    const { r, c, disk } = crew(n); expect(c[0].v.players.length).toBe(n); expect(new Set(c[0].v.players.map((p) => p.temper)).size).toBe(n);
    loadUp(r, c, 1); same(r, c); c.forEach((x) => x.do({ t: 'flee' })); expect(r.world.phase).toBe('board'); wait(r, 1.9, () => c.forEach((x) => x.in({}))); expect(r.world.phase).toBe('drive');
    expect(new Set(r.world.players.map((p) => p.seat)).size).toBe(n); expect(r.world.player(c[1].me)!.seat).toBe(0); const run = r.world.o.run; let t = 0;
    while (r.world.phase === 'drive' && t < 130) { drive(r.world, 11, c[1].me); const i = { ...r.world.player(c[1].me)!.input }; c.forEach((x, k) => x.in(k === 1 ? i : {})); r.tick(1 / 60); t += 1 / 60; if (Math.round(t * 60) % 60 === 0) same(r, c); }
    expect(r.world.result?.kind).toBe('paid'); wait(r, 0.2); const paid = r.world.result!.paid; for (const x of c) { expect(x.v.result!.paid).toBe(paid); expect(x.room.career.balance).toBe(paid); }
    expect(disk.read('BXBER')!.career.balance).toBe(paid); expect(disk.read('BXBER')!.run).toBeNull(); wait(r, 4); expect(r.world.phase).toBe('home'); expect(c[0].room.settle!.run).toBe(run); expect(r.career.balance).toBe(paid); expect(r.career.runs).toBe(1);
    // Kauf: nur die Leitung, nur einmal, auch bei doppelter Nachricht
    r.career.balance = 20000; c[1].lead({ a: 'buy', id: 'buckle2' }); expect(r.career.upgrades).toEqual([]); c[0].lead({ a: 'buy', id: 'buckle2' }, undefined, 900); c[0].lead({ a: 'buy', id: 'buckle2' }, undefined, 900); c[0].lead({ a: 'buy', id: 'buckle2' }, undefined, 901); expect(r.career.balance).toBe(14000); expect(c[n - 1].room.career.upgrades).toEqual(['buckle2']);
    // zweimal «Gleich nochmal» startet nur eine Runde
    const old = c[0].v.run; c[0].n = 1000; c[0].lead({ a: 'heist', map: 'smalltown' }, old); const now = r.world.o.run; c[0].lead({ a: 'heist', map: 'smalltown' }, old); expect(r.world.o.run).toBe(now); c[0].lead({ a: 'heist', map: 'downtown' }); expect(r.world.map.id).toBe('smalltown');
  }, 30000);
  it('zwei gleichzeitige Zugriffe verbrauchen die Bretter nur einmal', () => {
    const { r, c } = crew(2), w = r.world, q = w.byId.get('A1e')!, m = q.mid, b0 = w.boards; for (const [k, x] of c.entries()) stand(r, x.me, [m[0] + (k ? 0.9 : -0.9), m[1] + 1, m[2] + 1.1]);
    wait(r, 3, () => c.forEach((x) => x.in({ use: true }))); expect(q.state).toBe('built'); expect(w.boards).toBe(b0 - q.cost);
  });
  it('ohne Einigung auf jemanden am Steuer bleibt der Tresor zu', () => {
    const { r, c } = crew(2), l = r.world.map.lever.p; stand(r, c[0].me, [l[0], l[1] + 1, l[2] + 0.8]); wait(r, 0.2); c[0].do({ t: 'interact' }); wait(r, 0.1); expect(r.world.phase).toBe('prep'); expect(c[1].ev.some((e) => e.k === 'fahrerwahl')).toBe(true);
    c[0].do({ t: 'vote', what: 'driver', who: c[0].me }); c[1].do({ t: 'vote', what: 'driver', who: c[1].me }); c[0].do({ t: 'interact' }); expect(r.world.phase).toBe('prep'); c[0].do({ t: 'vote', what: 'driver', who: c[1].me }); expect(r.world.driver).toBe(c[1].me); c[0].do({ t: 'interact' }); expect(r.world.phase).toBe('flow');
  });
  it('der zweite Tresor braucht alle, Uneinigkeit heisst Abfahrt, wer geht, blockiert nicht', () => {
    const a = crew(3); loadUp(a.r, a.c); a.c[0].do({ t: 'bonus' }); a.c[1].do({ t: 'bonus' }); expect(a.r.world.phase).toBe('decide'); wait(a.r, 0.1); expect(a.c[2].v.votes.bonus.length).toBe(2); a.c[2].do({ t: 'flee' }); expect(a.r.world.phase).toBe('board'); expect(a.r.world.bonusTaken).toBe(false);
    const b = crew(3); loadUp(b.r, b.c); b.c[0].do({ t: 'bonus' }); b.c[1].do({ t: 'bonus' }); b.c[2].off(); expect(b.r.world.phase).toBe('flow'); expect(b.r.world.bonusTaken).toBe(true);
  });
  it('fällt der Fahrersitz aus, bremst der Pickup, jemand übernimmt, die Schonfrist gilt nur einmal', () => {
    const { r, c } = crew(3); loadUp(r, c); c.forEach((x) => x.do({ t: 'flee' })); wait(r, 5, () => { c.forEach((x, k) => x.in(k ? {} : { gas: 0.7 })); }); const w = r.world, on = w.led.aboard; expect(w.truck.speed).toBeGreaterThan(3); const key = c[0].key; c[0].off(); expect(r.leader).toBe(c[1].me);
    wait(r, 5, () => c.slice(1).forEach((x) => x.in({}))); expect(w.driver).toBe(c[1].me); expect(w.player(c[1].me)!.seat).toBe(0); expect(w.graceUsed).toBe(true); expect(w.led.aboard).toBeGreaterThan(on * 0.97);
    const back = new Fake(r, 'Biber 1', 0, key); expect(back.me).toBe(c[0].me); expect(back.v.players.length).toBe(3); expect(w.player(back.me)!.mode).toBe('seat'); expect(new Set(w.players.map((p) => p.seat)).size).toBe(3);
    wait(r, 0.5, () => { back.in({}); c.slice(1).forEach((x) => x.in({})); }); // Platztausch nur mit beiden
    c[1].do({ t: 'vote', what: 'swap', who: back.me }); expect(w.driver).toBe(c[1].me); back.do({ t: 'vote', what: 'swap', who: c[1].me }); expect(w.driver).toBe(back.me);
  });
  it('kurz weg am Steuer und zurück: die Schonfrist ist verbraucht', () => { const { r, c } = crew(2); loadUp(r, c); c.forEach((x) => x.do({ t: 'flee' })); wait(r, 5, () => c.forEach((x, k) => x.in(k ? {} : { gas: 1 }))); const k = c[0].key; c[0].off(); wait(r, 0.2, () => c[1].in({})); expect(r.world.driver).toBe(c[0].me); new Fake(r, 'x', 0, k); expect(r.world.graceUsed).toBe(true); });
  it('bleiben Eingaben aus, bleibt kein Gas hängen', () => { const { r, c } = crew(2); loadUp(r, c); c.forEach((x) => x.do({ t: 'flee' })); wait(r, 4, () => c.forEach((x, k) => x.in(k ? {} : { gas: 1 }))); expect(r.world.player(c[0].me)!.input.gas).toBe(1); wait(r, 0.7); expect(r.world.player(c[0].me)!.input.gas).toBe(0); });
  it('der letzte Abbruch speichert, derselbe Code öffnet denselben Überfall mit denselben Plätzen', () => {
    const disk = new Mem(), rooms = new Rooms(disk), r = rooms.make(); expect(r.code).toMatch(CODE); const c = [new Fake(r, 'Ada', 1), new Fake(r, 'Bo', 2)]; wait(r, 0.3, () => c.forEach((x) => x.in({}))); loadUp(r, c); c.forEach((x) => x.do({ t: 'flee' })); wait(r, 6, () => c.forEach((x, k) => x.in(k ? {} : { gas: 0.6 })));
    const b = { ...r.world.led.b }, pos = r.world.truck.pos; c[0].off(); const t = r.world.t; c[1].off(); rooms.tick(0.1); expect(r.world.t).toBe(t); rooms.tick(31); expect(rooms.open.size).toBe(0);
    const q = rooms.find(r.code.toLowerCase())!; expect(q.world.phase).toBe('drive'); expect(q.world.led.b).toEqual(b); expect(Math.hypot(q.world.truck.pos[0] - pos[0], q.world.truck.pos[2] - pos[2])).toBeLessThan(1); const z = new Fake(q, 'Bo', 2, c[1].key); expect(z.me).toBe(c[1].me); expect(z.v.players.find((p) => p.id === z.me)!.on).toBe(true); expect(rooms.find('ZZZZZ')).toBeNull(); expect(rooms.find('../x')).toBeNull();
  });
  it('vier Plätze: voll ist voll, ein Ausfall während der Fahrt bleibt reserviert', () => {
    const { r, c } = crew(4); expect(new Fake(r, 'Fünf').err).toContain('voll'); loadUp(r, c); c.forEach((x) => x.do({ t: 'flee' })); wait(r, 2, () => c.forEach((x) => x.in({}))); const k = c[3].key; c[3].off(); expect(new Fake(r, 'Fünf').err).toContain('reserviert'); const z = new Fake(r, 'Vier', 3, k); expect(z.err).toBe(''); expect(z.me).toBe(c[3].me);
  });
  it('zweites Fenster bekommt einen eigenen Biber, Wiederverbindung ersetzt das alte', () => { const { r, c } = crew(1), b = new Fake(r, 'Zwei', 0, c[0].key); expect(b.me).not.toBe(c[0].me); const d = new Fake(r, 'Eins', 0, c[0].key, true); expect(d.me).toBe(c[0].me); expect(c[0].closed).toBe(true); c[0].off(); expect(r.world.player(d.me)!.on).toBe(true); });
  it('fremde Eingaben werden begrenzt, unbekannte Befehle verworfen', () => {
    expect(cleanInput({ gas: 99, steer: -8, mx: NaN, use: 'ja', brake: -1 })).toMatchObject({ gas: 1, steer: -1, mx: 0, use: false, brake: 0 }); expect(cleanInput(null)).toEqual(idle()); expect(cleanCmd({ t: 'reset' })).toBeNull(); expect(cleanCmd({ t: 'pay', v: 1e6 })).toBeNull(); expect(cleanCmd({ t: 'vote', what: 'driver', who: 5 })).toBeNull(); expect(cleanName('<b>Ada</b>\u0000\n')).toBe('bAda/b'); expect(cleanName('')).toBe('Biber');
  });
});

describe('Koop: über echte Verbindungen', () => {
  let s: Running, dir = ''; const url = () => `ws://127.0.0.1:${s.port}/ws`, mk = (u: string) => new WebSocket(u) as never, open: NetSession[] = [];
  const join = async (code: string | null, name: string, key = '', late = 0) => { const n = new NetSession(url(), { code, name, temper: 0, key }, late ? slow(late) : mk); open.push(n); return n.open(); };
  /** verzögert beide Richtungen um je `ms`, die Reihenfolge bleibt */
  const slow = (ms: number) => (u: string) => { const w = new WebSocket(u), o = { onopen: null as null | (() => void), onmessage: null as null | ((e: unknown) => void), onclose: null as null | ((e: unknown) => void), onerror: null, get readyState() { return w.readyState; }, send: (d: string) => void setTimeout(() => w.readyState === 1 && w.send(d), ms), close: () => w.close() }; w.on('open', () => setTimeout(() => o.onopen?.(), ms)); w.on('message', (d) => { const data = String(d); setTimeout(() => o.onmessage?.({ data }), ms); }); w.on('close', (code) => o.onclose?.({ code })); w.on('error', () => {}); return o as never; };
  const spin = async (sec: number, f: () => boolean | void, l: NetSession[] = open) => { const e = performance.now() + sec * 1000; while (performance.now() < e) { for (const n of l) { n.input(n === l[0] ? cur : idle()); n.update(); } if (f()) return true; await new Promise((k) => setTimeout(k, 8)); } return false; }; let cur: Input = idle();
  beforeAll(async () => { dir = mkdtempSync(join2(tmpdir(), 'bb-')); s = await serve({ port: 0, host: '127.0.0.1', disk: new Files(dir) }); });
  afterAll(async () => { open.forEach((n) => n.dispose()); await s.stop(); rmSync(dir, { recursive: true, force: true }); });
  it('zwei Clients sehen dieselbe Bewegung, Funkloch heilt sich, falscher Code wird erklärt', async () => {
    const a = await join(null, 'Ada'), b = await join(a.code, 'Bo'); expect(a.leader).toBe(true); expect(b.leader).toBe(false); await expect(join('ZZZZZ', 'x')).rejects.toThrow('gibt es nicht'); open.length = 2;
    const x0 = b.view.players.find((p) => p.id === a.me)!.p; cur = { ...idle(), mz: 1, yaw: 0 }; expect(await spin(3, () => { const p = b.view.players.find((q) => q.id === a.me)!.p; return Math.hypot(p[0] - x0[0], p[2] - x0[2]) > 1.2; })).toBe(true); cur = idle();
    b.cut(); expect(await spin(2, () => a.view.players.some((p) => p.id === b.me && !p.on))).toBe(true); const id = b.me; expect(await spin(4, () => b.state === 'da' && a.view.players.every((p) => p.on))).toBe(true); expect(b.me).toBe(id); expect(a.view.players.length).toBe(2);
    expect(readdirSync(dir)).toContain(`${a.code}.json`); expect(readFileSync(join2(dir, `${a.code}.json`), 'utf8')).not.toContain(a.key);
  }, 20000);
  it('Latenz: vom Tastendruck bis zur sichtbaren Bewegung, lokal und mit 60 ms je Richtung', async () => {
    const out: string[] = []; for (const late of [0, 60]) { const n = await join(null, 'Test', '', late), l = [n], ms: number[] = []; cur = idle(); await spin(0.8, () => {}, l);
      for (let k = 0; k < 5; k++) { const p0 = n.view.players[0].p, t0 = performance.now(); cur = { ...idle(), mz: k % 2 ? -1 : 1 }; expect(await spin(2, () => Math.hypot(n.view.players[0].p[0] - p0[0], n.view.players[0].p[2] - p0[2]) > 0.03, l)).toBe(true); ms.push(performance.now() - t0); cur = idle(); await spin(0.7, () => {}, l); }
      ms.sort((a, b) => a - b); out.push(`${late * 2} ms Umlauf: Median ${ms[2].toFixed(0)} ms, höchstens ${ms[4].toFixed(0)} ms, Puffer ${(n.delay * 1000).toFixed(0)} ms, Ping ${n.ping.toFixed(0)} ms`); expect(ms[2]).toBeLessThan(late * 2 + 200); n.dispose(); } console.log('Latenz\n  ' + out.join('\n  '));
  }, 30000);
});
function join2(...p: string[]) { return join(...p); }
