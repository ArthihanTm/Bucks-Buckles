import * as THREE from 'three';
import { angDiff, clamp, lerp, smooth, type V3 } from '../core/math';
import type { MapDef, PieceDef } from '../sim/maps/types';
import type { Ev, PlayerView, View } from '../sim/types';
import { Beaver, type BeaverState, type Emote } from './beaver';
import { Car } from './car';
import { Load } from './load';
import { Fx } from './fx';
import { Coin, Flow, Piles } from './gold';
import { Land, mesh, plank, rod } from './land';
import { make } from './models';
import { Rig, type RigIn } from './rig';
import { Sky } from './sky';
import { U, installLook } from './uber';
import { HomeScene } from './home';

installLook();
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z), T3 = (p: V3) => new THREE.Vector3(...p);
/** Sitzplätze im Fahrzeugraum und Haltegriffe */
export const SEATS = {
  pickup: [{ p: V(-0.44, 1.06, -0.5) }, { p: V(0.44, 1.06, -0.5) }, { p: V(-1.2, 2.74, -0.02), side: -1 }, { p: V(1.2, 2.74, -0.02), side: 1 }],
  van: [{ p: V(-0.45, 1.16, -1.22) }, { p: V(0.45, 1.16, -1.22) }, { p: V(-1.22, 2.9, 0.4), side: -1 }, { p: V(1.22, 2.9, 0.4), side: 1 }],
} as Record<string, { p: THREE.Vector3; side?: -1 | 1 }[]>;
/** Anteil des Sprungs ins Auto, nach dem die Werkzeuge vom Rücken im Halter stecken */
const STOW = 0.72;
interface Actor { b: Beaver; mode: string; hop: number; from: THREE.Vector3; pos: THREE.Vector3; moved: boolean; still: number; label?: string; /** Blick vom Schaden weg, solange der Prüfer abhakt */ away?: number; awayT?: number }
export interface StageOpts { quality: 0 | 1 | 2; calm: boolean }

