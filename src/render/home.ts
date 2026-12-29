import * as THREE from 'three';
import { clamp, smooth } from '../core/math';
import type { MapDef } from '../sim/maps/types';
import type { Result, View } from '../sim/types';
import type { Land } from './land';
import { mat4, plank } from './land';
import { make, merge, type Inst } from './models';
import type { Stage } from './stage';
import { uber } from './uber';

export type SceneKind = 'ankunft' | 'perfekt' | 'dollar' | null;
export interface HomeInfo { balance: number; earned: number; statue: boolean; smallest: number; van: boolean; vehicle: string; mill: boolean }
/** Versteck: Gebäude, Stationen und Szenen nach dem Überfall. Jede Szene ist mit einer Taste überspringbar. */
export class HomeScene {
  root = new THREE.Group(); safe: Inst; haus: Inst; bau: Inst; statue: Inst; pile: Inst; parked: THREE.Group | null = null; board: Inst; glas: Inst; urk: Inst; coin: Inst; lift: Inst; bahre: Inst; zettel: THREE.Object3D; info: HomeInfo | null = null; kind: SceneKind = null; t = 0; doorK = 0; clang = false; landed = false; solo = true; fill = 0; sound: ((k: string) => void) | null = null;
  constructor(readonly m: MapDef, readonly land: Land) {
    const put = (n: string, x: number, z: number, yaw = 0, s = 1, up = 0) => { const g = make(n, { fine: true }); g.position.set(x, m.height(x, z) + up, z); g.rotation.y = yaw; g.scale.setScalar(s); this.root.add(g); return g; };
    this.safe = put('grosstresor', 0, -13); this.haus = put('schiefhaus', -13, -13, 0.12); this.bau = put('biberbau', -13, -14, 0.2, 1.05, -0.1); this.board = put('kartenbrett', -6.2, -7.2, 0.18, 1.05); this.statue = put('statue', -20.5, -3.4, 0.8, 1.25); this.pile = put('haufen', 0, -13.4, 0, 1, 0.16);
    this.glas = put('glas', 1.6, -7.8, 0, 1.15, 0.72); this.coin = put('muenze_fein', 1.6, -7.8, 0, 1.6); this.urk = put('urkunde', 3.05, -10.6, 0, 1.2, 3.1); this.lift = put('stapler', 9, -6, Math.PI / 2, 1.1); this.bahre = put('trage', 9, -6, 0, 1.1);
    const stand = new THREE.Mesh(merge([{ g: plank(0.9, 0.12, 0.7, 'plank'), m: mat4([0, 0.66, 0]) }, { g: plank(0.12, 0.66, 0.5, 'rail'), m: mat4([-0.3, 0.33, 0]) }, { g: plank(0.12, 0.66, 0.5, 'rail'), m: mat4([0.3, 0.33, 0]) }]), uber({ fine: true })); stand.castShadow = stand.receiveShadow = true; stand.position.set(1.6, m.height(1.6, -7.8), -7.8); this.root.add(stand);
    this.zettel = new THREE.Mesh(plank(0.42, 0.02, 14, 'paper', 1, 0.3), uber({ fine: true })); this.zettel.position.set(6, m.height(6, -5) + 0.05, -5.2); this.zettel.rotation.y = Math.PI / 2; this.root.add(this.zettel);
    for (const o of [this.bau, this.statue, this.pile, this.coin, this.lift, this.bahre, this.zettel]) o.visible = false; this.urk.visible = false;
  }
  set(i: HomeInfo) {
    this.info = i; this.haus.visible = !i.statue; this.bau.visible = this.statue.visible = i.statue; this.fill = i.balance <= 0 ? 0 : clamp(Math.cbrt(i.balance / 40000), 0.12, 1.25);
    if (this.parked) this.root.remove(this.parked); this.parked = null; if (i.van) { const n = i.vehicle === 'van' ? 'pickup' : 'van', g = make(n, { fine: true }); for (const k of ['gurt1', 'gurt2', 'bordwand']) if (g.parts[k]) g.parts[k].visible = false; const r = n === 'van' ? 'rad_van' : 'rad', wx = n === 'van' ? 1.05 : 1.15, wz = n === 'van' ? 1.55 : 1.95, wy = n === 'van' ? 0.48 : 0.52; for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const w = make(r); w.position.set(sx * wx, wy, sz * wz); w.rotation.y = sx > 0 ? 0 : Math.PI; g.add(w); } g.position.set(20, this.m.height(20, -2.5), -2.5); g.rotation.y = 0.5; this.root.add(g); this.parked = g; }
  }
  play(k: SceneKind, solo = true) { this.kind = k; this.t = 0; this.solo = solo; this.clang = this.landed = false; }
  skip() { if (this.kind) this.t = Math.max(this.t, 6); }
  static kindOf(r: Result): SceneKind { return r.kind !== 'paid' ? null : r.paid === 1 ? 'dollar' : r.clean ? 'perfekt' : 'ankunft'; }
  update(_v: View, dt: number, t: number, s: Stage) {
    this.t += dt; const k = this.kind, i = this.info, open = k ? smooth(0.4, 1.2, this.t) : i && i.balance > 0 ? 0.55 : 0.12; this.doorK += (open - this.doorK) * Math.min(1, dt * 5); this.safe.parts.tuer.rotation.y = -this.doorK * 2.0;
    const grow = k ? smooth(0.7, 1.5, this.t) : 1, f = this.fill * grow; this.pile.visible = f > 0.05; this.pile.scale.set(f * 2.3, f * 1.8 * (1 + (k ? Math.sin(Math.min(1, Math.max(0, this.t - 0.7)) * 9) * 0.12 * (1 - grow) : 0)), f * 1.6);
    const y0 = this.m.height(1.6, -7.8) + 0.72; this.glas.visible = !!i && i.earned > 0;
    // perfekte Flucht: letzte Münze ins Glas, danach fällt die Urkunde
    const pf = k === 'perfekt'; if (pf) { const u = clamp((this.t - 1.6) / 0.9, 0, 1); this.coin.visible = this.t > 1.6; this.coin.position.set(1.6, u < 1 ? y0 + 2.4 * (1 - u * u) + 0.2 : y0 + 0.12, -7.8); this.coin.rotation.set(u < 1 ? t * 9 : Math.PI / 2, 0, 0); if (u >= 1 && !this.clang) { this.clang = true; this.sound?.('glas'); } const q = clamp((this.t - 3.1) / 0.42, 0, 1), y = this.m.height(3.05, -10.6); this.urk.visible = this.t > 0.4; const sw = this.t < 3.1 ? Math.sin(this.t * 9) * 0.03 + (this.t > 2.6 ? 0.25 : 0) : 0; this.urk.rotation.set(-q * 1.35, 0, sw + q * 0.35); this.urk.position.set(3.05 + q * 0.3, y + 3.1 - (3.1 - 0.12) * q * q, -10.55 + q * 0.9); if (q >= 1 && !this.landed) { this.landed = true; this.sound?.('urkunde'); s.fx.dust([this.urk.position.x, this.urk.position.y, this.urk.position.z], 6, 0.5); } } else { this.urk.visible = !!i && i.earned > 0 && !k; this.urk.position.set(3.05, this.m.height(3.05, -10.6) + 3.1, -10.6); this.urk.rotation.set(0, 0, 0.14); if (!k) this.coin.visible = false; }
    // genau ein Dollar: viel zu grosses Transportmittel, Quittung bis zur Tür
    const dl = k === 'dollar', car = this.solo ? this.lift : this.bahre; this.lift.visible = dl && this.solo; this.bahre.visible = dl && !this.solo; this.zettel.visible = dl && this.t > 2.6; if (dl) { const u = smooth(0.2, 2.4, this.t), x = 11 - u * 9.2, z = -6.4, y = this.m.height(x, z); car.position.set(x, y + (this.solo ? 0 : 0.38) + Math.abs(Math.sin(this.t * 7)) * 0.03 * (1 - u), z); car.rotation.y = this.solo ? Math.PI / 2 : 0; this.coin.visible = true; this.coin.position.set(x - (this.solo ? 1.3 : 0), y + (this.solo ? 0.24 : 0.98), z); this.coin.rotation.set(Math.PI / 2, 0, 0); const r = smooth(2.6, 4.2, this.t); this.zettel.scale.set(1, 1, Math.max(0.02, r)); this.zettel.position.x = 1 + 7 * r; }
  }
}
