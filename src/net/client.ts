import type { Session } from '../game/session';
import { blend } from '../game/interp';
import type { Career } from '../sim/career';
import type { Cmd, Ev, Input, Result, View } from '../sim/types';
import { PROTO, SNAP_HZ, type Down, type Lead } from './protocol';

export interface Hello { code: string | null; name: string; temper: number; key: string }
interface Sock { send(s: string): void; close(): void; onopen: unknown; onmessage: unknown; onclose: unknown; onerror: unknown; readyState: number }
interface Frame { t: number; v: View; e: Ev[] }
const now = () => performance.now() / 1000;
/** Gemeinsames Spiel über einen Server. Zeigt den Stand mit kleinem Puffer, damit Bewegungen trotz Paketschwankungen weich bleiben. */
export class NetSession implements Session {
  readonly online = true; me = ''; code = ''; key = ''; career: Career | null = null; leaderId = ''; settle: Result | null = null; view!: View; ready = false; paused = false;
  /** neuer Überfall oder Hof, wartet auf die Überblendung im Spiel */
  next: View | null = null; state: 'neu' | 'da' | 'weg' = 'neu'; ping = 0; onRoom: () => void = () => {}; onSay: (t: string) => void = () => {}; onLost: (why: string) => void = () => {};
  private ws: Sock | null = null; private buf: Frame[] = []; private off = -1e9; private jit = 0.01; private n = 0; private sent = ''; private sentT = 0; private pingT = 0; private tries = 0; private bye = false; private cur!: View; private hold: Ev[] = []; private ok: ((s: NetSession) => void) | null = null; private no: ((e: Error) => void) | null = null; private retry: ReturnType<typeof setTimeout> | null = null;
  constructor(readonly url: string, readonly hello: Hello, readonly make: (url: string) => Sock = (u) => new WebSocket(u) as unknown as Sock) { this.key = hello.key; this.code = hello.code ?? ''; }
  get leader() { return this.leaderId === this.me; }
  open(): Promise<NetSession> { return new Promise((ok, no) => { this.ok = ok; this.no = no; this.dial(false); }); }
  private dial(again: boolean) {
    let s: Sock; try { s = this.make(this.url); } catch { return this.fail('Der Server ist nicht erreichbar.'); } this.ws = s;
    s.onopen = () => this.up({ t: 'hi', v: PROTO, code: this.code || null, name: this.hello.name, temper: this.hello.temper, key: this.key, again });
    s.onmessage = (e: { data: unknown }) => { if (this.ws === s) this.got(JSON.parse(String(e.data)) as Down); };
    s.onerror = () => {}; s.onclose = (e: { code?: number }) => { if (this.ws !== s) return; this.ws = null; this.lost(e?.code === 4001); };
  }
  private lost(replaced: boolean) {
    if (this.bye) return; if (this.no) return this.fail('Der Server ist nicht erreichbar. Läuft «npm run server»?'); if (replaced) { this.bye = true; return this.onLost('Dein Biber spielt in einem anderen Fenster weiter.'); }
    this.state = 'weg'; if (this.tries > 14) { this.bye = true; return this.onLost('Die Verbindung kommt nicht zurück. Mit demselben Raumcode geht es später weiter.'); } this.retry = setTimeout(() => this.dial(true), Math.min(5000, 400 * 1.6 ** this.tries++));
  }
  private fail(why: string) { this.bye = true; const no = this.no; this.ok = this.no = null; this.ws?.close(); this.ws = null; if (no) no(new Error(why)); else this.onLost(why); }
  private up(m: unknown) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(m)); }
  private got(m: Down) {
    if (m.t === 'nein') return this.fail(m.why); if (m.t === 'sag') return this.onSay(m.text); if (m.t === 'pong') { const r = performance.now() - m.n; this.ping = this.ping ? this.ping + (r - this.ping) * 0.3 : r; return; }
    if (m.t === 'da') { this.me = m.me; this.code = m.code; this.key = m.key; this.n = 0; this.state = 'da'; this.tries = 0; return; }
    if (m.t === 'raum') { this.leaderId = m.leader; this.career = m.career; this.settle = m.settle; if (this.ready) this.onRoom(); return; }
    if (m.t === 'voll') { this.cur = m.v; this.off = -1e9; this.jit = 0.01; const first = !this.ready; if (first) { this.view = m.v; this.ready = true; } if (first || (this.view.run === m.v.run && this.view.map === m.v.map)) { this.buf = [{ t: m.v.t, v: m.v, e: [] }]; this.next = null; } else { this.next = m.v; this.buf = []; } this.clock(m.v.t); if (this.ok) { const ok = this.ok; this.ok = this.no = null; ok(this); } return; }
    if (m.t === 's' && this.cur) { this.cur = { ...this.cur, ...m.d }; this.clock(this.cur.t); if (this.next) this.next = this.cur; this.buf.push({ t: this.cur.t, v: this.cur, e: m.e }); if (this.buf.length > 90) { const x = this.buf.splice(0, 60); this.hold.push(...x.flatMap((f) => f.e)); } }
  }
  /** Uhr des Servers schätzen: schnellste Pakete zählen, Verspätungen vergrössern den Puffer */
  private clock(t: number) { const s = t - now(); if (this.off < -1e8 || s > this.off + 0.5 || s < this.off - 1.5) { this.off = s; return; } const late = this.off - s; if (s > this.off) this.off = s; else this.off += (s - this.off) * 0.01; this.jit += (Math.max(0, late) - this.jit) * (late > this.jit ? 0.3 : 0.01); }
  get delay() { return Math.min(0.25, 1 / SNAP_HZ + 0.008 + this.jit * 1.2); }
  /** nach der Überblendung auf die neue Runde wechseln */
  take() { if (!this.next) return; this.view = this.next; this.next = null; this.hold = []; this.buf = this.buf.filter((f) => f.v.run === this.view.run); if (!this.buf.length) this.buf = [{ t: this.view.t, v: this.view, e: [] }]; }
  input(i: Input) {
    const t = now(), r = (x: number) => Math.round(x * 1000) / 1000, o: Record<string, unknown> = {}; for (const [k, x] of Object.entries(i)) o[k] = typeof x === 'number' ? r(x) : x; const s = JSON.stringify(o);
    if ((s !== this.sent && t - this.sentT > 0.012) || t - this.sentT > 0.05) { this.sent = s; this.sentT = t; this.up({ t: 'in', i: o }); } if (t - this.pingT > 1) { this.pingT = t; this.up({ t: 'ping', n: performance.now() }); }
  }
  command(c: Cmd) { this.up({ t: 'do', n: ++this.n, c }); }
  lead(a: Lead) { this.up({ t: 'lead', n: ++this.n, run: this.cur.run, a }); }
  update(): Ev[] {
    if (!this.ready || this.next) return []; const at = now() + this.off - this.delay, out = this.hold; this.hold = []; let i = 0; while (i < this.buf.length && this.buf[i].t <= at) { out.push(...this.buf[i].e); this.buf[i].e = []; i++; }
    if (i > 1) { this.buf.splice(0, i - 1); i = 1; } const a = this.buf[0], b = this.buf[1]; if (a) this.view = b ? blend(a.v, b.v, Math.min(1, Math.max(0, (at - a.t) / Math.max(1e-3, b.t - a.t)))) : a.v; return out;
  }
  /** für Prüfungen: neuester Stand ohne Puffer */
  get newest() { return this.cur; }
  /** Leitung kappen, wie bei einem Funkloch. Der Wiederbeitritt läuft von selbst. */
  cut() { this.ws?.close(); }
  dispose() { this.bye = true; if (this.retry) clearTimeout(this.retry); this.ws?.close(); this.ws = null; }
}