const PATH = [V(0.44, 1.76, -1.30), V(0.52, 2.0, -1.05), V(0.62, 2.28, -0.72), V(0.86, 2.36, -0.3), V(1.16, 2.24, 0.25), V(1.5, 2.16, 0.95), V(1.56, 2.1, 1.7), V(1.5, 2.12, 2.5), V(1.62, 2.02, 3.4)];
export class Stage {
  /** Bildgags melden ihren Ton hier */
  gag: (k: 'socke' | 'beleg') => void = () => {};
  sock: { o: THREE.Object3D; t: number; from: THREE.Vector3 } | null = null; sockAt = 0; slip: { root: THREE.Group; bits: THREE.Object3D[]; len: number; want: number; armed: boolean } | null = null;
  gl: THREE.WebGLRenderer; scene = new THREE.Scene(); sky: Sky; rig = new Rig(); land!: Land; flow: Flow; coin: Coin; piles = new Piles(); fx!: Fx; heap: Load | null = null; eff = V(0, -9.81, 0); truck!: Car; police = new Map<string, Car>(); cars = new Map<string, Car>(); crew = new Map<string, Actor>(); statist: Actor | null = null; home: HomeScene | null = null;
  world = new THREE.Group(); g = V(); gx = 0; gz = 0; pv = V(); t = 0; ghost: { key: string; o: THREE.Object3D } | null = null; cool = new Map<string, number>(); lastGold: number[] = []; overload = false; slow = 0; scale = 1; ms = 16; px = 1; me = ''; mapId = ''; spawnV = V(); honk = 0;
  constructor(readonly canvas: HTMLCanvasElement, readonly o: StageOpts) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: o.quality > 0, powerPreference: 'high-performance' }); this.gl.debug.checkShaderErrors = !!import.meta.env?.DEV; this.gl.toneMapping = THREE.CustomToneMapping; this.gl.toneMappingExposure = 1.02; this.gl.shadowMap.enabled = true; this.gl.shadowMap.type = THREE.PCFShadowMap; this.gl.info.autoReset = false;
    this.sky = new Sky(this.scene, this.gl, o.quality > 1 ? 3072 : o.quality > 0 ? 2048 : 1024); this.flow = new Flow(o.quality); this.coin = new Coin(); this.scene.add(this.world); this.resize();
  }
  resize() { const w = innerWidth, h = innerHeight; this.px = Math.min(devicePixelRatio || 1, this.o.quality > 1 ? 2 : this.o.quality > 0 ? 1.5 : 1) * this.scale; this.gl.setPixelRatio(this.px); this.gl.setSize(w, h, false); this.canvas.style.width = '100%'; this.canvas.style.height = '100%'; this.rig.cam.aspect = w / h; this.rig.cam.updateProjectionMatrix(); }
  load(m: MapDef, v: View, me: string) {
    this.unload(); this.me = me; this.mapId = m.id; this.land = new Land(m, v.upgrades, this.o.quality); this.fx = new Fx((x, z, y) => this.land.ground.floor(x, z, y)); this.truck = new Car(v.vehicle === 'van' ? 'van' : 'pickup', v.upgrades); this.heap = new Load(v.vehicle === 'van' ? 'van' : 'pickup', v.upgrades, this.o.quality); this.truck.body.add(this.heap.root); this.eff.set(0, -9.81, 0);
    this.piles = new Piles(); this.world.add(this.land.root, this.fx.root, this.truck.root, this.flow.mesh, this.coin.g, this.coin.trail, this.piles.root); if (m.id === 'home') { this.home = new HomeScene(m, this.land); this.world.add(this.home.root); }
    this.sock = null; this.slip = null; this.sockAt = m.id === 'downtown' && v.seed % 3 !== 0 ? 5 + (v.seed % 5) : 0; if (m.id === 'downtown') this.receipt();
    this.rig.first = true; this.rig.mode = ''; this.rig.focus = null; this.pv.set(...v.truck.v); this.spawnV.set(...m.spawn); this.cool.clear(); this.lastGold = []; this.overload = false; this.gx = this.gz = 0;
  }
  /** Parkscheinautomat auf dem Armaturenbrett, dazu ein Beleg, der bei jeder Vollbremsung länger wird */
  private receipt() { if (this.truck.model !== 'pickup') return; const root = new THREE.Group(), a = make('automat', { fine: true }); a.position.set(0.44, 1.68, -1.4); a.rotation.y = 0; root.add(a); const bits: THREE.Object3D[] = []; for (let i = 0; i < 32; i++) { const b = mesh(plank(0.14, 0.012, 0.15, i % 5 === 3 ? 'ink' : 'paper', 1, 0.3, 1), false, { fine: true }); if (i % 5 === 3) b.scale.set(0.98, 1.02, 0.35); b.visible = false; root.add(b); bits.push(b); } const w = rod(V(0.7, 1.55, -1.5), V(0.78, 2.16, -1.3), 0.018, 'dark'), wm = mesh(w.g, false, { fine: true }); wm.applyMatrix4(w.m); root.add(wm); this.truck.body.add(root); this.slip = { root, bits, len: 0, want: 0.34, armed: true }; }
  private gags(v: View, dt: number) {
    if (v.map !== 'downtown') return; const t = this.t, sp = Math.abs(v.truck.speed);
    if (!this.sock && this.sockAt && (v.phase === 'flow' && v.pt > this.sockAt || v.phase === 'drive')) { const o = make('socke', { fine: true }); o.scale.setScalar(1.75); this.sock = { o, t: v.phase === 'drive' ? 9 : 0, from: V(-8.7, 3.4, -11.2) }; if (v.phase === 'drive') this.truck.body.add(o); else { this.world.add(o); this.gag('socke'); } }
    if (this.sock) { const k = this.sock, e = V(0.78, 1.78, -1.3); k.t += dt; if (k.o.parent === this.world) { const f = Math.min(1, k.t / 1.7), to = this.truck.body.localToWorld(e.clone()); k.o.position.copy(k.from).lerp(to, f); k.o.position.y += Math.sin(f * Math.PI) * 3.4; k.o.rotation.set(f * 9, f * 5, 0); if (f >= 1) { this.world.remove(k.o); this.truck.body.add(k.o); this.truck.squash = Math.max(this.truck.squash, 0.2); } } else { k.o.position.copy(e); const w = clamp(sp / 14, 0, 1); k.o.rotation.set(0.25 - w * 0.5 + Math.sin(t * (6 + sp)) * 0.12 * (0.3 + w), 0.5, Math.sin(t * 4.3) * 0.07 - this.gx * 0.35); } }
    const s = this.slip; if (!s) return; if (v.phase === 'drive') { if (this.gz > 0.5 && s.armed && s.want < 4.4) { s.armed = false; s.want += 1.5; this.gag('beleg'); this.crew.forEach((a, id) => { const q = v.players.find((p) => p.id === id); if (q?.seat === 1) a.b.play('shock'); }); if (v.players.filter((p) => p.on).length < 3) this.statist?.b.play('shock'); } if (this.gz < 0.2) s.armed = true; }
    s.len += (s.want - s.len) * Math.min(1, dt * 5); const w = clamp(sp / 12, 0, 1), at = (d: number) => { let L = d; for (let i = 0; i < PATH.length - 1; i++) { const n = PATH[i].distanceTo(PATH[i + 1]); if (L <= n || i === PATH.length - 2) { const q = PATH[i].clone().lerp(PATH[i + 1], Math.min(1, L / n)), o = clamp((d - 0.9) / 1.5, 0, 1); q.y += Math.sin(d * 4.2 - t * (3 + sp * 0.9)) * 0.10 * o * (0.35 + w) - (1 - w) * o * 0.35; q.x += Math.sin(d * 3.1 - t * (2 + sp * 0.6)) * 0.07 * o; return q; } L -= n; } return PATH[0].clone(); };
    s.bits.forEach((b, i) => { const d = i * 0.142; b.visible = d < s.len; if (!b.visible) return; const a = at(d), c = at(d + 0.142); b.position.copy(a).lerp(c, 0.5); b.lookAt(this.truck.body.localToWorld(c.clone())); });
  }
  /** Fahrzeug nach einem Kauf neu aufbauen */
  recar(v: View) { this.world.remove(this.truck.root); this.truck = new Car(v.vehicle === 'van' ? 'van' : 'pickup', v.upgrades); this.heap?.dispose(); this.heap = new Load(v.vehicle === 'van' ? 'van' : 'pickup', v.upgrades, this.o.quality); this.truck.body.add(this.heap.root); this.world.add(this.truck.root); }
  unload() { this.land?.dispose(); this.world.clear(); this.crew.clear(); this.police.clear(); this.cars.clear(); this.statist = null; this.ghost = null; this.home = null; this.heap?.dispose(); this.heap = null; }

  // ---------------------------------------------------------------- Regie
  private ready(k: string, s: number) { const t = this.cool.get(k) ?? -99; if (this.t - t < s) return false; this.cool.set(k, this.t); return true; }
  private actor(id?: string) { return id ? this.crew.get(id) : undefined; }
  private all(n: Emote, except?: string) { for (const [id, a] of this.crew) if (id !== except) a.b.play(n); this.statist?.b.play(n); }
  private pick<T>(l: T[]) { return l[Math.floor(Math.random() * l.length)]; }
  handle(e: Ev, v: View) {
    const p = e.p, a = this.actor(e.who), calm = this.o.calm, drv = this.crew.get(v.driver), st = this.statist;
    switch (e.k) {
      case 'toss': a?.b.squash(-1.2); break;
      case 'clang': this.fx.dust(p!, 5, 0.5); this.all('shock'); break;
      case 'coinhit': this.truck.squash = 0.5; this.fx.coins(p!, 2, V(0, 2, 0), 0.6, 1.2); (this.crew.get(this.me) ?? a)?.b.play('stamp', true); st?.b.play('clap'); break;
      case 'coinmiss': if (this.ready('miss', 3)) st?.b.play(this.pick<Emote>(['shrug', 'shock', 'calm'])); break;
      case 'wobble': st?.b.play('nervous'); break;
      case 'vault': this.fx.dust(p!, 16, 1.3, 3, 1.4); this.rig.shake(0.16); this.all('shock'); break;
      case 'burst': this.fx.dust(p!, 10, 0.9, 2.4); this.rig.shake(0.1); for (const x of this.crew.values()) if (x.b.pop > 0.2 || Math.random() < 0.5) x.b.play('crumple', true); st?.b.play('crumple', true); break;
      case 'built': this.fx.chips(p!, 5); this.fx.dust(p!, 4, 0.45); a?.b.squash(0.7); break;
      case 'dig': this.fx.dust(p!, 4, 0.5, 1.4, 1.6); this.fx.clods(p!, 9); a?.b.squash(0.5); break;
      case 'gnaw': this.fx.chips(p ?? [0, 0, 0], e.n === 0 ? 1 : 5, 0.8); break;
      case 'harvest': this.fx.chips(p!, 22, 1.2); this.fx.dust(p!, 9, 0.8); a?.b.play('cheer'); break;
      case 'creak': if (p) this.fx.chips(p, 2, 0.6); break;
      case 'break': this.fx.chips(p!, 26, 1.4); this.fx.dust(p!, 9, 0.9); this.rig.shake(0.14); this.all('shock'); if (st && st.mode === 'foot') { st.b.play('haken', true); st.away = p ? Math.atan2(p[0] - st.pos.x, p[2] - st.pos.z) : 0; st.awayT = 4.2; } break;
      case 'seal': this.fx.dust(p!, 3, 0.4); if (a && a.b.temper === 3) a.b.play('plug'); break;
      case 'swat': if (a) { a.b.swat = 1; if (e.n) this.fx.coins(p!, 3, V(0, 2.4, 0), 1.2, 1.5); } break;
      case 'load': this.truck.squash = Math.max(this.truck.squash, 0.16); if (this.heap && p) this.truck.body.worldToLocal(this.heap.from.set(...p)); if (Math.random() < 0.10) this.fx.coins(p!, 1, V(0, 3, 0), 1.6, 1.4); break;
      case 'full': if (this.ready('full', 6)) { st?.b.play(this.pick<Emote>(['shock', 'nervous', 'calm'])); } break;
      case 'surf': a?.b.play('hop'); break;
      case 'wipeout': if (a) { a.b.squash(3); this.fx.dust(p!, 10, 0.7, 2); } break;
      case 'spin': if (a) a.b.spin = 0.6; break;
      case 'butt': this.truck.squash = 1; this.fx.dust(p!, 8, 0.7); this.fx.coins(p!, 10, V(0, 4, 0), 2, 2); a?.b.squash(4); break;
      case 'jump': a?.b.squash(-2.2); this.fx.dust(a ? a.pos : p!, 3, 0.35); break;
      case 'land': a?.b.squash(Math.min(5, (e.n ?? 4) * 0.5)); if (a) this.fx.dust(a.pos, 5, 0.45); break;
      case 'loadstop': for (let i = 0; i < this.lastGold.length && i < 480; i += 4) this.fx.coin.add(V(this.lastGold[i + 1], this.lastGold[i + 2], this.lastGold[i + 3]), V(), { g: 14, life: 9 + Math.random() * 4 }); if (v.phase === 'decide') this.all('cheer'); break;
      case 'strap': this.truck.squash = 0.9; if (st) { st.hop = 0; st.b.play('nose', true); } this.rig.shake(0.05); break;
      case 'drive': if (v.money.loose + v.money.strapped > v.cap.nominal) drv?.b.play('mirror'); break;
      case 'hit': {
        const pct = e.n ?? 1, k = pct >= 20 ? 1 : pct >= 10 ? 0.7 : pct >= 4 ? 0.4 : 0.18; this.rig.shake(k * 0.42); this.truck.squash = Math.max(this.truck.squash, 0.4 + k); if (this.heap) this.heap.bump = Math.max(this.heap.bump, k); if (p) { this.fx.dust(p, 3 + k * 14, 0.4 + k * 0.6, 2); if (k > 0.3) this.fx.chips(p, k * 12); }
        for (const x of [...this.crew.values(), ...(st ? [st] : [])]) { x.b.squash(1 + k * 5); if (k > 0.3) x.b.play(k > 0.6 ? this.pick<Emote>(['shock', 'hit']) : 'hit'); }
        const id = e.s ?? ''; const o = this.land.obs.get(id)?.[0]; if (o && !(o instanceof THREE.InstancedMesh)) o.userData.wob = { t: 0, k, a: p ? Math.atan2(o.position.x - p[0], o.position.z - p[2]) : 0 }; if (id.startsWith('ballen')) this.fx.straw(p!, 26); if (e.p) { const q = this.land.knock(id, e.p, 0.35 + k * 0.9); if (q) this.shed(q.p, q.s, q.asset, 5 + k * 22); } break;
      }
      case 'cone': this.land.fling(e.n ?? 0, T3(v.truck.v)); this.fx.dust(p!, 3, 0.4); break;
      case 'spill': { const h = this.heap, n = Math.round(clamp(((e.v ?? 0) / v.cap.max) * (h?.full ?? 200), 1, 120)), s = e.n ?? 1, r = V(s, 0, 0).applyQuaternion(this.truck.root.quaternion), vt = T3(v.truck.v), at = V(s * 1.15, 1.7, 1.1).applyQuaternion(this.truck.root.quaternion).add(this.truck.root.position); const out = h?.take(n, s) ?? []; vt.multiplyScalar(0.72).addScaledVector(r, 2.9).add(V(0, 3.1, 0)); this.fx.shed(out, vt); if (n > out.length) this.fx.coins(at, n - out.length, vt, 1.4, 7.5); break; }
      case 'overflow': st?.b.play('shock'); break;
      case 'landing': case 'thump': { const k = clamp((e.n ?? 6) / 9, 0.2, 1); if (e.k === 'thump') { this.truck.squash = Math.max(this.truck.squash, k); this.rig.shake(k * 0.2); this.fx.dust(v.truck.p, 8, 0.8, 2.4); for (const x of [...this.crew.values(), ...(st ? [st] : [])]) x.b.squash(k * 5); if (this.heap) this.heap.bump = Math.max(this.heap.bump, k * 0.9); } break; }
      case 'rollover': this.fx.dust(p!, 20, 1.2, 3); this.rig.shake(0.4); break;
      case 'back': { const n = this.fx.suck(p!, V(0, 1.6, 1).applyQuaternion(this.truck.root.quaternion).add(this.truck.root.position)); if (n < 12) this.fx.coins(p!, 10, V(0, 4, 0), 1.4, 1.2); this.truck.squash = 0.5; this.all('clap'); break; }
      case 'fade': this.fx.dust(p!, 5, 0.6); break;
      case 'upright': this.fx.dust(p!, 14, 1); break;
      case 'braced': a?.b.play('salute'); break;
      case 'escaped': drv?.b.play(this.pick<Emote>(['salute', 'calm'])); st?.b.play('cheer'); break;
      case 'arrest': st?.b.play('nervous'); break;
      case 'driver': a?.b.play('gloves'); break;
      case 'end': if (e.s === 'paid') this.all('cheer'); else { this.all(this.pick<Emote>(['shrug', 'shock'])); } break;
    }
    void calm;
  }

  // ---------------------------------------------------------------- Bild
  frame(v: View, dt: number, inp: Omit<RigIn, 'dt' | 'calm' | 'me'>) {
    this.t += dt; const t = this.t, amt = this.o.calm ? 0.5 : 1, tq = new THREE.Quaternion(...v.truck.q), iq = tq.clone().invert();
    // Trägheit im Fahrzeugraum
    const vn = T3(v.truck.v), acc = vn.clone().sub(this.pv).multiplyScalar(1 / Math.max(dt, 0.004)).applyQuaternion(iq); if (dt > 0) this.pv.copy(vn); const drive = v.phase === 'drive' || v.phase === 'home', k = 1 - Math.exp(-dt * 9); this.gx += ((drive ? clamp(-acc.x / 9.81, -1.3, 1.3) : 0) - this.gx) * k; this.gz += ((drive ? clamp(acc.z / 9.81, -1.3, 1.3) : 0) - this.gz) * k;
    this.truck.update(v.truck, dt, amt, this.gx * 9.81, this.gz * 9.81); this.truck.root.updateMatrixWorld(true);
    this.truck.flap(v.phase === 'prep' || v.phase === 'flow' || v.phase === 'decide', dt, this.t < 0.2);
    this.truck.tools(v.phase === 'drive' || v.phase === 'end' || [...this.crew.values()].some((a) => a.mode === 'seat' && a.hop >= STOW)); // derselbe Moment, in dem sie vom Rücken verschwinden
    // Am Ziel ist das Gold schon verbucht, liegt aber noch hinten drauf
    const got = v.phase === 'end' && v.result?.kind === 'paid' ? v.result.paid : 0, held = got ? Math.min(got, v.cap.strap) : v.money.strapped, free = got ? got - held : v.money.loose;
    this.truck.straps(held, v.cargo.sx, v.cargo.sz, dt); { // wirksame Schwerkraft im Fahrzeugraum: was die Münzen spüren
      const e = V(0, -9.81, 0).applyQuaternion(iq); if (drive) e.x -= clamp(acc.x, -13, 13), e.y -= clamp(acc.y, -14, 9), e.z -= clamp(acc.z, -13, 13); this.eff.lerp(e, 1 - Math.exp(-dt * 15)); this.heap?.update(free, held, v.cap.max, v.cargo.h, this.eff, dt); }
    this.carSet(this.police, v.police, dt, 'streife'); this.carSet(this.cars, v.cars, dt, 'car0');
    this.flow.update(v.gold, this.rig.cam.position); if (v.gold.length) this.lastGold = v.gold; this.coin.update(v.coin, v.coinState, dt); this.piles.update(v.piles, dt, v.cap.max / (this.heap?.full ?? 200), (x, z, y) => this.land.ground.floor(x, z, y));
    this.people(v, dt); this.ghosts(v); const f = new THREE.Vector3(0, 0, -1).applyQuaternion(tq);
    const meA = this.crew.get(this.me); this.rig.update(v, { ...inp, dt, calm: this.o.calm, me: this.me }, this.land.ground, meA?.pos ?? null);
    this.land.update(v, dt, t, this.rig.cam.position, this.truck.root.position, v.truck.speed); this.wobble(dt); this.rustle(v, dt); this.motion(v, dt, f); this.fx.step(dt); this.home?.update(v, dt, t, this); this.gags(v, dt);
    const at = v.phase === 'drive' ? this.truck.root.position.clone().addScaledVector(f, 14) : (meA?.pos ?? this.truck.root.position).clone().add(V(0, 0, -5)); this.sky.extent(v.phase === 'drive' ? 40 : 30); this.sky.follow(at, this.rig.cam.position, t);
  }
  draw() { const f = this.rig.mode === 'foot' ? (this.crew.get(this.me)?.pos ?? this.truck.root.position) : this.truck.root.position; U.uFocus.value.set(f.x, f.y + 1, f.z, 1 + this.rig.clear); this.gl.info.reset(); this.gl.render(this.scene, this.rig.cam); }
  /** Laub löst sich, wo etwas die Pflanze trifft: bei Bäumen aus der Krone, sonst aus der Mitte */
  private shed(p: [number, number, number], s: number, a: string, n: number) { const tree = a.startsWith('p'); this.fx.leaves([p[0], p[1] + (tree ? 1.6 : 0.5) * s, p[2]], n, (tree ? 0.9 : 0.6) * s, a === 'corn' || a === 'puff1' ? 1 : 0); }
  private rustle(v: View, dt: number) { this.rusT -= dt; if (this.rusT > 0) return; this.rusT = 0.09; const tv = v.truck.v; if (v.phase !== 'home') this.land.brush(this.truck.root.position, tv[0], tv[2], 1.15, (p, s, a) => this.shed(p, s, a, 3)); for (const [id, a] of this.crew) { const q = v.players.find((x) => x.id === id); if (q && q.mode !== 'seat') this.land.brush(a.b.root.position, q.v[0], q.v[2], 0.1, (p, s, k) => this.shed(p, s, k, 2)); } }
  private rusT = 0;
  private wobble(dt: number) { for (const l of this.land.obs.values()) for (const o of l) { const w = o.userData.wob as { t: number; k: number; a: number } | undefined; if (!w) continue; w.t += dt; const a = Math.sin(w.t * 15) * Math.exp(-w.t * 2.6) * 0.34 * w.k; o.rotation.x = Math.cos(w.a - o.rotation.y) * a; o.rotation.z = -Math.sin(w.a - o.rotation.y) * a; if (w.t > 2.5) { o.userData.wob = undefined; o.rotation.x = o.rotation.z = 0; } } }
  private carSet(m: Map<string, Car>, l: View['cars'], dt: number, def: string) { const keep = new Set<string>(); for (const c of l) { keep.add(c.id); let o = m.get(c.id); if (!o) { o = new Car(c.asset ?? def); m.set(c.id, o); this.world.add(o.root); } const pv = (o.root.userData.v as THREE.Vector3) ?? T3(c.v), n = T3(c.v), a = n.clone().sub(pv).multiplyScalar(1 / Math.max(dt, 0.004)).applyQuaternion(new THREE.Quaternion(...c.q).invert()); o.root.userData.v = n; const s = ((o.root.userData.a as THREE.Vector3) ??= V()).lerp(a, Math.min(1, dt * 8)); o.update(c, dt, 1, clamp(-s.x, -9, 9), clamp(s.z, -12, 12)); } for (const [id, o] of m) if (!keep.has(id)) { this.world.remove(o.root); m.delete(id); } }
  private motion(v: View, dt: number, f: THREE.Vector3) {
    const sp = Math.abs(v.truck.speed); if (v.phase === 'drive' || (v.phase === 'home' && v.players.some((p) => p.mode === 'seat')) || v.phase === 'board') { if (Math.random() < dt * (3 + sp * 0.25)) { const q = V(-0.75, 0.42, 3.0).applyQuaternion(this.truck.root.quaternion).add(this.truck.root.position); this.fx.dust(q, 1, 0.24, 0.35, 0.8); } }
    if (v.phase !== 'drive' && v.phase !== 'home') return;
    const s = this.land.m.ground(v.truck.p[0], v.truck.p[2]), on = this.land.ground.at(v.truck.p[0], v.truck.p[2]); const mais = v.truck.p[1] < on.y + 0.6 && on.g > 0.2 && sp > 4; void s;
    this.truck.wheels.forEach((w, i) => { const slip = v.truck.slip[i] ?? 0; if (Math.random() < dt * (slip > 0.35 ? 26 * slip : !w.front && sp > 5 ? (mais ? 16 : 3.5) : 0)) { const q = w.g.position.clone().setY(0.1).applyQuaternion(this.truck.root.quaternion).add(this.truck.root.position); this.fx.dust(q.addScaledVector(f, -0.4), 1, 0.42 + slip * 0.35, 0.7, 1.1); if (mais && Math.random() < 0.3) this.fx.straw([q.x, q.y, q.z], 1); } });
    const rd = v.nav?.road ?? ''; if (rd === 'mais' && sp > 4 && Math.random() < dt * 22) this.fx.straw([v.truck.p[0] + f.x * 2 + (Math.random() - 0.5) * 3, v.truck.p[1] + 0.6, v.truck.p[2] + f.z * 2 + (Math.random() - 0.5) * 3], 1);
  }
  private ghosts(v: View) {
    const p = v.players.find((x) => x.id === this.me), g: PieceDef | null = p?.ghost ?? null, key = g ? JSON.stringify([g.a, g.b, g.mat]) : ''; if (key === (this.ghost?.key ?? '')) return;
    if (this.ghost) { this.world.remove(this.ghost.o); this.ghost = null; } if (g) { const o = this.land.ghostOf(g); this.world.add(o); this.ghost = { key, o }; }
  }
  private people(v: View, dt: number) {
    const seats = SEATS[v.vehicle] ?? SEATS.pickup, keep = new Set<string>(), up = (a: Actor, p: PlayerView | null, i: number) => {
      const s = seats[i] ?? seats[1], w = this.truck.body.localToWorld(s.p.clone()), tq = this.truck.body.getWorldQuaternion(new THREE.Quaternion()), yaw = Math.atan2(...(([x, , z]) => [-x, -z] as [number, number])(V(0, 0, -1).applyQuaternion(tq).toArray()));
      if (a.mode !== 'seat') { a.mode = 'seat'; a.hop = 0; a.from.copy(a.pos); a.b.play('hop'); } const was = a.hop; a.hop = Math.min(1, a.hop + dt / 0.6); if (was < 1 && a.hop >= 1 && !s.side) a.b.play('buckle', true); const h = smooth(0, 1, a.hop), pos = a.hop < 1 ? a.from.clone().lerp(w, h).add(V(0, Math.sin(h * Math.PI) * 1.7, 0)) : w; a.pos.copy(pos);
      const suck = p?.suck ?? 0, st: BeaverState = { p: pos, q: a.hop < 1 ? undefined : tq, yaw, v: T3(v.truck.v), stow: a.hop >= STOW, mode: a.hop < 1 ? 'foot' : s.side ? 'hang' : i === 0 ? 'drive' : 'ride', ground: a.hop >= 1, dt, gx: this.gx * (this.o.calm ? 0.7 : 1), gz: this.gz, steer: v.truck.steer, rev: v.truck.rev, suck, aim: p?.aim ?? 0, brace: p?.brace ?? 0, wide: v.upgrades.includes('sucker'), side: s.side, horn: v.truck.horn, mark: v.mark && i > 0 ? (v.nav && v.nav.turn > 0 ? -1 : 1) : 0 }; a.b.update(st);
    };
    const mk = (temper: number, p: V3): Actor => { const b = new Beaver(temper); this.world.add(b.root); return { b, mode: '', hop: 1, from: T3(p), pos: T3(p), moved: false, still: 0 }; };
    for (const p of v.players) {
      keep.add(p.id); let a = this.crew.get(p.id); if (a && a.b.temper !== p.temper) { this.world.remove(a.b.root); this.crew.delete(p.id); a = undefined; }
      if (!a) { a = mk(p.temper, p.p); this.crew.set(p.id, a); if (v.phase === 'prep' && v.t < 2) { a.b.planY = Math.PI; } else a.moved = true; } a.b.root.visible = p.on || p.mode === 'seat';
      if (p.mode === 'seat') { up(a, p, p.seat); continue; }
      const sp = Math.hypot(p.v[0], p.v[2]); if (a.mode === 'seat') { a.hop = 0; a.from.copy(a.pos); } a.mode = p.mode; a.hop = Math.min(1, a.hop + dt / 0.45); const w = T3(p.p); if (a.hop < 1) { const h = smooth(0, 1, a.hop); w.copy(a.from.clone().lerp(w, h)).y += Math.sin(h * Math.PI) * 1.2; } a.pos.copy(w);
      a.still = sp > 0.4 || p.use > 0 || p.kelle ? 0 : a.still + dt; if (!a.moved && sp > 0.6) { a.moved = true; a.b.play('flip', true); }
      const tgt = this.lookAt(p, v); a.b.update({ p: w, yaw: p.yaw, v: T3(p.v), mode: p.mode, ground: p.ground || a.hop < 1, dt, tool: p.tool, use: p.use, gnaw: p.tool === 'zaehne', board: (p.tool === 'rinne' || p.tool === 'wand') && (p.use > 0 || !!p.ghost), kelle: p.kelle, seal: !!p.sealing, look: tgt, plan: v.phase === 'prep' && (!a.moved || (a.still > 3.2 && a.still < 9)) ? 1 : 0, mood: v.phase === 'flow' ? 0.4 : 0 });
    }
    for (const [id, a] of this.crew) if (!keep.has(id)) { this.world.remove(a.b.root); this.crew.delete(id); }
    // Der vierte Mann: ohne spielerische Wirkung, dafür Anzeige für die Querkraft
    const want = v.players.filter((p) => p.on).length < 3 && v.map !== 'home'; if (!want) { if (this.statist) { this.world.remove(this.statist.b.root); this.statist = null; } return; }
    if (!this.statist) { const used = v.players.map((p) => p.temper), tm = [3, 1, 2, 0].find((x) => !used.includes(x)) ?? 3; this.statist = mk(tm, v.truck.p); this.statist.hop = 0; }
    const s = this.statist, off = this.truck.root.localToWorld(V(-2.35, 0, 1.0)); off.y = this.land.ground.floor(off.x, off.z, 99);
    if (v.phase === 'prep' || v.phase === 'flow' || v.phase === 'decide') { s.mode = 'foot'; s.pos.copy(off); const m = this.crew.get(this.me)?.pos ?? off, gold = v.gold.length ? V(v.gold[1], v.gold[2], v.gold[3]) : v.coin ? T3(v.coin) : m.clone().add(V(0, 1, 0)), yaw = (s.awayT ?? 0) > 0 ? s.away! + 0.5 : Math.atan2(-(gold.x - off.x), -(gold.z - off.z)); s.awayT = Math.max(0, (s.awayT ?? 0) - dt); s.still += dt; const prev = s.b.root.rotation.y; void prev; s.from.x = lerpAng(s.from.x, yaw, 1 - Math.exp(-dt * 5)); if (v.phase === 'flow' && this.ready('statist', 3.4)) s.b.play(s.b.temper === 1 ? 'clap' : this.pick<Emote>(['clap', 'nervous', 'calm'])); s.b.update({ p: s.pos, yaw: s.from.x, v: V(), mode: 'foot', ground: true, dt, look: gold, plan: v.phase === 'prep' ? 0.0 : 0 }); return; }
    if (v.phase === 'board' && v.pt < 0.95) { s.mode = 'foot'; const w = this.truck.root.localToWorld(V(-1.75, 0, 1.3)); w.y = off.y + 0.45; s.pos.copy(w); s.b.update({ p: w, yaw: angDiff(this.truckYaw(v) - Math.PI / 2, 0), v: V(), mode: 'foot', ground: true, dt }); return; }
    up(s, null, v.map === 'downtown' ? 2 : 3); // auf der Kurvenaussenseite der Karte, damit er in den engen Bögen waagrecht hängt
  }
  private truckYaw(v: View) { const f = V(0, 0, -1).applyQuaternion(new THREE.Quaternion(...v.truck.q)); return Math.atan2(-f.x, -f.z); }
  private lookAt(p: PlayerView, v: View): THREE.Vector3 | null { if (v.coin) return T3(v.coin); if (v.gold.length > 8) { let b: V3 | null = null, bd = 99; for (let i = 0; i < v.gold.length; i += 12) { const d = Math.hypot(v.gold[i + 1] - p.p[0], v.gold[i + 3] - p.p[2]); if (d < bd) { bd = d; b = [v.gold[i + 1], v.gold[i + 2], v.gold[i + 3]]; } } return b && T3(b); } if (p.target.startsWith('slot:')) { const d = this.land.pieces.get(p.target.slice(5))?.def; if (d) return T3(d.a).lerp(T3(d.b), 0.5); } const o = v.players.find((q) => q.id !== p.id && Math.hypot(q.p[0] - p.p[0], q.p[2] - p.p[2]) < 3.5); return o ? T3(o.p).add(V(0, 1, 0)) : null; }
  /** Punkt der Welt auf den Bildschirm, x und y in Pixeln, z < 1 sichtbar */
  project(p: V3 | THREE.Vector3) { const q = (Array.isArray(p) ? T3(p) : p.clone()).project(this.rig.cam); return { x: ((q.x + 1) / 2) * innerWidth, y: ((1 - q.y) / 2) * innerHeight, front: q.z < 1 }; }
}
const lerpAng = (a: number, b: number, k: number) => a + angDiff(b, a) * k;
void lerp;
