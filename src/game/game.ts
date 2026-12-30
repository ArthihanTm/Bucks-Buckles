import type { MapId, UpgradeId, VehicleId } from '../config';
import { angDiff, clamp, yawTo } from '../core/math';
import { Audio } from '../audio/audio';
import { Controls, type Act } from '../input/controls';
import { HomeScene } from '../render/home';
import { Stage } from '../render/stage';
import * as THREE from 'three';
import { book, buy, downtownOpen, nextSeed, workshopOpen, type Career } from '../sim/career';
import { MAPS } from '../sim/maps';
import { inDitch } from '../sim/maps/roads';
import { NetSession } from '../net/client';
import { CODE, type Lead } from '../net/protocol';
import type { Ev, Result, View } from '../sim/types';
import { World } from '../sim/world';
import { Hud } from '../ui/hud';
import { Screens } from '../ui/screens';
import { Touch } from '../ui/touch';
import { Guide, fork, type Hint } from './guide';
import { LocalSession, type Session } from './session';
import { STATES } from './states';
import { Store } from './store';

const READY: MapId[] = (Object.keys(MAPS) as MapId[]).filter((m) => m !== 'home');
const majority = (v: View) => { const on = v.players.filter((p) => p.on), n = new Map<string, number>(); for (const [a, b] of Object.entries(v.votes.driver)) if (on.some((p) => p.id === a)) n.set(b, (n.get(b) ?? 0) + 1); return on.length < 2 || [...n.values()].some((k) => k * 2 > on.length); };
/** Hält Sitzung, Bild, Ton und Oberfläche zusammen. Spielregeln stehen in src/sim. */
export class Game {
  store: Store; stage: Stage; ctl: Controls; hud: Hud; ui: Screens; touch: Touch; audio = new Audio(); s!: Session; guide = new Guide(); phase = ''; title = true; last = 0; endT = -1; result: Result | null = null; stuck = 0; ditch = false; saveT = 0; decideT = 0; tips = 0; trial: UpgradeId | null = null; map: MapId = 'smalltown'; ema = 16; slowT = 0; frames = 0; testing: string; blende: HTMLElement; busyLoad = false; lastRun = ''; stats: number[] | null = null; raf = 0; lostT = 0;
  constructor(canvas: HTMLCanvasElement, readonly el: HTMLElement, q: URLSearchParams) {
    this.testing = q.get('test') ?? ''; this.store = new Store(!this.testing); const o = this.store.opt; if (q.has('q')) o.quality = q.get('q') as '1'; if (q.has('calm')) o.calm = true;
    this.stage = new Stage(canvas, { quality: this.quality(), calm: o.calm }); this.ctl = new Controls(canvas, o); this.ui = new Screens(el, this.ctl, (k) => this.audio.ui(k)); this.hud = new Hud(el, (c) => { this.audio.ui('ok'); this.s.command({ t: c }); this.ctl.grab(); }, () => this.pause()); this.touch = new Touch(el, this.ctl, () => {}); this.blende = document.getElementById('blende')!; this.stage.gag = (k) => this.audio.gag(k);
    this.ctl.onLost = () => { if (!this.ui.open && this.s?.view.phase !== 'decide' && this.s?.view.phase !== 'end') this.pause(); }; this.ui.onClose = () => { this.s.paused = false; this.ctl.latch(); };
    addEventListener('resize', () => this.stage.resize()); addEventListener('pagehide', () => this.save(true)); document.addEventListener('visibilitychange', () => { if (document.hidden) { this.save(true); if (this.s && !this.s.online && !this.ui.open && !this.testing) this.pause(); } });
    for (const k of ['pointerdown', 'keydown']) addEventListener(k, () => this.audio.start(), { capture: true }); this.apply();
  }
  quality(): 0 | 1 | 2 { const q = this.store.opt.quality; return q === 'auto' ? (matchMedia('(pointer: coarse)').matches ? 0 : 1) : (+q as 0); }
  get career(): Career { return this.s?.career ?? this.store.career; }
  apply() { const o = this.store.opt; this.audio.vol = { master: o.master, sfx: o.sfx, voice: o.voice }; this.audio.levels(); this.stage.o.calm = o.calm; document.body.classList.toggle('ruhig', o.calm); this.el.classList.toggle('gross', o.big); this.ctl.o = o; }

