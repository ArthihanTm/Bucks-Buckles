import { BUILD, DAMAGE, DT, HEIST, MONEY, PILES, POLICE, SIDEBOARDS, VEHICLES, WALK, type MapId, type SurfaceId, type UpgradeId, type VehicleId } from '../config';
import { add, angDiff, clamp, cross, dist2, dot, fwd, len, mul, norm, r2, r3, rot, sub, v3, xyz, yawQ, yawTo, type Q4, type V3 } from '../core/math';
import { Rng } from '../core/rng';
import { Cargo, sacksFor } from './cargo';
import { Piece, freeBoard } from './chute';
import { ContactTracker, pctOf, split } from './damage';
import { Ledger } from './ledger';
import { MAPS } from './maps';
import { findPath, inDitch, nearest, onDeck, onRoad } from './maps/roads';
import type { MapDef, ObstacleDef, PieceDef, Road } from './maps/types';
import { Chaser, Traffic } from './npc';
import { GROUPS, RAPIER } from './phys';
import { addObstacle, buildStatic, groundAt, removeObstacle, type StaticWorld } from './terrain';
import { TOOLS, idle, type CarView, type Cmd, type Ev, type Input, type Phase, type PlayerView, type Result, type Tool, type View } from './types';
import { Vehicle, type DriveInput } from './vehicle';

interface Group { id: number; value: number; body: RAPIER.RigidBody; age: number; still: number }
export interface Pile { id: number; value: number; p: V3; v: V3; age: number; down: boolean; armed: boolean; pulled: boolean }
export interface Player {
  id: string; name: string; temper: number; body: RAPIER.RigidBody; col: RAPIER.Collider; v: V3; yaw: number; mode: 'foot' | 'surf' | 'slide' | 'seat'; seat: number; ground: boolean; coyote: number;
  tool: Tool; use: number; prevUse: boolean; useT: number; kelleT: number; prevKelle: boolean; sealing: string; twist: number; ghost: PieceDef | null; target: string;
  surf: RAPIER.RigidBody | null; surfV: V3; slideT: number; prevJump: boolean; suck: number; suckAim: number; brace: number; braceT: number; braceSide: number; on: boolean; input: Input; still: number; manual: number;
}
export interface WorldOpts { map: MapId; seed: number; upgrades: UpgradeId[]; vehicle: VehicleId; run: string; balance?: number }

export class World {
  w: RAPIER.World; q = new RAPIER.EventQueue(true);
  map: MapDef; st: StaticWorld; rng: Rng; led = new Ledger();
  t = 0; tick = 0; phase: Phase; pt = 0;
  pieces: Piece[] = []; byId = new Map<string, Piece>(); undoStack: { id: string; free?: boolean; from?: string }[] = []; nextFree = 1;
  boards: number; sources: Record<string, number> = {};
  route: 'A' | 'B' = 'A';
  groups: Group[] = []; nextGroup = 1;
  coin: { body: RAPIER.RigidBody | null; from: V3; t: number; still: number } | null = null;
  coinState: View['coinState'] = 'none'; coinHits = 0; coinThrown = 0; wobble = false;
  release: { left: number; rate: number; acc: number; tail: number; which: 'main' | 'bonus'; delay: number } | null = null;
  bonusTaken = false;
  truck: Vehicle; cargo = new Cargo(); hits = new ContactTracker();
  piles: Pile[] = []; nextPile = 1;
  chasers: Chaser[] = []; traffic: Traffic[] = [];
  arrest = 0; events: Ev[] = []; players: Player[] = [];
  votes = { flee: new Set<string>(), bonus: new Set<string>(), driver: new Map<string, string>() }; driver = '';
  stats = { thrown: 0, back: 0, worst: 0, worstBy: '', hits: 0, loaded: 0 };
  result: Result | null = null; mark: string | null = null; swap: Set<string> = new Set();
  controller: RAPIER.KinematicCharacterController; signT = 0; driverGone = 0; rescued = false; lastDrive: DriveInput = { throttle: 0, brake: 0, steer: 0, hand: false };
  solo = true; assist = false; balance = 0; lapTruck: Vehicle | null = null;

  constructor(readonly o: WorldOpts) {
    this.w = new RAPIER.World({ x: 0, y: -9.81, z: 0 }); this.w.timestep = DT;
    this.map = MAPS[o.map]; this.rng = new Rng(o.seed); this.balance = o.balance ?? 0;
    this.st = buildStatic(this.w, this.map, o.upgrades);
    for (const d of this.map.pieces) this.addPiece(d);
    const T = this.map.truck, back = o.vehicle === 'van' && o.map !== 'home' ? rot(yawQ(T.yaw), [0, 0, 0.2]) : [0, 0, 0] as V3; // der Van steht mit der Ladeöffnung unter der Rinne
    this.truck = new Vehicle(this.w, o.vehicle, add(T.p, back), T.yaw, this.rimExtra); this.cargo.fit(this.truck.spec.bed, this.truck.spec.bed.rim + this.rimExtra);
    this.phase = o.map === 'home' ? 'home' : 'prep';
    this.controller = this.w.createCharacterController(0.03);
    this.controller.enableAutostep(0.45, 0.2, false); this.controller.enableSnapToGround(0.35); this.controller.setMaxSlopeClimbAngle(0.95); this.controller.setMinSlopeSlideAngle(1.0); this.controller.setSlideEnabled(true);
    // wechselnde, aber reproduzierbare Bretteranordnung
    this.cones = this.map.obstacles.filter((x) => x.kind === 'cone'); this.boards = this.map.boards ?? BUILD.startBoards; if (o.map !== 'home' && o.seed > 3 && o.seed % 3 === 1) this.boards++;
    this.w.step(this.q);
  }
  get rimExtra() { return this.o.vehicle === 'pickup' && this.has('sideboards') ? SIDEBOARDS.rimExtra : 0; }
  has(u: UpgradeId) { return this.o.upgrades.includes(u); }
  open(r: Road) { return !r.needs || this.has(r.needs); }
  get cap() {
    const s = VEHICLES[this.o.vehicle], hi = this.o.vehicle === 'pickup' && this.has('sideboards');
    return { nominal: hi ? SIDEBOARDS.nominal : s.nominal, max: hi ? SIDEBOARDS.max : s.max, strap: this.has('buckle2') ? MONEY.strapSecond : MONEY.strapBase };
  }
  ev(k: string, e: Omit<Ev, 'k'> = {}) { this.events.push({ k, ...e }); }
  private addPiece(d: PieceDef, free = false) { const p = new Piece(d); p.free = free; if (free) p.state = 'built'; this.pieces.push(p); this.byId.set(d.id, p); if (d.link) this.byId.get(d.link)!.linked.push(p); p.sync(this.w); return p; }
  surfaceOf = (h: number, x: number, z: number): SurfaceId => this.st.surfaces.get(h) ?? this.map.ground(x, z);

