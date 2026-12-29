import { Clock } from '../core/clock';
import type { Cmd, Ev, Input, View } from '../sim/types';
import type { Career } from '../sim/career';
import { World, type Save, type WorldOpts } from '../sim/world';
import { blend } from './interp';

/** Was die Oberfläche von einem laufenden Spiel braucht, lokal oder über das Netz */
export interface Session { readonly me: string; readonly online: boolean; view: View; ready: boolean; input(i: Input): void; command(c: Cmd): void; update(dt: number): Ev[]; dispose(): void; career: Career | null; code: string; leader: boolean; paused: boolean }

export class LocalSession implements Session {
  readonly me = 'ich'; readonly online = false; career = null; code = ''; leader = true; ready = true; world: World; clock = new Clock(); a: View; b: View; view: View; paused = false; ms = 0;
  constructor(o: WorldOpts | { save: Save } | { world: World }, name: string, temper: number, assist = false) { this.world = 'world' in o ? o.world : 'save' in o ? World.load(o.save) : new World(o); if (!this.world.player(this.me)) this.world.addPlayer(this.me, name, temper); this.world.assist = assist; this.a = this.b = this.view = this.world.view(); }
  input(i: Input) { this.world.player(this.me)!.input = i; }
  command(c: Cmd) { if (!this.paused) this.world.command(this.me, c); }
  update(dt: number) {
    if (this.paused) return []; let n = 0; const t0 = performance.now(), al = this.clock.advance(dt, () => { this.world.step(); n++; this.a = this.b; this.b = this.world.view(); }, 5); if (n) this.ms += ((performance.now() - t0) / n - this.ms) * 0.05; this.view = blend(this.a, this.b, al); return this.world.takeEvents();
  }
  dispose() { this.world.dispose(); }
}