  // ---------------------------------------------------------------- Einstieg
  boot(quiet = false) {
    if (this.testing && STATES[this.testing]) { const S = STATES[this.testing], w = new World({ map: S.map, seed: 1, upgrades: (S.upgrades ?? []) as UpgradeId[], vehicle: S.vehicle ?? 'pickup', run: 'test' }); w.addPlayer('ich', 'Biber', this.store.opt.temper); S.make(w); this.store.career.upgrades = (S.upgrades ?? []) as UpgradeId[]; this.title = this.testing === 'hof'; this.enter(new LocalSession({ world: w }, 'Biber', 0)); return this.loop(); }
    const r = this.store.run; if (r) { try { const s = new LocalSession({ save: r }, '', 0, false); this.title = s.view.phase === 'prep' && s.view.t < 3; if (s.view.phase === 'end') { this.enter(s); this.endT = 9; } else { this.enter(s); if (s.view.phase !== 'prep') this.hold(() => this.ui.note('Weiter geht es', s.view.phase === 'drive' ? 'Die Flucht steht genau dort, wo du aufgehört hast. Ladung, Schäden und Streifen inklusive.' : 'Der Überfall steht genau dort, wo du aufgehört hast.', { t: 'Weiterspielen', red: true, go: () => this.ui.close() }, { t: 'Neu beginnen', go: () => this.heist(this.map) })); } return quiet ? undefined : this.loop(); } catch (e) { console.warn('Laufender Überfall nicht lesbar, neuer Versuch', e); this.store.save(null); } }
    if (this.store.career.earned > 0) this.goHome(null); else this.heist('smalltown'); if (!quiet) this.loop();
  }
  hold(f: () => void) { this.ctl.release(); this.ctl.clear(); if (!this.s.online) this.s.paused = true; f(); }
  enter(s: Session) {
    if (this.s !== s) this.s?.dispose(); this.s = s; const v = s.view; this.map = v.map; this.phase = v.phase; this.guide = new Guide(); this.endT = -1; this.result = null; this.stuck = 0; this.stage.o.quality = this.quality(); this.stage.load(MAPS[v.map], v, s.me); this.homeInfo(); const p = v.players.find((x) => x.id === s.me); this.ctl.yaw = p?.mode === 'seat' ? 0 : (v.map === 'home' && !p ? 0 : MAPS[v.map].spawnYaw); this.ctl.pitch = v.map === 'home' ? -0.02 : 0.12; this.ctl.latch(); this.hud.shown = '';
    this.place = !this.title && v.phase === 'prep' && v.t < 3 && !['hof', 'fehlwurf', 'probe', 'stadtprobe'].includes(this.testing);
    const wide = innerWidth > innerHeight, P = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z); if (this.place && v.map === 'downtown') this.stage.rig.focus = wide ? { p: P(-5.4, 6.6, 14.6), look: P(1.6, 6.1, -10), fov: 66 } : { p: P(-3.4, 7.6, 14.4), look: P(-0.6, 6.4, -8), fov: 66 };
    else if ((this.title || this.place) && v.phase === 'prep') this.stage.rig.focus = innerWidth > innerHeight ? { p: new THREE.Vector3(-0.55, 1.9, 11.3), look: new THREE.Vector3(0.05, 2.3, 0), fov: 46 } : { p: new THREE.Vector3(-1.2, 2.0, 11.2), look: new THREE.Vector3(-0.6, 3.3, 0), fov: 60 };
    this.stage.frame(v, 1 / 60, this.view()); this.stage.land.grass?.update(this.stage.rig.cam.position, true);
  }
  private wipe(f: () => void) { if (this.busyLoad) return; this.busyLoad = true; this.blende.classList.add('zu'); setTimeout(() => { try { this.ui.close(); f(); } finally { requestAnimationFrame(() => requestAnimationFrame(() => { this.blende.classList.remove('zu'); this.busyLoad = false; })); } }, this.store.opt.calm ? 40 : 210); }
  /** Koop: der Server entscheidet, hier wird nur gebeten */
  private lead(a: Lead) { const n = this.net; if (!n) return; if (!n.leader) return this.hud.note('Die Raumleitung entscheidet.'); this.ui.close(); n.lead(a); }
  get net() { return this.s instanceof NetSession ? this.s : null; }
  heist(map: MapId) {
    const go = () => { const c = this.store.career, seed = nextSeed(c), run = `${c.id}-${c.runs + 1}-${Date.now().toString(36)}`; this.trial = null; this.enter(new LocalSession({ map, seed, upgrades: [...c.upgrades], vehicle: c.vehicle, run }, this.store.opt.name || 'Biber', this.store.opt.temper)); this.save(true); };
    if (this.s?.online) return this.lead({ a: 'heist', map }); if (!this.s) go(); else this.wipe(go);
  }
  goHome(r: Result | null, trial: UpgradeId | null = null) {
    if (this.s?.online) return this.lead(trial ? { a: 'trial', id: trial } : { a: 'home' });
    const go = () => {
      const c = this.store.career, up = trial && trial !== 'van' ? [...c.upgrades, trial] : [...c.upgrades], vehicle: VehicleId = trial === 'van' ? 'van' : trial === 'sideboards' ? 'pickup' : c.vehicle; this.trial = trial; const s = new LocalSession({ map: 'home', seed: nextSeed(c), upgrades: up, vehicle, run: 'hof', balance: c.balance }, this.store.opt.name || 'Biber', this.store.opt.temper); if (trial) s.world.lapStart(s.me); s.view = s.a = s.b = s.world.view(); this.enter(s); this.save(true); if (r) this.settle(r);
    }; if (!this.s) go(); else this.wipe(go);
  }
  homeInfo() { const c = this.career, h = this.stage.home; if (!h) return; h.set({ balance: c.balance, earned: c.earned, statue: c.statue, smallest: c.smallest, van: c.upgrades.includes('van'), vehicle: this.s.view.vehicle, mill: c.upgrades.includes('mill'), clean: Object.values(c.records).filter((r) => (r?.clean ?? 0) > 0).length }); h.sound = (k) => { if (!this.audio.c) return; if (k === 'glas') { this.audio.ring(0.5, 0, 1760); this.audio.ring(0.4, 0, 2637, 0.07); } else { this.audio.thud(0.6); this.audio.wood(0.5); this.audio.speak('seufz', 0); } }; }
  /** Abrechnung im Versteck mit Szene am Tresor */
  settle(r: Result) {
    const c = this.career, h = this.stage.home, first = c.runs > 0 && c.earned === r.paid && r.paid > 0; if (h) { const on = this.s.view.players.filter((p) => p.on).sort((a, b) => +(b.id === this.s.me) - +(a.id === this.s.me)); h.play(HomeScene.kindOf(r), on.length < 2, on.map((p) => p.temper)); this.stage.rig.focus = innerWidth > innerHeight ? { p: new THREE.Vector3(1.2, 2.9, -0.2), look: new THREE.Vector3(3.6, 1.5, -10.5), fov: 48 } : r.paid === 1 ? { p: new THREE.Vector3(0.5, 4.4, 2.2), look: new THREE.Vector3(0.5, -3.1, -7.5), fov: 58 } : { p: new THREE.Vector3(0.6, 4.2, 1.4), look: new THREE.Vector3(0.4, -0.6, -10), fov: 58 }; this.stage.rig.cut = true; }
    const roam = () => { h?.skip(); h?.play(null); this.stage.rig.focus = null; this.ui.close(); this.ctl.grab(); }; this.hold(() => this.ui.result(r, c, { home: roam, again: () => this.heist(r.map), free: true, fresh: first, crew: this.s.online })); this.s.paused = false;
  }

  // ---------------------------------------------------------------- Menüs
  pause() {
    if (this.ui.open || this.busyLoad) return; const v = this.s.view; this.save(true); this.hold(() => this.ui.pause({ phase: v.phase, cont: () => { this.ui.close(); this.ctl.grab(); }, restart: () => this.heist(this.map === 'home' ? 'smalltown' : this.map), lead: !this.net || this.net.leader, reset: v.phase !== 'prep' ? undefined : this.net ? (this.net.leader ? () => this.lead({ a: 'reset' }) : undefined) : () => { this.s.paused = false; this.s.command({ t: 'reset' }); this.ui.close(); this.ctl.grab(); }, home: v.phase !== 'home' && (!this.net || this.net.leader) ? () => this.goHome(null) : undefined, coop: this.net || this.testing || import.meta.env.MODE === 'solo' ? undefined : () => this.coop(), code: this.net?.code, crew: this.net ? () => this.crewPanel() : undefined, leave: this.net ? () => this.solo() : undefined, settings: () => this.settings(), keys: () => this.ui.keys(this.store.opt, () => this.store.options(), () => this.again()) }));
  }
  again() { this.ui.open = ''; this.pause(); }

  // ---------------------------------------------------------------- Koop
  coop(msg?: string, busy = false) {
    const o = this.store.opt; this.hold(() => this.ui.coop(o, { msg, busy, career: '', make: () => this.connect(null), join: (c) => (CODE.test(c) ? this.connect(c) : this.coop('Ein Raumcode hat fünf Zeichen, zum Beispiel K7MPX.')), back: () => (this.store.options(), this.again()) }));
  }
  private async connect(code: string | null) {
    const o = this.store.opt; this.store.options(); this.save(true); this.coop(undefined, true); const mine = sessionStorage.getItem('bb.biber') ?? o.token;
    const n = new NetSession(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`, { code, name: o.name || 'Biber', temper: o.temper, key: mine }); n.onLost = (why) => this.solo(why); n.onSay = (t) => this.hud.note(t); n.onRoom = () => this.roomNews();
    try { await n.open(); } catch (e) { return this.coop((e as Error).message); }
    o.room = n.code; o.token = n.key; sessionStorage.setItem('bb.biber', n.key); this.store.options(); this.title = false; this.owned = ''; this.wipe(() => { this.enter(n); this.hud.note(`Raum ${n.code}`, 'Den Code bekommen nur Leute, die mitfahren.'); });
  }
  private owned = ''; private picks = '';
  /** Käufe der Crew sofort am Auto und im Hof zeigen */
  private roomNews() { const n = this.net; if (!n || !n.career || n.next) return; const k = n.career.upgrades.join() + n.career.vehicle; if (k === this.owned) return; const first = !this.owned; this.owned = k; if (!first && this.map === 'home') { this.s.view = { ...this.s.view, upgrades: [...n.career.upgrades] }; this.homeInfo(); this.stage.recar(this.s.view); } }
  /** zurück ins eigene Spiel, der Solo-Stand liegt unberührt daneben */
  solo(why = '') { const go = () => { this.ui.close(); this.s.dispose(); this.s = null as never; this.trial = null; this.phase = ''; this.boot(true); if (why) this.hold(() => this.ui.note('Zurück im Solo', why, { t: 'Gut', red: true, go: () => { this.ui.close(); this.ctl.grab(); } }, { t: 'Wieder beitreten', go: () => this.coop() })); }; this.wipe(go); }
  crewPanel() {
    const v = this.s.view, back = () => { this.ui.close(); this.ctl.grab(); }; this.picks = this.pickKey(v);
    this.hold(() => this.ui.crew(v.players, { me: this.s.me, driver: v.driver, phase: v.phase, votes: v.votes.driver, still: Math.abs(v.truck.speed) < 0.8, asked: this.asked, vote: (who) => this.s.command({ t: 'vote', what: 'driver', who }), swap: (who) => { this.s.command({ t: 'vote', what: 'swap', who }); back(); }, back }));
  }
  private pickKey(v: View) { return JSON.stringify([v.votes.driver, v.driver, v.phase, v.players.map((p) => [p.id, p.on]), Math.abs(v.truck.speed) < 0.8]); }
  /** Neue Runde vom Server übernehmen, Fenster aktuell halten */
  private netFrame() {
    const n = this.net; if (!n) return; if (n.next && !this.busyLoad) return this.wipe(() => { n.take(); this.trial = null; this.enter(n); if (n.settle && n.view.phase === 'home') this.settle(n.settle); });
    if (this.ui.open === 'crew') { const v = n.view, k = this.pickKey(v); if (k !== this.picks) { if (v.phase === 'prep' && this.asked && majority(v)) { this.asked = false; this.ui.close(); this.ctl.grab(); } else this.crewPanel(); } }
    this.hud.net(n.state, n.ping);
  }
  private asked = false;
  settings() { this.ui.settings(this.store.opt, (k) => { this.store.options(); this.apply(); if (k === 'voice') this.audio.speak('ja', this.store.opt.temper); if (k === 'sfx' || k === 'master') this.audio.ui('ok'); }, () => this.again(), this.s.online ? undefined : { reset: () => { this.store.reset(); this.title = true; this.heist('smalltown'); } }); }
  station(id: string) {
    const back = () => { this.ui.close(); this.ctl.grab(); }, lead = this.s.online && !this.s.leader ? 'Die Raumleitung entscheidet.' : undefined;
    this.hold(() => { if (id === 'werkstatt') this.ui.workshop(this.career, { lead, back, now: () => this.career, test: (u) => this.goHome(null, u), buy: (u) => this.purchase(u) }); else if (id === 'karte') this.ui.board(this.career, { lead, back, ready: READY, go: (m) => this.heist(m), vehicle: (n) => { if (this.net) return this.lead({ a: 'vehicle', id: n }); this.store.career.vehicle = n; this.save(true); const w = (this.s as LocalSession).world; if (w) this.revehicle = true; } }); else this.ui.vault(this.career, { back, crew: this.s.code || undefined }); });
  }
  revehicle = false; turnTo: number | null = null;
  /** Überblick beim Start eines Überfalls, bis sich jemand bewegt */
  place = false;
  purchase(u: UpgradeId) { if (this.net) { const c = structuredClone(this.career), r = buy(c, u); if (r === 'ok') { this.net.lead({ a: 'buy', id: u }); this.net.career = c; if (u === 'mill') this.audio.hiss(500, 2.4, 0.5, { to: 1500 }); } return r; } const c = this.store.career, r = buy(c, u); if (r === 'ok') { this.store.save(null); const w = (this.s as LocalSession).world; w.o.upgrades = [...c.upgrades]; this.s.view = { ...this.s.view, upgrades: w.o.upgrades }; this.homeInfo(); this.stage.recar(this.s.view); if (u === 'mill') this.audio.hiss(500, 2.4, 0.5, { to: 1500 }); } return r; }

  // ---------------------------------------------------------------- Ablauf
  save(force = false) { if (!this.s || this.s.online || this.testing) return; if (!force && this.saveT > 0) return; this.saveT = 2; const s = this.s as LocalSession, p = s.world.phase; this.store.save(p === 'home' || p === 'end' ? null : s.world.save()); }
  view() { const v = this.s.view, seat = v.players.find((p) => p.id === this.s.me)?.mode === 'seat'; return { yaw: seat ? this.ctl.look : this.ctl.yaw, pitch: this.ctl.pitch, back: seat && this.ctl.is('hinten') }; }
  event(e: Ev, v: View) {
    this.guide.event(e.k); if (e.k === 'end') { this.result = v.result; this.endT = 0; if (!this.s.online && v.result && !this.testing) { book(this.store.career, v.result); this.store.save(null); } this.ctl.release(); this.ctl.clear(); }
    if (this.net && e.k === 'fahrerwahl' && !this.ui.open) { this.asked = true; this.crewPanel(); } if (this.net && e.k === 'driver' && v.players.length > 1) this.hud.note(e.who === this.s.me ? 'Du fährst' : `${v.players.find((p) => p.id === e.who)?.name ?? 'Jemand'} fährt`); if (this.net && e.k === 'swapask' && e.who !== this.s.me && (e.s === this.s.me || v.driver === this.s.me)) this.hud.note(`${v.players.find((p) => p.id === e.who)?.name ?? 'Jemand'} möchte tauschen`, 'Menü, «Crew und Fahrersitz»');
    if (e.k === 'station' && e.who === this.s.me) this.station(e.s!); if (e.k === 'leave' && this.trial) { this.trial = null; this.goHome(null); }
  }
  hint(v: View): Hint | null {
    if (v.phase !== 'home') return this.guide.next(v, MAPS[v.map], this.s.me); const c = this.career, st = (id: string) => MAPS.home.stations!.find((x) => x.id === id)!.p, up = (p: number[]): [number, number, number] => [p[0], p[1] + 2.4, p[2]];
    if (workshopOpen(c) && !c.upgrades.length && c.balance >= 6000) return { id: 'h-werk', text: 'Die Werkstatt hat offen', p: up(st('werkstatt')) }; if (c.upgrades.includes('buckle2') && !c.upgrades.includes('mill') && c.balance >= 8000) return { id: 'h-muehle', text: 'Mühle reparieren', p: up(st('werkstatt')) };
    if (downtownOpen(c) && READY.includes('downtown') && !c.records.downtown) return { id: 'h-down', text: 'Downtown planen', p: up(st('karte')) }; return { id: 'h-karte', text: 'Nächsten Überfall planen', p: up(st('karte')) };
  }
  private act(v: View, dt: number) {
    const c = this.ctl, me = v.players.find((p) => p.id === this.s.me), cmd = (x: Parameters<Session['command']>[0]) => this.s.command(x), foot = me?.mode !== 'seat';
    if (c.hit('pause') && !this.ui.open) return this.pause(); if (this.ui.open) { if (c.hit('pause') || (c.pad && c.hit('hupe'))) this.ui.backFn?.(); if (c.pad) { if (c.hit('handeln')) (document.activeElement as HTMLElement)?.click(); if (c.hit('aufrichten')) this.ui.move(-1); if (c.hit('weg')) this.ui.move(1); } return; }
    if (v.phase === 'decide') { this.decideT += dt; if (this.decideT > 0.6) { const b = [...this.hud.q.wahl.querySelectorAll('button')], i = b.indexOf(document.activeElement as HTMLButtonElement), x = c.ax[0]; if (c.hit('links') || x < -0.6) b[0].focus(); if (c.hit('rechts') || x > 0.6) b[1].focus(); if (c.hit('handeln')) (b[i] ?? b[0]).click(); } return; }
    if (v.phase === 'end') { if (this.endT > 0.9 && (c.hit('handeln') || c.hit('sprung'))) this.endT = 9; return; }
    if (c.hit('handeln')) cmd({ t: 'interact' });
    if (foot && (v.phase === 'prep' || v.phase === 'flow')) { if (c.hit('muenze')) cmd({ t: 'toss' }); if (c.hit('naechstes')) cmd({ t: 'tool', d: 1 }); if (c.hit('voriges')) cmd({ t: 'tool', d: -1 }); if (c.hit('drehen')) cmd({ t: 'rotate' }); if (c.hit('weg')) cmd({ t: 'undo' }); }
    if (v.phase === 'drive') { if (me?.seat === 0 && c.hit('aufrichten') && this.stuck > 0.8) { cmd({ t: 'upright' }); this.stuck = 0; } if (me && me.seat > 0 && c.hit('markieren')) { const f = fork(MAPS[v.map], v); if (f) { const l = [...f.roads.map((r) => r.id), null], i = l.indexOf(v.mark); cmd({ t: 'mark', road: l[(i + 1) % l.length] }); } } }
  }
  private assist(v: View) { if (!v.nav) return 0; const q = new THREE.Quaternion(...v.truck.q), f = new THREE.Vector3(0, 0, -1).applyQuaternion(q), dx = v.nav.p[0] - v.truck.p[0], dz = v.nav.p[2] - v.truck.p[2]; return v.truck.speed > 1.5 ? clamp(-angDiff(yawTo(dx, dz), Math.atan2(-f.x, -f.z)) * 1.5, -0.6, 0.6) : 0; }
  private change(v: View) {
    const was = this.phase; this.phase = v.phase; if (v.phase === 'decide') { this.decideT = 0; this.ctl.latch(); this.ctl.release(); } if (v.phase === 'board') { this.ctl.latch(); this.ctl.grab(); } if (v.phase === 'drive' && was === 'board') this.ctl.latch(); if (v.phase === 'prep' && was === 'end') this.guide = new Guide();
    if (v.phase === 'drive') { const c = this.ctl, L = (a: Act) => c.label(a), me = v.players.find((p) => p.id === this.s.me); if (this.tips < 3) this.hud.tip(me?.seat ? [[`${L('links')}|${L('rechts')}`, 'Bordwand stützen'], [L('sauger'), 'Haufen einsaugen'], [L('markieren'), 'Abzweigung zeigen']] : c.device === 'pad' ? [['RT', 'Gas'], ['LT', 'Bremse'], ['A', 'Handbremse'], ['RB', 'Sauger'], ['Y', 'Nach hinten']] : [[`${L('vor')}|${L('zurueck')}`, 'Gas und Bremse'], [`${L('links')}|${L('rechts')}`, 'Lenken'], [L('sprung'), 'Handbremse'], [L('sauger'), 'Sauger'], [L('hinten'), 'Nach hinten']], 9); this.tips++; }
    if (v.phase === 'flow' && was === 'prep') { const me = v.players.find((p) => p.id === this.s.me), m = MAPS[v.map].mouths[v.route].p; if (me) this.turnTo = yawTo(m[0] * 0.6 - me.p[0], m[2] * 0.6 - me.p[2]); }
    if (v.phase === 'flow' && this.tips < 3) this.hud.tip([[this.ctl.label('kelle'), 'Kelle: halten dichtet ab, tippen schlägt'], [this.ctl.label('werkzeug'), 'Reparieren'], [this.ctl.label('sprung'), 'Surfen']], 8);
  }
  loop() { this.last = performance.now(); const f = (n: number) => { this.raf = requestAnimationFrame(f); this.frame(n); }; this.raf = requestAnimationFrame(f); }
  frame(now: number) {
    const real = (now - this.last) / 1000, dt = clamp(real, 0.001, 0.1); this.last = now; if (this.stats) this.stats.push(real * 1000); this.frames++; if (!this.s.ready) return;
    const c = this.ctl; let v = this.s.view; c.active = !this.ui.open && v.phase !== 'decide'; c.poll(dt); this.act(v, dt); const me = v.players.find((p) => p.id === this.s.me), seat = me?.mode === 'seat' ? me.seat : -1; c.active = !this.ui.open && v.phase !== 'decide'; if (!this.s.paused || this.s.online) this.s.input(c.input(seat, dt, this.store.opt.assist && seat === 0 ? this.assist(v) : 0));
    if (this.turnTo !== null) { const d = angDiff(this.turnTo, c.yaw); if (Math.abs(d) < 0.05 || Math.hypot(c.ax[2], c.ax[3]) > 0.3 || c.moved && Math.abs(d) < 0.4) this.turnTo = null; else c.yaw += d * (1 - Math.exp(-dt * 3.2)); }
    if ((this.title || this.place) && !this.ui.open && (c.moved || c.hit('muenze') || c.hit('handeln') || Math.hypot(c.ax[2], c.ax[3]) > 0.3 || v.phase !== 'prep' && v.phase !== 'home')) { this.title = this.place = false; if (v.map !== 'home') this.stage.rig.focus = null; } const ev = this.s.update(dt); this.netFrame(); v = this.s.view; if (v.phase !== this.phase) this.change(v);
    for (const e of ev) { this.audio.event(e, v); this.stage.handle(e, v); this.hud.event(e, v, this.stage); this.event(e, v); }
    if (this.revehicle && !this.ui.open) { this.revehicle = false; this.goHome(null); }
    const q = v.truck.q, upY = 1 - 2 * (q[0] * q[0] + q[2] * q[2]); if (this.frames % 12 === 0) this.ditch = v.phase === 'drive' && inDitch(MAPS[v.map].roads, v.truck.p); this.stuck = v.phase === 'drive' && v.pt > 3 && (this.ditch || (Math.abs(v.truck.speed) < 1.2 && (upY < 0.55 || c.is('vor') || c.is('zurueck') || this.stuck > 1.6))) ? this.stuck + dt : 0;
    this.stage.frame(v, this.s.paused ? Math.min(dt, 0.05) * 0.4 : dt, this.view()); const pr = v.phase === 'drive' ? (seat === 0 && this.stuck > 1.6 ? { id: 'upright', text: upY < 0.55 ? 'Aufrichten, Ladung bleibt wie sie ist' : 'Zurück auf die Strasse, Ladung bleibt' } : null) : (me?.prompt ?? null);
    this.hud.update(v, this.s.me, this.hint(v), this.stage, c, dt, { title: this.title && !this.ui.open, place: this.place && !this.ui.open, busy: !!this.ui.open, home: v.phase === 'home' && seat < 0 ? { balance: this.career.balance } : undefined, online: this.s.online, room: this.net?.code, prompt: pr }); this.touch.update(v, this.s.me, !!this.ui.open); this.hud.on('menuk', !this.ui.open && v.phase !== 'end');
    this.pace(real * 1000); this.stage.draw(); const cam = this.stage.rig.cam, d = this.stage.rig.look.clone().sub(cam.position); this.audio.frame(v, dt, cam.position.toArray(), Math.atan2(-d.x, -d.z), c.is('vor') ? 1 : 0, this.s.paused); this.saveT -= dt; this.save(); this.end(v, dt);
  }
  private end(v: View, dt: number) {
    if (this.endT < 0 || !this.result || this.ui.open) return; this.endT += dt; if (this.endT < 2.8) return; const r = this.result; this.endT = -1; if (this.testing) return this.hold(() => this.ui.result(r, this.career, { again: () => location.reload(), free: true, fresh: false, crew: false }));
    if (this.s.online && r.kind === 'paid') return;
    if (this.s.online) return this.hold(() => this.ui.result(r, this.career, { again: () => this.heist(r.map), home: () => this.goHome(null), free: true, fresh: false, crew: true, wait: this.s.leader ? undefined : 'Die Raumleitung wählt, wie es weitergeht.' }));
    if (r.kind === 'paid') this.goHome(r); else this.hold(() => this.ui.result(r, this.career, { again: () => this.heist(r.map), home: () => this.goHome(null), free: true, fresh: false, crew: false })); void v;
  }
  /** Auflösung an die Rechenzeit anpassen, nie die Simulation */
  private pace(ms: number) { if (ms > 250 || this.testing) return; this.ema += (ms - this.ema) * 0.05; this.slowT += ms; if (this.slowT < 1500) return; this.slowT = 0; const s = this.stage, o = s.scale; if (this.ema > 21) s.scale = Math.max(0.55, s.scale * 0.86); else if (this.ema < 13.5 && s.scale < 1) s.scale = Math.min(1, s.scale * 1.08); if (o !== s.scale) s.resize(); }
}