  // ---------------------------------------------------------------- Spieler
  addPlayer(id: string, name = 'Biber', temper = this.players.length % 4): Player {
    const i = this.players.length, s = this.map.spawn, p: V3 = [s[0] + (i % 2) * 1.6, s[1] + 0.4, s[2] + Math.floor(i / 2) * 1.6 + (i % 2) * 0.4];
    const body = this.w.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased().setTranslation(...p));
    const col = this.w.createCollider(RAPIER.ColliderDesc.capsule(WALK.half, WALK.radius).setCollisionGroups(GROUPS.player).setActiveCollisionTypes(0 as RAPIER.ActiveCollisionTypes), body);
    const pl: Player = { id, name, temper, body, col, v: [0, 0, 0], yaw: (this.map.id === 'home' ? this.map.spawnYaw : Math.PI + 0.3), mode: 'foot', seat: -1, ground: false, coyote: 0, tool: 'rinne', use: 0, prevUse: false, useT: 0, kelleT: 0, prevKelle: false, sealing: '', twist: 0, ghost: null, target: '', surf: null, surfV: [0, 0, 0], slideT: 0, prevJump: false, suck: 0, suckAim: 0, brace: 0, braceT: 9, braceSide: 0, on: true, input: { ...idle(), yaw: this.map.spawnYaw }, still: 0, manual: 0 };
    this.players.push(pl); if (!this.driver) this.driver = id;
    if (this.phase === 'board' || this.phase === 'drive') this.hop(pl);
    return pl;
  }
  pos(p: Player): V3 { if (p.mode === 'seat') return this.truck.toWorld(this.seatPos(p.seat)); const t = p.body.translation(); return [t.x, t.y - WALK.half - WALK.radius, t.z]; }
  seatPos(i: number): V3 { return this.o.vehicle === 'van' ? ([[-0.45, 1.1, -1.5], [0.45, 1.1, -1.5], [-1.45, 1.0, 0.3], [1.45, 1.0, 0.6]] as V3[])[i] : ([[-0.44, 1.02, -0.62], [0.44, 1.02, -0.62], [-1.32, 1.0, 0.5], [1.32, 1.0, 0.9]] as V3[])[i]; }
  player(id: string) { return this.players.find((p) => p.id === id); }
  active() { return this.players.filter((p) => p.on); }
  /** freien Platz suchen, wer schon sitzt, bleibt sitzen */
  private hop(p: Player) { if (p.mode === 'seat') return; for (let i = 0; i < 4; i++) if (!this.players.some((x) => x !== p && x.mode === 'seat' && x.seat === i)) { this.seat(p, i); if (i === 0) this.driver = p.id; return; } }
  /** Verbindung weg oder wieder da. Der Biber behält Namen, Platz und Stimme. */
  setOn(id: string, on: boolean) {
    const p = this.player(id); if (!p || p.on === on) return; p.on = on; p.input = { ...idle(), yaw: p.yaw }; this.swap.clear();
    if (on) { if (this.phase === 'board' || this.phase === 'drive') this.hop(p); if (id === this.driver && this.phase === 'drive' && this.driverGone > 0) { this.driverGone = 0; this.graceUsed = true; } return; }
    p.ghost = null; p.target = ''; p.suck = 0; p.brace = 0; this.votes.driver.delete(id); this.votes.flee.delete(id); this.votes.bonus.delete(id); for (const q of this.pieces) if (q.hold === id) q.hold = '';
    if (id === this.driver && this.phase !== 'drive' && this.phase !== 'board') this.driver = this.active()[0]?.id ?? id;
    if (this.phase === 'home' && p.mode === 'seat') this.unseat(p); if (this.phase === 'decide' && this.active().length) this.tally();
  }
  /** Platz einer Person freigeben, die nicht mehr dabei ist (nur ausserhalb der Fahrt) */
  forget(id: string) { const p = this.player(id); if (!p || p.on || this.phase === 'drive' || this.phase === 'board') return; this.endSurf(p); this.w.removeRigidBody(p.body); this.players = this.players.filter((x) => x !== p); if (this.driver === id) this.driver = this.active()[0]?.id ?? ''; }
  /** Haben sich alle vor dem ersten Tresor auf jemanden am Steuer geeinigt? */
  agreed() { const on = this.active(); if (on.length < 2) return true; const n = new Map<string, number>(); for (const [a, b] of this.votes.driver) if (this.player(a)?.on && this.player(b)?.on) n.set(b, (n.get(b) ?? 0) + 1); return [...n.values()].some((k) => k * 2 > on.length); }

  // ---------------------------------------------------------------- Befehle
  command(id: string, c: Cmd) {
    const p = this.player(id); if (!p) return;
    switch (c.t) {
      case 'toss': return this.toss(p);
      case 'tool': p.tool = TOOLS[(TOOLS.indexOf(p.tool) + c.d + TOOLS.length) % TOOLS.length]; p.manual = 6; p.twist = 0; return this.ev('tool', { who: id, s: p.tool });
      case 'rotate': p.twist = (p.twist + 1) % 24; p.manual = 6; return this.ev('tick', { who: id });
      case 'undo': return this.undo();
      case 'reset': return this.resetBuild();
      case 'interact': return this.interact(p);
      case 'flee': case 'bonus': return this.vote(id, c.t);
      case 'upright': if (this.phase === 'drive' && id === this.driver) this.upright(); return;
      case 'mark': this.mark = c.road; if (c.road) this.ev('mark', { who: id, s: c.road }); return;
      case 'temper': p.temper = clamp(Math.round(c.v), 0, 3); return;
      case 'vote':
        if (c.what === 'driver' && this.phase !== 'drive' && this.phase !== 'board') {
          this.votes.driver.set(id, c.who); const n = [...this.votes.driver.values()].filter((v) => v === c.who).length;
          if (this.player(c.who)?.on && n * 2 > this.active().length) { this.driver = c.who; this.ev('driver', { who: c.who }); }
        } else if (c.what === 'swap' && this.phase === 'drive' && Math.abs(this.truck.speed) < 0.8 && this.player(c.who)?.on) {
          if (id !== this.driver && c.who !== this.driver) return; this.swap.add(`${id}>${c.who}`);
          const other = id === this.driver ? c.who : id;
          if ((id === this.driver || c.who === this.driver) && this.swap.has(`${other}>${this.driver}`) && this.swap.has(`${this.driver}>${other}`)) this.setDriver(other); else this.ev('swapask', { who: id, s: c.who });
        }
        return;
      case 'leave': if (this.phase === 'home' && p.mode === 'seat') this.unseat(p); return;
    }
  }
  setDriver(id: string) {
    const a = this.player(this.driver), b = this.player(id); if (!b) return;
    if (a && a !== b) { const s = a.seat; a.seat = b.seat; b.seat = s; }
    this.driver = id; this.swap.clear(); this.ev('driver', { who: id });
  }
  private vote(id: string, what: 'flee' | 'bonus') {
    if (this.phase !== 'decide') return;
    if (what === 'bonus' && this.bonusTaken) return;
    const o = what === 'flee' ? 'bonus' : 'flee'; this.votes[o].delete(id); this.votes[what].add(id);
    this.ev('vote', { who: id, s: what }); this.tally();
  }
  private tally() {
    const act = this.active(); if (!this.bonusTaken && act.every((p) => this.votes.bonus.has(p.id))) return this.openVault('bonus');
    // Uneinigkeit: Sobald alle abgestimmt haben und nicht alle mehr wollen, wird gefahren.
    if (act.every((p) => this.votes.flee.has(p.id) || this.votes.bonus.has(p.id))) this.board();
  }

  // ---------------------------------------------------------------- Aufbau
  slotState(id: string) { return this.byId.get(id)?.state; }
  private source(p: V3) {
    let best: { id: string; d: number } | null = null;
    for (const s of this.map.sources) { if ((this.sources[s.id] ?? 0) >= 1) continue; const d = len(sub(p, s.p)); if (d < s.radius + 0.6 && (!best || d < best.d)) best = { id: s.id, d }; }
    return best;
  }
  /** nächste offene oder gebrochene Stelle in Reichweite */
  private openSpot(p: V3, reach: number, leak = false) {
    let best: { p: Piece; d: number } | null = null;
    for (const q of this.pieces) {
      if (q.def.link || q.state === 'built' || (leak && q.def.slot?.kind === 'dig')) continue;
      const d = q.distance([p[0], p[1] + 0.8, p[2]]) - (q.def.slot?.route === this.route || q.state === 'broken' ? 0.6 : 0);
      if (d < reach && (!best || d < best.d)) best = { p: q, d };
    }
    return best;
  }
  private useTool(p: Player) {
    const at = this.pos(p), tgt = p.target;
    if (tgt.startsWith('slot:')) {
      const q = this.byId.get(tgt.slice(5))!, k = q.def.slot?.kind;
      if (k === 'dig' && q.state === 'open') {
        q.prog += 1 / BUILD.digHits; this.ev('dig', { p: q.mid, who: p.id });
        if (q.prog >= 0.99) { q.state = 'built'; q.sync(this.w); this.undoStack.push({ id: q.def.id }); this.ev('built', { p: q.mid, s: q.def.id, who: p.id }); }
        return;
      }
      if (this.boards < q.cost) return this.ev('noboards', { who: p.id, p: q.mid });
      const cost = q.cost; this.boards -= cost; q.state = 'built'; q.bend = 0; q.sync(this.w);
      if (this.phase === 'prep') this.undoStack.push({ id: q.def.id });
      return this.ev('built', { p: q.mid, s: q.def.id, who: p.id, n: cost });
    }
    if (tgt.startsWith('src:')) {
      const id = tgt.slice(4), s = this.map.sources.find((x) => x.id === id)!;
      this.sources[id] = Math.min(1, (this.sources[id] ?? 0) + 0.34 / (s.boards > 1 ? 1.4 : 1)); this.ev('gnaw', { p: s.p, who: p.id });
      if (this.sources[id] >= 1) { this.boards += s.boards; removeObstacle(this.w, this.st, id); this.ev('harvest', { p: s.p, s: id, n: s.boards, who: p.id }); this.letOut(id); }
      return;
    }
    if (!p.ghost) { if (p.tool === 'zaehne') this.ev('gnaw', { p: at, who: p.id, n: 0 }); return; }
    if (p.tool !== 'schaufel') { if (this.boards < 1) return this.ev('noboards', { who: p.id, p: p.ghost.a }); this.boards--; }
    const d = { ...p.ghost, id: `frei-${this.nextFree++}` };
    this.addPiece(d, true); this.undoStack.push({ id: d.id, free: true }); this.ev('built', { p: mul(add(d.a, d.b), 0.5), who: p.id, s: d.id, n: d.mat === 'earth' ? 0 : 1 });
  }
  /** Verkehr, der an einer abgebauten Schranke hing */
  private letOut(id: string) { this.map.traffic.forEach((t, i) => { if (t.needs === id) this.traffic.push(new Traffic(this, `auto-${i + 1}`, i)); }); }
  private removeFree(id: string) { const q = this.byId.get(id); if (!q) return; for (const c of q.cols) this.w.removeCollider(c, true); q.cols = []; this.byId.delete(id); this.pieces = this.pieces.filter((x) => x !== q); if (q.def.mat !== 'earth') this.boards++; }
  undo() {
    if (this.phase !== 'prep') return;
    const u = this.undoStack.pop(); if (!u) return;
    if (u.free) this.removeFree(u.id); else { const q = this.byId.get(u.id)!; q.state = 'open'; q.prog = 0; q.sync(this.w); this.boards += q.def.slot!.cost; }
    this.ev('undo');
  }
  resetBuild() { if (this.phase !== 'prep') return; while (this.undoStack.length) this.undo(); this.coinState = 'none'; }
  private ghostFor(p: Player): PieceDef | null {
    if (!(this.phase === 'prep' || this.phase === 'flow') || p.tool === 'zaehne' || p.manual <= 0) return null;
    const at = this.pos(p), yaw = Math.round((p.input.yaw + (p.twist * Math.PI) / 12) / (Math.PI / 24)) * (Math.PI / 24), aim = add(at, mul(fwd(p.input.yaw), 1.9));
    const near = (y: number) => {
      let best: V3 | null = null, bd: number = BUILD.snap;
      for (const q of this.pieces) if (q.def.floor && q.state === 'built') for (const e of [q.def.b, q.def.a]) { const d = dist2(e[0], e[2], aim[0], aim[2]); if (d < bd && Math.abs(e[1] - y) < 2.4) { bd = d; best = e; } }
      return best;
    };
    const g = groundAt(this.w, aim[0], at[1] + 3, aim[2]); if (!g) return null;
    if (p.tool === 'schaufel') {
      const b = add(aim, mul(fwd(yaw), 2.4)), gb = groundAt(this.w, b[0], g.y + 3, b[2]); if (!gb) return null;
      return { id: 'geist', a: [aim[0], g.y + 0.16, aim[2]], b: [b[0], gb.y + 0.12, b[2]], w: 1.3, l: 0.42, r: 0.42, floor: true, mat: 'earth' };
    }
    const e = near(g.y + 1), wall = p.tool === 'wand';
    const a: V3 = e ? add(e, [0, wall ? 0 : -0.14, 0]) : [aim[0], g.y + (wall ? 0.05 : 0.7), aim[2]];
    return freeBoard('geist', a, yaw, wall ? 0 : -0.24, wall);
  }

  // ---------------------------------------------------------------- Probemünze
  toss(p: Player) {
    if (this.phase !== 'prep' || (this.coin && this.coinState === 'air')) return;
    if (this.coin?.body) this.w.removeRigidBody(this.coin.body);
    this.coin = { body: null, from: add(this.pos(p), [0, 1.2, 0]), t: 0, still: 0 }; this.coinState = 'air'; this.coinThrown++; this.wobble = false;
    this.ev('toss', { who: p.id, p: this.coin.from });
  }
  private ball(p: V3, v: V3) {
    const b = this.w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(...p).setLinvel(...v).setLinearDamping(0.1).setAngularDamping(0.1).setGravityScale(2.1));
    this.w.createCollider(RAPIER.ColliderDesc.ball(0.16).setDensity(3).setFriction(0.25).setRestitution(0.18).setCollisionGroups(GROUPS.gold), b);
    return b;
  }
  private inBed(p: V3) {
    const l = this.truck.toLocal(p), b = this.truck.spec.bed;
    return Math.abs(l[0]) < b.x + 0.02 && l[2] > b.z0 - 0.02 && l[2] < b.z1 + 0.02 && l[1] < b.rim + this.rimExtra + 0.12 && l[1] > b.floor - 0.3;
  }
  private stepCoin() {
    const c = this.coin; if (!c) return;
    if (this.coinState === 'air') {
      c.t += DT / 0.85; const m = this.map.mouths[this.route];
      if (c.t >= 1) { c.body = this.ball(m.p, m.v); this.coinState = 'roll'; c.t = 0; this.ev('coinroll', { p: m.p }); }
      return;
    }
    if (this.coinState !== 'roll' || !c.body) return;
    c.t += DT; const p = v3(c.body.translation()), v = len(v3(c.body.linvel()));
    for (const q of this.pieces) if (q.def.weak && this.slotState(q.def.weak) !== 'built' && !this.wobble && q.holds(p)) { this.wobble = true; this.ev('wobble', { p, s: q.def.id }); }
    const br = this.map.barrel;
    if (br && dist2(p[0], p[2], br[0], br[2]) < 0.72 && p[1] < br[1] + 1.4) { this.ev('clang', { p }); this.coinMiss(p); return; }
    if (this.inBed(p)) { this.coinState = 'hit'; this.coinHits++; this.w.removeRigidBody(c.body); c.body = null; this.ev('coinhit', { p }); this.coin = null; return; }
    c.still = v < 0.25 ? c.still + DT : 0;
    if (c.still > 0.8 || c.t > 14 || p[1] < -6 || (this.map.id !== 'home' && p[1] < 0.35)) this.coinMiss(p);
  }
  private coinMiss(p: V3) { this.coinState = 'miss'; this.ev('coinmiss', { p }); }

  // ---------------------------------------------------------------- Goldstrom
  openVault(which: 'main' | 'bonus') {
    const h = HEIST[this.map.id as 'smalltown'][which];
    if (which === 'main' && this.phase !== 'prep') return;
    if (which === 'bonus') { if (this.bonusTaken || this.phase !== 'decide') return; this.bonusTaken = true; }
    this.phase = 'flow'; this.pt = 0; this.votes.flee.clear(); this.votes.bonus.clear();
    if (this.coin?.body) this.w.removeRigidBody(this.coin.body); this.coin = null; if (this.coinState !== 'hit') this.coinState = 'none';
    this.release = { left: h.value, rate: h.value / h.seconds, acc: 0, tail: h.tail, which, delay: 1.3 };
    this.ev('vault', { s: which, p: this.map[which === 'main' ? 'vault' : 'vault2'].p });
  }
  private stepFlow() {
    const r = this.release;
    if (r) {
      if (r.delay > 0) { r.delay -= DT; if (r.delay <= 0) this.ev('burst', { s: r.which, p: this.map.mouths[this.route].p }); }
      else if (r.left > 0) {
        r.acc += r.rate * DT; const gv = MONEY.groupValue[this.map.id];
        while (r.left > 0 && (r.acc >= gv || r.acc >= r.left - 1e-6)) {
          const val = Math.min(gv, r.left); r.left -= val; r.acc -= val; this.led.release(val);
          const m = this.map.mouths[this.route], j = () => this.rng.range(-0.26, 0.26);
          this.groups.push({ id: this.nextGroup++, value: val, body: this.ball([m.p[0] + j(), m.p[1] + j() * 0.6, m.p[2] + j()], [m.v[0] * this.rng.range(0.8, 1.2), 0, m.v[2] * this.rng.range(0.8, 1.2)]), age: 0, still: 0 });
        }
        if (r.left <= 0) this.ev('drained', { s: r.which });
      } else { const a = r.tail; r.tail -= DT; if (a > 3 && r.tail <= 3) this.ev('laststop'); if (r.tail <= 0) this.loadStop(); }
    }
    for (const q of this.pieces) q.load = 0;
    const cap = this.cap;
    for (let i = this.groups.length - 1; i >= 0; i--) {
      const g = this.groups[i], p = v3(g.body.translation()); g.age += DT;
      const vv = g.body.linvel(); g.still = vv.x * vv.x + vv.z * vv.z < 0.04 ? g.still + DT : 0;
      // Kein Betrag bleibt ewig auf einer Bretterkante liegen
      if (g.still > 1.2 && p[1] > 1.9) { g.still = 0; const m = g.body.mass(); g.body.applyImpulse({ x: this.rng.range(-1, 1) * m * 1.6, y: m * 2.4, z: this.rng.range(0, 1) * m * 1.6 }, true); }
      if (this.inBed(p)) {
        if (this.led.aboard + g.value <= cap.max) { this.led.move('flow', 'loose', g.value); const l = this.truck.toLocal(p); this.cargo.drop(l[0], l[2]); this.drop(i); this.ev('load', { p, v: g.value }); continue; }
        const l = this.truck.toLocal(p), o = rot(this.truck.quat, [l[0] < 0 ? -3.2 : 3.2, 3.4, this.rng.range(-1, 2)]); // voll: prallt sichtbar ab
        g.body.setLinvel(xyz(o), true); this.ev('full', { p });
        continue;
      }
      if (p[1] < -8) { this.led.move('flow', 'lost', g.value); this.drop(i); continue; }
      for (const q of this.pieces) if (q.def.weak && q.state === 'built' && q.holds(p)) q.load++;
    }
    for (const q of this.pieces) if (q.def.weak && q.state === 'built') {
      const ok = this.slotState(q.def.weak) === 'built' || !!this.byId.get(q.def.weak)!.hold;
      q.bend = clamp(q.bend + (ok || q.load < BUILD.loadLimit ? -DT / 2 : DT / BUILD.bendSeconds), 0, 1);
      if (q.bend > 0.35 && Math.floor(q.bend * 8) !== Math.floor((q.bend - DT / BUILD.bendSeconds) * 8)) this.ev('creak', { p: q.mid });
      if (q.bend >= 1) { q.state = 'broken'; q.sync(this.w); this.ev('break', { p: q.mid, s: q.def.id }); }
    }
  }
  private drop(i: number) { this.w.removeRigidBody(this.groups[i].body); this.groups.splice(i, 1); }
  private loadStop() {
    let left = 0; while (this.groups.length) { left += this.groups[0].value; this.led.move('flow', 'lost', this.groups[0].value); this.drop(0); }
    const which = this.release!.which; this.release = null; this.pt = 0;
    this.ev('loadstop', { v: left, s: which });
    if (which === 'bonus') return this.led.aboard > 0 ? this.board() : this.finish('empty');
    if (this.led.aboard <= 0) return this.finish('empty');
    this.phase = 'decide';
  }
  /** noch aufnehmbarer Anteil des Bonus */
  get bonusFits() { return Math.min(HEIST[this.map.id as 'smalltown']?.bonus.value ?? 0, this.cap.max - this.led.aboard); }

  // ---------------------------------------------------------------- Abfahrt
  board() {
    if (this.phase !== 'decide' && this.phase !== 'flow') return;
    const n = Math.min(this.cap.strap, this.led.b.loose); this.led.move('loose', 'strapped', n); this.stats.loaded = this.led.aboard;
    this.phase = 'board'; this.pt = 0; this.seatAll(); this.ev('strap', { v: n, p: this.truck.toWorld([0, 1.4, 0.8]) });
    for (const p of this.pieces) p.hold = '';
  }
  seatAll() {
    const on = this.active(), d = on.find((p) => p.id === this.driver) ?? on[0]; if (!d) return; this.driver = d.id;
    let s = 1; for (const p of on) { this.seat(p, p === d ? 0 : s++); }
  }
  private seat(p: Player, i: number) { this.endSurf(p); p.mode = 'seat'; p.seat = i; p.v = [0, 0, 0]; p.ghost = null; p.target = ''; p.col.setEnabled(false); }
  /** Übungsrunde im Hof: immer dieselbe Ladung, die nichts wert ist */
  practice() { this.led = new Ledger(); const n = Math.min(18000, this.cap.max), s = Math.min(n, this.cap.strap); this.led.release(n); this.led.move('flow', 'loose', n - s); this.led.move('flow', 'strapped', s); this.stats = { thrown: 0, back: 0, worst: 0, worstBy: '', hits: 0, loaded: n }; this.lap = { t: 0, far: false, go: false }; this.hits = new ContactTracker(); this.cargo.level(); }
  lap = { t: 0, far: false, go: false };
  /** direkt am Steuer beginnen, für die Proberunde vor einem Kauf */
  lapStart(id: string) { const p = this.player(id); if (!p || this.phase !== 'home') return; this.driver = id; this.seat(p, 0); this.practice(); }
  private stepLap() {
    const l = this.lap, p = this.truck.pos; if (Math.abs(this.truck.speed) > 1) l.go = true; if (l.go) l.t += DT; if (p[2] < -36) l.far = true;
    if (l.far && dist2(p[0], p[2], 0, 13) < 5) { this.ev('lap', { v: r2(l.t), n: this.stats.thrown - this.stats.back }); this.practice(); }
  }
  private unseat(p: Player) { this.led = new Ledger(); this.piles = []; const q = this.truck.toWorld([-2, 0.6, -0.4]); p.mode = 'foot'; p.seat = -1; p.col.setEnabled(true); p.body.setTranslation({ x: q[0], y: q[1] + 1, z: q[2] }, true); this.truck.body.setLinvel({ x: 0, y: 0, z: 0 }, true); this.ev('leave', { who: p.id }); }
  private startDrive() {
    this.phase = 'drive'; this.pt = 0; this.ev('drive');
    const lv = HEIST[this.map.id as 'smalltown'].police + (this.bonusTaken ? 1 : 0);
    for (let i = 0; i < Math.min(lv, this.map.police.length); i++) this.chasers.push(new Chaser(this, `streife-${i + 1}`, this.map.police[i], i === 0 ? POLICE.spawnDelay : POLICE.secondDelay + (i - 1) * 9, i));
    if (lv >= 2) for (const o of this.map.obstacles) if (o.group?.startsWith('sperre') && o.kind !== 'cone') addObstacle(this.w, this.st, o);
    this.level = lv;
    this.map.traffic.forEach((t, i) => { if (!t.needs) this.traffic.push(new Traffic(this, `auto-${i + 1}`, i, (this.o.seed * 37 + i * 53) % 60 - 30)); });
  }
  level = 0;
  upright() {
    if (!(this.truck.stuck || Math.abs(this.truck.speed) < 1.2 || inDitch(this.map.roads, this.truck.pos))) return;
    const s = this.truck.safe; this.truck.place(add(s.p, [0, 0.5, 0]), s.yaw); this.cargo.level(); this.hits.upright(); this.rescued = true; this.ev('upright', { p: s.p });
  }
  /** loses Geld fällt auf die Strasse */
  private spill(loss: number, side: number, from: V3, why: string, back = 0) {
    this.cargo.side = side;
    loss = Math.min(loss, this.led.b.loose); if (loss <= 0) return;
    this.led.move('loose', 'road', loss); this.stats.thrown += loss;
    if (loss > this.stats.worst) { this.stats.worst = loss; this.stats.worstBy = why; }
    const right = rot(this.truck.quat, [1, 0, 0]), v = this.truck.vel, parts = split(loss, PILES.max);
    parts.forEach((value, i) => {
      const out = side * (2.6 + i * 0.7), f = this.truck.forward();
      const p = add(this.truck.toWorld([side * 1.35, 1.6, 0.6 + i * 0.7]), [0, 0, 0]);
      this.piles.push({ id: this.nextPile++, value, p, v: [v[0] * (0.42 + i * 0.12) + right[0] * out - f[0] * back, 3.2 + i * 0.4, v[2] * (0.42 + i * 0.12) + right[2] * out - f[2] * back], age: 0, down: false, armed: false, pulled: false });
    });
    this.ev('spill', { p: from, v: loss, s: why, n: side });
  }
  private stepPiles() {
    const tr = this.truck, reach = this.has('sucker') ? PILES.reachWide : PILES.reachBase, q = tr.quat, iq: Q4 = [-q[0], -q[1], -q[2], q[3]], sp = tr.spec;
    const suck = this.active().find((p) => p.mode === 'seat' && p.input.suck);
    for (let i = this.piles.length - 1; i >= 0; i--) {
      const p = this.piles[i]; p.age += DT;
      if (!p.down) {
        p.v[1] -= 14 * DT; const n = add(p.p, mul(p.v, DT)), g = groundAt(this.w, n[0], Math.max(p.p[1], n[1]) + 0.6, n[2]);
        const d = sub(n, p.p), L = len(d);
        const wall = L > 0.02 && this.w.castRay(new RAPIER.Ray(xyz(p.p), xyz(mul(d, 1 / L))), L + 0.3, true, undefined, ((0xffff << 16) | 2) >>> 0, undefined, undefined, (c) => this.st.idOf.has(c.handle));
        if (wall) { p.v[0] *= -0.3; p.v[2] *= -0.3; } else p.p = n;
        if (g && p.p[1] <= g.y + 0.12) { p.p[1] = g.y + 0.1; if (p.v[1] < -3) { p.v[1] *= -0.28; } else p.v[1] = 0; p.v[0] *= 0.86; p.v[2] *= 0.86; if (Math.hypot(p.v[0], p.v[2]) < 0.35 && Math.abs(p.v[1]) < 0.5) { p.down = true; p.v = [0, 0, 0]; } }
      }
      const l = rot(iq, sub(p.p, tr.pos)), dx = Math.max(0, Math.abs(l[0]) - sp.half[0]), dz = Math.max(0, Math.abs(l[2]) - sp.half[2]), d = Math.hypot(dx, dz);
      if (!p.armed && p.age > PILES.armTime && d > PILES.armDistance - 1) p.armed = true;
      p.pulled = false;
      if (p.armed && Math.abs(l[1]) < 3.4 && (this.phase === 'drive' || this.phase === 'home')) {
        const side = l[0] < 0 ? -1 : 1, aim = suck ? (suck.input.aim || side) : 0;
        if (suck && dx <= reach && dz < 1.6 && side === aim) { p.pulled = true; const to = sub(tr.toWorld([side * 0.8, 1.5, 0.9]), p.p), L = len(to); p.p = add(p.p, mul(to, Math.min(1, (16 * DT) / L))); p.down = false; p.v = [0, 0, 0]; if (L < 1.4) { this.collect(i); continue; } }
        else if (d < PILES.driveRadius) { this.collect(i); continue; }
      }
      if (p.age >= PILES.life && !p.pulled) { this.led.move('road', 'lost', p.value); this.piles.splice(i, 1); this.ev('fade', { p: p.p, v: p.value }); }
    }
  }
  private collect(i: number) { const p = this.piles[i]; this.piles.splice(i, 1); this.led.move('road', 'loose', p.value); this.stats.back += p.value; this.ev('back', { p: p.p, v: p.value }); }

  private contacts() {
    const tr = this.truck; let any = false; this.hits.moved(tr.pos[0], tr.pos[2]);
    const best = new Map<string, { kmh: number; p: V3 }>();
    for (const c of tr.colliders) this.w.contactPairsWith(c, (o) => {
      const id = this.st.idOf.get(o.handle); if (!id) return;
      this.w.contactPair(c, o, (m, flip) => {
        const n = m.numSolverContacts(); if (!n) return;
        let touch = false; for (let i = 0; i < m.numContacts(); i++) if (m.contactDist(i) < 0.02) touch = true;
        if (!touch) return;
        const nn = m.normal(), N: V3 = flip ? [-nn.x, -nn.y, -nn.z] : [nn.x, nn.y, nn.z]; if (Math.abs(N[1]) > 0.8) return;
        const sp = m.solverContactPoint(0)!, P: V3 = [sp.x, sp.y, sp.z], ob = o.parent();
        let vb: V3 = [0, 0, 0]; const npc = this.npcVel.get(id); if (npc) vb = npc; else if (ob) vb = v3(ob.linvel());
        const ap = Math.max(0, dot(sub(tr.velAt(P, true), vb), N)) * 3.6, b = best.get(id);
        if (!b || ap > b.kmh) best.set(id, { kmh: ap, p: P });
      });
    });
    for (const [id, h] of best) {
      any = true; const l = tr.toLocal(h.p), side = l[0] < 0 ? -1 : 1, loose = this.led.b.loose;
      const br = this.players.find((p) => p.mode === 'seat' && p.braceT < 0.9 && p.braceSide === side);
      const r = this.hits.touch(id, h.kmh * (this.soft(id) ? DAMAGE.soft : 1), this.t, loose, !!br, [tr.pos[0], tr.pos[2]]);
      if (!r) continue;
      if (r.fresh) this.stats.hits++;
      this.ev('hit', { p: h.p, v: r.loss, s: id, n: r.pct }); if (br && r.loss > 0) this.ev('braced', { who: br.id });
      if (r.loss > 0) this.spill(r.loss, side, h.p, id, 0); else if (loose <= 0 && this.led.b.strapped > 0) this.ev('strapheld', { p: h.p });
      for (const t of this.traffic) if (t.id === id) t.knock();
    }
    this.cones.forEach((o, i) => {
      if (this.down.includes(i) || (o.group && this.level < 2)) return; const l = tr.toLocal(add(o.p, [0, 0.35, 0])); if (Math.abs(l[0]) > 1.32 || Math.abs(l[2]) > 2.95 || Math.abs(l[1]) > 2) return;
      this.down.push(i); any = true; const side = l[0] < 0 ? -1 : 1, r = this.hits.touch(o.id, 5, this.t, this.led.b.loose); this.ev('cone', { p: o.p, n: i, v: tr.horizontalSpeed() }); if (!r) return;
      this.stats.hits++; this.ev('hit', { p: o.p, v: r.loss, s: o.id, n: r.pct }); if (r.loss > 0) this.spill(r.loss, side, o.p, o.id, 0); else if (this.led.b.strapped > 0) this.ev('strapheld', { p: o.p });
    });
    return any;
  }
  /** Büsche und Mais geben nach: derselbe Aufprall wiegt weniger als an Holz oder Stein */
  private soft(id: string) { return !!this.st.obstacles.get(id)?.[0]?.def.soft; }
  /** Leitkegel halten kein Auto auf. Sie fliegen weg und kosten einen leichten Rempler. */
  cones: ObstacleDef[] = []; down: number[] = [];
  npcVel = new Map<string, V3>();

  private stepDrive() {
    const tr = this.truck, d = this.player(this.driver); let inp: DriveInput = { throttle: 0, brake: 0, steer: 0, hand: false };
    const parked = this.phase === 'board' || this.phase === 'end';
    if (this.phase === 'drive' && d?.on) { const i = d.input; inp = { throttle: i.gas, brake: i.brake, steer: i.steer, hand: i.hand }; }
    if (this.phase === 'drive' && !d?.on) { // Fahrerausfall: sicher abbremsen, dann übergeben
      inp = { throttle: 0, brake: tr.speed > 0.5 ? 0.8 : 0, steer: 0, hand: false }; this.driverGone += DT; const next = this.active()[0];
      if (Math.abs(tr.speed) < 0.6 && next) { this.setDriver(next.id); this.driverGone = 0; this.graceUsed = true; }
    }
    this.lastDrive = inp; tr.r = this.led.aboard / this.cap.nominal; tr.loadX = this.cargo.sx; tr.loadZ = this.cargo.sz;
    const safe = tr.safe; tr.step(inp, this.surfaceOf, parked); if (tr.safe !== safe && !onDeck(this.map.roads, tr.safe.p)) tr.safe = safe; // zurück geht es immer auf die Fahrbahn, nie in den Graben
  }
  graceUsed = false;
  private afterDrive() {
    const tr = this.truck, fill = this.led.b.loose / this.cap.max, q = tr.quat, g = rot([-q[0], -q[1], -q[2], q[3]], [0, 9.81, 0]), a = add(tr.accLocal, g), sacks = sacksFor(this.led.b.strapped);
    const lap = this.phase === 'home'; if (this.phase !== 'drive' && !lap) { this.cargo.step(0, 9.81, 0, fill, sacks, DT); return; }
    this.contacts();
    if (tr.flipped) { const r = this.hits.rollover(this.t, this.led.b.loose); if (r) { this.ev('rollover', { p: tr.pos, v: r.loss }); this.spill(r.loss, tr.toLocal(add(tr.pos, [0, 1, 0]))[0] < 0 ? -1 : 1, tr.pos, 'dach'); } }
    else if (tr.up[1] > 0.8) this.hits.upright();
    const sides = this.cargo.step(clamp(a[0], -12, 12), tr.grounded ? a[1] : 0, clamp(a[2], -12, 12), fill, sacks, DT);
    const calm = !this.hits.recent(this.t);
    if (sides && calm) {
      const s = sides === 'left' ? -1 : 1, br = this.players.find((p) => p.mode === 'seat' && p.input.brace === s);
      if (br) this.ev('braced', { who: br.id, n: 1 });
      else { const loss = pctOf(this.led.b.loose, DAMAGE.curveOverflow); this.ev('overflow', { n: s, v: loss }); this.spill(loss, s, tr.toWorld([s * 1.2, 1.5, 1.2]), 'kurve'); }
    }
    if (tr.landed > DAMAGE.landingSpeed && calm && this.landArmed) { this.landArmed = false; const loss = pctOf(this.led.b.loose, DAMAGE.landingOverflow); this.ev('landing', { v: loss, p: tr.pos }); if (this.led.b.loose) this.spill(loss, this.rng.next() < 0.5 ? -1 : 1, tr.pos, 'sprung'); }
    if (tr.landed > 2.4) this.ev('thump', { n: tr.landed });
    if (tr.grounded === 4 && this.cargo.still) this.landArmed = true;
    this.stepPiles();
    if (lap) return this.stepLap();
    if (this.goal()) return; // Einfahrt schlägt Festnahme im selben Schritt
    this.stepArrest();
  }
  private landArmed = true;
  private goal() {
    const g = this.map.gate, l = rot([0, Math.sin(-g.yaw / 2), 0, Math.cos(-g.yaw / 2)], sub(this.truck.pos, g.p)), was = this.gateZ; this.gateZ = l[2];
    if (was === null || !(was > 0 && l[2] <= 0) || Math.abs(l[0]) > g.half || Math.abs(l[1]) > 5) return false;
    this.finish(this.led.aboard > 0 ? 'paid' : 'empty'); return true;
  }
  private gateZ: number | null = null;
  private stepArrest() {
    let near = false; const tp = this.truck.pos;
    for (const c of this.chasers) if (c.car) {
      const d = len(sub(c.car.pos, tp)); if (d > POLICE.arrestDistance) continue;
      if (this.sight(add(c.car.pos, [0, 1.3, 0]), add(tp, [0, 1.3, 0]))) near = true;
    }
    const held = !this.player(this.driver)?.on && !this.graceUsed;
    if (near && this.truck.horizontalSpeed() < POLICE.arrestSpeed && !held) {
      if (this.arrest === 0) this.ev('arrest'); this.arrest += DT;
      if (this.arrest >= POLICE.arrestSeconds) this.finish('busted');
    } else { if (this.arrest > 0.5) this.ev('escaped'); this.arrest = 0; }
  }
  sight(a: V3, b: V3) {
    const d = sub(b, a), L = len(d);
    return !this.w.castRay(new RAPIER.Ray(xyz(a), xyz(mul(d, 1 / L))), L, true, undefined, GROUPS.raySight, undefined, undefined, (c) => { const id = this.st.idOf.get(c.handle); return !id || !(id.startsWith('auto') || id.startsWith('streife')); });
  }
  finish(kind: Result['kind']) {
    if (this.phase === 'end') return;
    const l = this.led; let paid = 0;
    for (const p of this.piles) l.move('road', 'lost', p.value); this.piles = [];
    if (kind === 'paid') { paid = l.aboard; l.move('loose', 'paid', l.b.loose); l.move('strapped', 'paid', l.b.strapped); }
    else { l.move('loose', 'lost', l.b.loose); l.move('strapped', 'lost', l.b.strapped); l.move('flow', 'lost', l.b.flow); while (this.groups.length) this.drop(0); }
    l.check(); this.release = null;
    this.result = { kind, loaded: this.stats.loaded, thrown: this.stats.thrown, back: this.stats.back, paid, worst: this.stats.worst, worstBy: this.stats.worstBy, seconds: Math.round(this.driveT), hits: this.stats.hits, run: this.o.run, clean: this.stats.thrown === 0, map: this.map.id, bonus: this.bonusTaken };
    this.phase = 'end'; this.pt = 0; this.ev('end', { s: kind, v: paid });
  }
  driveT = 0;

  // ---------------------------------------------------------------- zu Fuss, Kelle, Surfen
  private stepPlayer(p: Player) {
    const i = p.input; p.manual = Math.max(0, p.manual - DT); p.useT = Math.max(0, p.useT - DT); p.use = Math.max(0, p.use - DT / 0.32);
    if (p.mode === 'seat') {
      p.yaw = this.truck.yaw; p.suck = i.suck ? Math.min(1, p.suck + DT * 5) : Math.max(0, p.suck - DT * 4);
      p.braceT += DT; if (i.brace && i.brace !== p.braceSide) { p.braceT = 0; } p.braceSide = i.brace; p.brace = i.brace;
      return;
    }
    const at = this.pos(p);
    // Ziel in Reichweite
    p.target = '';
    if (this.phase === 'prep' || this.phase === 'flow') {
      const o = this.openSpot(at, WALK.reach), s = this.source(at);
      if (o && p.manual <= 0) { p.target = `slot:${o.p.def.id}`; p.tool = o.p.def.slot?.kind === 'dig' && o.p.state === 'open' ? 'schaufel' : 'rinne'; }
      else if (s && p.manual <= 0) { p.target = `src:${s.id}`; p.tool = 'zaehne'; }
      p.ghost = p.target ? null : this.ghostFor(p);
      if (i.use && p.useT <= 0) { p.useT = p.target.startsWith('src') || p.tool === 'schaufel' ? 0.42 : 0.3; if (!p.prevUse || p.target.startsWith('src') || p.tool === 'schaufel') { p.use = 1; this.useTool(p); } }
    } else p.ghost = null;
    p.prevUse = i.use;
    // Kelle: halten dichtet ab, antippen schlägt
    let seal = '';
    if (i.kelle && p.mode === 'foot') { p.kelleT += DT; if (p.kelleT > 0.16 && this.phase === 'flow') { const o = this.openSpot(at, WALK.reach + 0.4, true); if (o) seal = o.p.def.id; } }
    else { if (p.prevKelle && p.kelleT < 0.25) this.swat(p, at); p.kelleT = 0; }
    p.prevKelle = i.kelle;
    if (seal !== p.sealing) { const a = this.byId.get(p.sealing), b = this.byId.get(seal); if (a) { a.hold = ''; a.sync(this.w); } if (b && !b.hold) { b.hold = p.id; b.sync(this.w); this.ev('seal', { p: b.mid, who: p.id }); } p.sealing = seal; }
    if (p.mode === 'surf' || p.mode === 'slide') return this.stepSurf(p);
    // Gehen
    const f = fwd(i.yaw), r: V3 = [-f[2], 0, f[0]], m = clamp(Math.hypot(i.mx, i.mz), 0, 1), slow = p.sealing ? 0.25 : 1;
    const want: V3 = m > 0.05 ? mul(norm(add(mul(f, i.mz), mul(r, i.mx))), m * WALK.speed * slow) : [0, 0, 0];
    const acc = WALK.accel * DT * (p.ground ? 1 : 0.35), dv: V3 = [want[0] - p.v[0], 0, want[2] - p.v[2]], L = Math.hypot(dv[0], dv[2]);
    if (L > acc) { dv[0] *= acc / L; dv[2] *= acc / L; }
    p.v[0] += dv[0]; p.v[2] += dv[2];
    if (m > 0.05) p.yaw += clamp(angDiff(yawTo(want[0], want[2]), p.yaw), -14 * DT, 14 * DT);
    const jump = i.jump && !p.prevJump; p.prevJump = i.jump;
    if (jump && this.phase === 'flow' && this.startSurf(p, at)) return;
    p.coyote = p.ground ? 0.1 : p.coyote - DT;
    if (jump && p.coyote > 0) { p.v[1] = WALK.jump; p.coyote = 0; p.ground = false; this.ev('jump', { who: p.id }); }
    p.v[1] -= WALK.gravity * DT;
    this.controller.computeColliderMovement(p.col, xyz(mul(p.v, DT)), undefined, GROUPS.player, (c) => c.parent() !== p.body);
    const mv = this.controller.computedMovement(), was = p.ground; p.ground = this.controller.computedGrounded();
    if (p.ground && p.v[1] < 0) { if (!was && p.v[1] < -5) this.ev('land', { who: p.id, n: -p.v[1] }); p.v[1] = -1; }
    const t = p.body.translation(), n: V3 = [t.x + mv.x, t.y + mv.y, t.z + mv.z];
    if (Math.abs(mv.x) < Math.abs(p.v[0] * DT) * 0.3) p.v[0] *= 0.6; if (Math.abs(mv.z) < Math.abs(p.v[2] * DT) * 0.3) p.v[2] *= 0.6;
    if (n[1] < -12) { const s = this.map.spawn; n[0] = s[0]; n[1] = s[1] + 1; n[2] = s[2]; p.v = [0, 0, 0]; }
    p.body.setNextKinematicTranslation(xyz(n)); p.body.setTranslation(xyz(n), false);
  }
  private near(at: V3, r: number) { return this.groups.filter((g) => { const q = g.body.translation(); return (q.x - at[0]) ** 2 + (q.y - at[1]) ** 2 + (q.z - at[2]) ** 2 < r * r; }); }
  private swat(p: Player, at: V3) {
    const f = fwd(p.input.yaw), c = add(add(at, mul(f, 1)), [0, 0.6, 0]), l = this.near(c, 1.9).slice(0, 12); p.use = 1;
    for (const g of l) { const m = g.body.mass(); g.body.applyImpulse({ x: f[0] * m * 4.6, y: m * 2.1, z: f[2] * m * 4.6 }, true); }
    this.ev('swat', { who: p.id, p: c, n: l.length });
  }
  private startSurf(p: Player, at: V3) {
    const l = this.near(add(at, [0, 0.5, 0]), 2.1); if (l.length < 3) return false;
    let v: V3 = [0, 0, 0], c: V3 = [0, 0, 0]; for (const g of l) { v = add(v, v3(g.body.linvel())); c = add(c, v3(g.body.translation())); } v = mul(v, 1 / l.length); c = mul(c, 1 / l.length);
    p.surf = this.w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(c[0], c[1] + 0.35, c[2]).setLinvel(v[0] * 1.1, 1, v[2] * 1.1).setLinearDamping(0.05).setAngularDamping(4));
    this.w.createCollider(RAPIER.ColliderDesc.ball(0.24).setDensity(8).setFriction(0.02).setRestitution(0.05).setCollisionGroups(GROUPS.shovel), p.surf);
    p.mode = 'surf'; p.slideT = 0; p.surfV = v; p.col.setEnabled(false); this.ev('surf', { who: p.id, p: c }); return true;
  }
  private endSurf(p: Player) { if (p.surf) { this.w.removeRigidBody(p.surf); p.surf = null; } p.col.setEnabled(true); }
  private stepSurf(p: Player) {
    const b = p.surf!, i = p.input, q = v3(b.translation()), v = v3(b.linvel()), l = this.near(q, 1.5), hs = Math.hypot(v[0], v[2]); p.slideT += DT;
    const m = b.mass(), f = fwd(i.yaw), r: V3 = [-f[2], 0, f[0]], want = add(mul(f, i.mz), mul(r, i.mx)), along: V3 = hs > 0.2 ? [v[0] / hs, 0, v[2] / hs] : [0, 0, 0], side = sub(want, mul(along, dot(want, along)));
    if (p.mode === 'surf') {
      b.applyImpulse(xyz(mul(side, m * 9 * DT)), true);
      if (l.length) { let gv: V3 = [0, 0, 0]; for (const g of l) gv = add(gv, v3(g.body.linvel())); gv = mul(gv, 1.15 / l.length); const d = sub(gv, v); b.applyImpulse({ x: d[0] * m * 3 * DT, y: 0, z: d[2] * m * 3 * DT }, true); }
      const jolt = Math.hypot(v[0] - p.surfV[0], v[2] - p.surfV[2]);
      if (jolt > 2.6 && p.slideT > 0.25) { p.mode = 'slide'; p.slideT = 0; this.ev('wipeout', { who: p.id, p: q, n: jolt }); }
      for (const o of this.players) if (o !== p && o.surf && len(sub(v3(o.surf.translation()), q)) < 1.1 && i.kelle) this.ev('spin', { who: o.id });
    }
    p.surfV = v; if (hs > 0.3) p.yaw = yawTo(v[0], v[2]);
    p.body.setTranslation({ x: q[0], y: q[1] + WALK.half + WALK.radius - 0.2, z: q[2] }, false); p.v = v; p.ground = false;
    const jump = i.jump && !p.prevJump; p.prevJump = i.jump;
    const inBed = this.inBed(q), done = (p.mode === 'slide' && (p.slideT > 1.5 || hs < 0.5) && p.slideT > 0.3) || (p.slideT > 1 && hs < 0.35) || (jump && p.slideT > 0.2) || inBed;
    if (!done) return;
    if (inBed) this.ev('butt', { who: p.id, p: q });
    this.endSurf(p); p.mode = 'foot'; let to = inBed ? this.truck.toWorld([-2.1, 1.1, 1]) : add(q, [0, 0.5, 0]);
    const g = groundAt(this.w, to[0], to[1] + 1.5, to[2], GROUPS.rayBuild); if (g && to[1] < g.y + 0.1) to = [to[0], g.y + 0.15, to[2]];
    p.body.setTranslation({ x: to[0], y: to[1] + WALK.half + WALK.radius, z: to[2] }, false); p.v = [v[0] * 0.5, 3.4, v[2] * 0.5]; this.ev('hop', { who: p.id });
  }

  // ---------------------------------------------------------------- Zusammenhang
  prompt(p: Player): { id: string; text: string } | null {
    if (p.mode === 'surf') return { id: 'jump', text: 'Abspringen' };
    if (p.mode === 'seat') return this.phase === 'home' ? { id: 'interact', text: 'Aussteigen' } : null;
    const at = this.pos(p), d = (q: V3) => dist2(q[0], q[2], at[0], at[2]);
    if (this.phase === 'prep') {
      if (d(this.map.lever.p) < 2) return { id: 'interact', text: 'Tresor öffnen' };
      if (d(this.map.diverter.p) < 1.7) return { id: 'interact', text: `Weiche auf ${this.map.routeNames[this.route === 'A' ? 'B' : 'A']}` };
    }
    if (this.phase === 'flow') {
      if (d(this.map.diverter.p) < 1.7) return { id: 'interact', text: `Weiche auf ${this.map.routeNames[this.route === 'A' ? 'B' : 'A']}` };
      const leak = this.openSpot(at, WALK.reach + 0.4, true); if (leak && !p.sealing && leak.p.state === 'broken' && this.boards < leak.p.cost) return { id: 'kelle', text: 'Leck zuhalten' };
      if (this.near(add(at, [0, 0.5, 0]), 2.1).length >= 3) return { id: 'jump', text: 'Auf die Schaufel' };
    }
    if (this.phase === 'home') {
      for (const s of this.map.stations ?? []) if (d(s.p) < 2.2) return { id: 'interact', text: s.name };
      if (len(sub(this.truck.pos, at)) < 3.6) return { id: 'interact', text: 'Runde um den Hof' };
    }
    if (p.target.startsWith('slot:')) { const q = this.byId.get(p.target.slice(5))!, k = q.def.slot?.kind; if (k === 'dig' && q.state === 'open') return { id: 'use', text: 'Graben' }; const c = q.cost; return this.boards >= c ? { id: 'use', text: `${q.state === 'broken' ? 'Reparieren' : k === 'support' ? 'Abstützen' : 'Einsetzen'}: ${c} ${c === 1 ? 'Brett' : 'Bretter'}` } : { id: this.phase === 'flow' ? 'kelle' : 'use', text: this.phase === 'flow' ? 'Leck zuhalten' : `${c} ${c === 1 ? 'Brett' : 'Bretter'} nötig, nage Holz ab` }; }
    if (p.target.startsWith('src:')) { const s = this.map.sources.find((x) => x.id === p.target.slice(4))!; return { id: 'use', text: `Abnagen: +${s.boards} ${s.boards === 1 ? 'Brett' : 'Bretter'}` }; }
    if (p.ghost) return { id: 'use', text: p.tool === 'schaufel' ? 'Graben' : p.tool === 'wand' ? 'Wand setzen' : 'Rinne setzen' };
    return null;
  }
  private interact(p: Player) {
    const at = this.pos(p), d = (q: V3) => dist2(q[0], q[2], at[0], at[2]);
    if (p.mode === 'seat') { if (this.phase === 'home') this.unseat(p); return; }
    if (this.phase === 'prep' && d(this.map.lever.p) < 2) return this.agreed() ? this.openVault('main') : this.ev('fahrerwahl', { who: p.id });
    if ((this.phase === 'prep' || this.phase === 'flow') && d(this.map.diverter.p) < 1.7) { this.route = this.route === 'A' ? 'B' : 'A'; return this.ev('divert', { s: this.route, p: this.map.diverter.p }); }
    if (this.phase === 'home') {
      for (const s of this.map.stations ?? []) if (d(s.p) < 2.2) return this.ev('station', { s: s.id, who: p.id });
      if (len(sub(this.truck.pos, at)) < 3.6 && !this.players.some((x) => x.mode === 'seat')) { this.driver = p.id; this.seat(p, 0); this.practice(); this.ev('strap', { v: 0, p: this.truck.pos }); }
    }
  }

  // ---------------------------------------------------------------- Schritt
  step() {
    this.t += DT; this.tick++; this.pt += DT; if (this.phase === 'drive') { this.driveT += DT; if (this.mark && this.tick % 12 === 0 && this.locate(this.truck.pos).road.id === this.mark) this.mark = null; }
    for (const p of this.players) if (p.on || p.mode !== 'foot') this.stepPlayer(p);
    if (this.phase === 'board' && this.pt > 1.7) this.startDrive();
    this.truck.open = this.phase === 'prep' || this.phase === 'flow' || this.phase === 'decide';
    if (this.phase === 'prep') this.stepCoin();
    if (this.phase === 'flow') this.stepFlow();
    if (this.phase === 'home') this.stepHome(); else this.stepDrive();
    this.npcVel.clear();
    if (this.phase === 'drive' || this.phase === 'end') for (const c of this.chasers) c.step();
    for (const t of this.traffic) t.step(); this.stepSign();
    this.w.step(this.q); this.q.drainCollisionEvents(() => {});
    if (this.phase !== 'home' || this.players.some((p) => p.mode === 'seat')) this.afterDrive();
    if (this.tick % 600 === 0) this.hits.prune(this.t);
  }
  private stepHome() {
    const d = this.players.find((p) => p.mode === 'seat'), i = d?.input;
    this.truck.r = this.led.aboard / this.cap.nominal; this.truck.loadX = this.cargo.sx; this.truck.loadZ = this.cargo.sz; this.truck.step(i ? { throttle: i.gas, brake: i.brake, steer: i.steer, hand: i.hand } : { throttle: 0, brake: 0, steer: 0, hand: false }, this.surfaceOf, !d);
    this.lastDrive = i ? { throttle: i.gas, brake: i.brake, steer: i.steer, hand: i.hand } : { throttle: 0, brake: 0, steer: 0, hand: false };
    if (this.truck.stuck || this.truck.pos[1] < -5) { this.truck.place(add(this.truck.safe.p, [0, 0.4, 0]), this.truck.safe.yaw); }
  }
  signBody: RAPIER.RigidBody | null = null;
  private stepSign() {
    const o = this.map.obstacles.find((x) => x.dynamic === 'sign'); if (!o) return; this.signT += DT;
    const c = this.st.obstacles.get(o.id)?.[0]?.col; if (!c) return; const a = (o.yaw ?? 0) + this.signT * 0.85, q = yawQ(a);
    c.setRotation({ x: q[0], y: q[1], z: q[2], w: q[3] });
  }

  // ---------------------------------------------------------------- Weg
  routeRoads() { return this.map.roads.filter((r) => this.open(r)); }
  locate(p: V3): { road: Road; s: number; d: number } {
    let best: { road: Road; s: number; d: number } | null = null;
    for (const r of this.routeRoads()) { const n = nearest(r, p[0], p[2]), d = n.d + Math.abs(n.y - p[1]) * 0.6; if (!best || d < best.d) best = { road: r, s: n.s, d }; }
    return best!;
  }
  private blocks = new Map<string, { s: number; side: number; r: number }[]>();
  /** Querversatz, der an Hindernissen und Fahrzeugen auf den nächsten Metern vorbeiführt */
  lane(road: Road, s: number, dir: 1 | -1, base: number, look = 24, self = ''): number {
    let l = this.blocks.get(road.id);
    if (!l) { l = []; for (const o of this.map.obstacles) { if (o.kind === 'rail' || o.kind === 'railgap' || o.kind === 'corn' || o.source || o.group) continue; const n = nearest(road, o.p[0], o.p[2]), r = Math.max(o.s[0], o.shape === 'cyl' ? 0 : o.s[2]); if (n.d < road.w + r && Math.abs(n.y - o.p[1]) < 4) l.push({ s: n.s, side: n.side, r: Math.min(1.6, r) }); } this.blocks.set(road.id, l); }
    let off = base; const lim = road.w - 1.3;
    const avoid = (os: number, side: number, r: number) => { const g = (os - s) * dir; if (g < -4 || g > look) return; const need = r + 1.55; if (Math.abs(off - side) < need) off = clamp(side > 0 ? side - need : side + need, -lim, lim); };
    for (const o of l) avoid(o.s, o.side, o.r);
    if (this.level >= 2) for (const b of this.map.roadblocks) if (b.road === road.id) avoid(b.at, b.side * road.w * 0.55, 1.9);
    for (const t of this.traffic) if (t.id !== self && !t.away) { const q = t.body.translation(), n = nearest(road, q.x, q.z); if (n.d < road.w) avoid(n.s, n.side, 1.0); }
    return off;
  }
  navigate(p: V3, yaw: number, ahead = 26): (NonNullable<View['nav']> & { s: number; rev: boolean; onr: Road }) | null {
    if (this.map.id === 'home') return null;
    const here = this.locate(p), roads = this.routeRoads(), on = onRoad(here.road, here.s), dir = Math.cos(angDiff(yaw, on.yaw)) >= 0;
    const w = (from: string) => findPath(roads, from, this.map.goalNode, () => true, undefined) ?? [];
    const L = (l: { road: Road }[]) => l.reduce((a, r) => a + r.road.length * (r.road.id === this.mark ? 0.05 : (r.road.cost ?? 1)), 0);
    const a = w(here.road.to), b = w(here.road.from), da = here.road.length - here.s + L(a), db = here.s + L(b);
    let go = da <= db; if (Math.abs(da - db) < 20) go = dir;
    if (go && a[0]?.road === here.road) go = false;
    if (!go && b[0]?.road === here.road) go = true;
    let path = [{ road: here.road, rev: !go }, ...(go ? a : b)];
    if (this.mark) { const k = path.findIndex((x) => x.road.id !== here.road.id), m = this.map.roads.find((r) => r.id === this.mark), node = go ? here.road.to : here.road.from; if (m && (m.from === node || m.to === node) && this.open(m)) { const rev = m.to === node; path = [...path.slice(0, Math.max(1, k)), { road: m, rev }, ...(findPath(roads, rev ? m.from : m.to, this.map.goalNode, () => true) ?? [])]; } }
    let left = ahead, s = here.s, q = onRoad(here.road, s), rev = false, onr = here.road, turn = 0, turnD = 999, acc = 0, block = 999, pace = 99, road = here.road.id; const hold = 5.5 - 2.2 * clamp(this.led.b.loose / this.cap.max, 0, 1); // Querbeschleunigung, bei der diese Ladung noch nicht über die Bordkante geht
    const y0 = go ? on.yaw : on.yaw + Math.PI; let found = false;
    for (const e of path) {
      const st = e.road === here.road ? here.s : e.rev ? e.road.length : 0, room = e.rev ? st : e.road.length - st;
      if (!found && left <= room) { s = e.rev ? st - left : st + left; q = onRoad(e.road, s); road = e.road.id; onr = e.road; rev = e.rev; found = true; }
      if (!found) left -= room;
      for (let u = 6; u < room && turnD > 900 && acc + u < 70; u += 6) { const y = onRoad(e.road, e.rev ? st - u : st + u).yaw + (e.rev ? Math.PI : 0), df = angDiff(y, y0); if (Math.abs(df) > 0.5) { turnD = acc + u; turn = Math.sign(df) * Math.min(1.6, Math.abs(angDiff(onRoad(e.road, e.rev ? Math.max(0, st - u - 16) : Math.min(e.road.length, st + u + 16)).yaw + (e.rev ? Math.PI : 0), y0))); } }
      for (let u = 2; u < room && acc + u < 44; u += 4) { const y = (k: number) => onRoad(e.road, clamp(e.rev ? st - k : st + k, 0, e.road.length)).yaw, bend = Math.abs(angDiff(y(u + 4), y(u - 4))) / 8; if (bend > 0.008) pace = Math.min(pace, Math.sqrt(hold / bend + 2 * 4.2 * Math.max(0, acc + u - 5))); }
      for (const b of this.map.roadblocks) if (b.road === e.road.id) { const d = (e.rev ? st - b.at : b.at - st) + acc; if (d > 0) block = Math.min(block, d); }
      acc += room;
    }
    return { block, pace, p: q.p, d: turnD, turn, road, s, rev, onr, goal: path.reduce((x, e) => x + (e.road === here.road ? (e.rev ? here.s : e.road.length - here.s) : e.road.length), 0) };
  }

  // ---------------------------------------------------------------- Ansicht
  carView(v: Vehicle, id: string, inp?: DriveInput, extra: Partial<CarView> = {}): CarView {
    return { id, kind: v.kind, p: v.pos.map(r3) as V3, q: v.quat.map((x) => Math.round(x * 1e4) / 1e4) as Q4, v: v.vel.map(r2) as V3, speed: r2(v.speed), steer: r3(v.steer), comp: v.wheels.map((w) => r3(w.comp)), spin: v.wheels.map((w) => r2(w.spin)), slip: v.wheels.map((w) => r2(w.slip)), brake: !!inp && (inp.brake > 0.1 && !v.reverse), rev: v.reverse && v.speed < -0.3, horn: false, ...extra };
  }
  private navView(): View['nav'] { const n = this.navigate(this.truck.pos, this.truck.yaw); return n && { block: n.block, pace: r2(n.pace), p: n.p.map(r2) as V3, d: r2(n.d), turn: r2(n.turn), road: n.road, goal: Math.round(n.goal) }; }
  view(): View {
    const tr = this.truck, gold: number[] = []; for (const g of this.groups) { const p = g.body.translation(); gold.push(g.id, r2(p.x), r2(p.y), r2(p.z)); }
    const c = this.coin, m = this.map.mouths[this.route].p; let coin: V3 | null = null;
    if (c) coin = c.body ? v3(c.body.translation()) : [c.from[0] + (m[0] - c.from[0]) * c.t, c.from[1] + (m[1] - c.from[1]) * c.t + Math.sin(c.t * Math.PI) * 5, c.from[2] + (m[2] - c.from[2]) * c.t];
    const slots: View['slots'] = {}; for (const p of this.pieces) if (!p.free && (p.def.slot || p.def.weak)) slots[p.def.id] = [p.state === 'open' ? 0 : p.state === 'built' ? 1 : 2, r2(p.prog), r2(p.bend), p.hold ? 1 : 0];
    const d = this.player(this.driver), drive = this.phase === 'drive', yaw = tr.yaw;
    const nav = drive || this.phase === 'board' ? this.navView() : null, block = drive && this.level >= 2 && nav && nav.block < 120 ? Math.round(nav.block) : 0;
    return {
      t: r3(this.t), map: this.map.id, phase: this.phase, pt: r2(this.pt), seed: this.o.seed, run: this.o.run,
      money: { ...this.led.b }, released: this.led.released, cap: this.cap, inflow: this.release && this.release.delay <= 0 ? this.release.left : (this.release?.left ?? 0), stop: this.release ? (this.release.left > 0 ? -1 : r2(this.release.tail)) : 0,
      bonus: this.bonusTaken, bonusLeft: this.phase === 'decide' ? this.bonusFits : 0, vaultOpen: this.phase === 'prep' || this.phase === 'home' ? 0 : this.release?.which === 'main' ? clamp(this.pt / 1.3, 0, 1) : 1, vault2Open: !this.bonusTaken ? 0 : this.release?.which === 'bonus' ? clamp(this.pt / 1.3, 0, 1) : 1,
      route: this.route, boards: this.boards, slots, free: this.pieces.filter((p) => p.free).map((p) => p.def), sources: { ...this.sources }, gold, coin: coin && (coin.map(r2) as V3), coinState: this.coinState, coinHits: this.coinHits,
      players: this.players.map((p): PlayerView => ({ id: p.id, name: p.name, temper: p.temper, p: this.pos(p).map(r3) as V3, yaw: r3(p.yaw), v: p.v.map(r2) as V3, mode: p.mode, seat: p.seat, ground: p.ground, tool: p.tool, use: r2(p.use), kelle: p.input.kelle, sealing: p.sealing, ghost: p.ghost, target: p.target, prompt: this.prompt(p), suck: r2(p.suck), brace: p.brace, aim: p.input.aim, on: p.on })),
      truck: this.carView(tr, 'truck', this.lastDrive, { horn: !!d?.input.horn && (drive || this.phase === 'home') }), police: this.chasers.filter((x) => x.car).map((x) => this.carView(x.car!, x.id, x.inp, { siren: true })), cars: this.traffic.filter((x) => !x.away).map((x) => x.view()),
      piles: this.piles.map((p) => ({ id: p.id, value: p.value, p: p.p.map(r2) as V3, age: r2(p.age), pulled: p.pulled })), cargo: { sx: r3(this.cargo.sx), sz: r3(this.cargo.sz), edge: r2(this.cargo.edge), h: this.cargo.pack() }, upgrades: this.o.upgrades, vehicle: this.o.vehicle,
      nav, block, arrest: r2(this.arrest / POLICE.arrestSeconds), chase: drive ? this.chasers.filter((x) => x.car).map((x) => { const e = sub(x.car!.pos, tr.pos); return { d: Math.round(len(e)), a: r2(angDiff(yawTo(e[0], e[2]), yaw)) }; }) : [], sign: r2(this.signT * 0.85), down: [...this.down],
      votes: { flee: [...this.votes.flee], bonus: [...this.votes.bonus], driver: Object.fromEntries(this.votes.driver) }, driver: this.driver, result: this.result, mark: this.mark, vans: null,
    };
  }
  takeEvents() { const e = this.events; this.events = []; return e; }
  dispose() { this.w.free(); this.q.free(); }

  // ---------------------------------------------------------------- Spielstand
  save() {
    const b = (x: RAPIER.RigidBody) => ({ p: v3(x.translation()), v: v3(x.linvel()), w: v3(x.angvel()) });
    return {
      o: this.o, t: this.t, tick: this.tick, phase: this.phase, pt: this.pt, rng: this.rng.s, led: this.led.toJSON(), boards: this.boards, sources: this.sources, route: this.route, coinHits: this.coinHits, coinThrown: this.coinThrown,
      pieces: this.pieces.map((p) => ({ id: p.def.id, s: p.state, prog: p.prog, bend: p.bend, free: p.free ? p.def : null })), undo: this.undoStack, nextFree: this.nextFree,
      groups: this.groups.map((g) => ({ id: g.id, value: g.value, ...b(g.body) })), nextGroup: this.nextGroup, release: this.release, bonusTaken: this.bonusTaken,
      truck: this.truck.toJSON(), cargo: this.cargo.toJSON(), hits: this.hits.toJSON(), piles: this.piles, nextPile: this.nextPile, chasers: this.chasers.map((c) => c.save()), traffic: this.traffic.map((c) => c.save()), level: this.level,
      arrest: this.arrest, stats: this.stats, result: this.result, driver: this.driver, driveT: this.driveT, gateZ: this.gateZ, signT: this.signT, graceUsed: this.graceUsed, down: this.down,
      players: this.players.map((p) => ({ id: p.id, name: p.name, temper: p.temper, p: v3(p.body.translation()), yaw: p.yaw, seat: p.seat, mode: p.mode === 'seat' ? 'seat' : 'foot' })),
    };
  }
  static load(j: ReturnType<World['save']>): World {
    const w = new World(j.o); w.t = j.t; w.tick = j.tick; w.rng.s = j.rng; w.led = Ledger.from(j.led); w.boards = j.boards; w.sources = { ...j.sources }; w.route = j.route; w.coinHits = j.coinHits; w.coinThrown = j.coinThrown; w.coinState = j.coinHits ? 'hit' : 'none';
    for (const id of Object.keys(j.sources)) if (j.sources[id] >= 1) removeObstacle(w.w, w.st, id);
    for (const s of j.pieces) { const p = s.free ? w.addPiece(s.free, true) : w.byId.get(s.id)!; p.state = s.s; p.prog = s.prog; p.bend = s.bend; p.sync(w.w); }
    w.undoStack = [...j.undo]; w.nextFree = j.nextFree;
    for (const g of j.groups) { const body = w.ball(g.p, g.v); body.setAngvel(xyz(g.w), true); w.groups.push({ id: g.id, value: g.value, body, age: 0, still: 0 }); }
    w.nextGroup = j.nextGroup; w.release = j.release && { ...j.release }; w.bonusTaken = j.bonusTaken; w.truck.restore(j.truck); w.cargo.restore(j.cargo); w.hits = ContactTracker.from(j.hits); w.piles = j.piles.map((p) => ({ ...p, p: [...p.p], v: [...p.v] })); w.nextPile = j.nextPile; w.stats = { ...j.stats };
    for (const p of j.players) { const q = w.addPlayer(p.id, p.name, p.temper); q.body.setTranslation(xyz(p.p), true); q.yaw = q.input.yaw = p.yaw; if (p.mode === 'seat') w.seat(q, p.seat); }
    w.driver = j.driver; w.phase = j.phase; w.pt = j.pt; w.driveT = j.driveT; w.gateZ = j.gateZ; w.arrest = j.arrest; w.result = j.result; w.signT = j.signT; w.graceUsed = j.graceUsed; w.level = j.level; w.down = [...(j.down ?? [])];
    w.chasers = j.chasers.map((c) => Chaser.load(w, c)); w.traffic = j.traffic.map((c) => Traffic.load(w, c));
    if (j.level >= 2 && j.phase === 'drive') for (const o of w.map.obstacles) if (o.group?.startsWith('sperre') && o.kind !== 'cone') addObstacle(w.w, w.st, o);
    return w;
  }
}
export type Save = ReturnType<World['save']>;
export { cross };
