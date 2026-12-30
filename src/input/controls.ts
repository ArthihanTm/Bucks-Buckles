import { clamp } from '../core/math';
import { idle, type Input } from '../sim/types';

export type Act = 'vor' | 'zurueck' | 'links' | 'rechts' | 'werkzeug' | 'kelle' | 'handeln' | 'sprung' | 'naechstes' | 'voriges' | 'drehen' | 'muenze' | 'hupe' | 'hinten' | 'weg' | 'sauger' | 'aufrichten' | 'markieren' | 'pause';
export const ACTS: { id: Act; name: string; def: string[]; pad?: number }[] = [
  { id: 'vor', name: 'Vorwärts, Gas', def: ['KeyW', 'ArrowUp'] }, { id: 'zurueck', name: 'Zurück, Bremse', def: ['KeyS', 'ArrowDown'] }, { id: 'links', name: 'Links, lenken, abstützen', def: ['KeyA', 'ArrowLeft'] }, { id: 'rechts', name: 'Rechts, lenken, abstützen', def: ['KeyD', 'ArrowRight'] },
  { id: 'werkzeug', name: 'Werkzeug benutzen', def: ['Mouse0', 'KeyF'], pad: 7 }, { id: 'kelle', name: 'Kelle: halten dichtet ab, tippen schlägt', def: ['Mouse2', 'KeyQ'], pad: 6 }, { id: 'handeln', name: 'Handeln, bestätigen', def: ['KeyE'], pad: 0 }, { id: 'sprung', name: 'Springen, Surfen, Handbremse', def: ['Space'], pad: 2 },
  { id: 'naechstes', name: 'Nächstes Werkzeug', def: ['WheelDown', 'Digit3'], pad: 15 }, { id: 'voriges', name: 'Voriges Werkzeug', def: ['WheelUp', 'Digit4'], pad: 14 }, { id: 'drehen', name: 'Bauteil drehen', def: ['KeyR'], pad: 5 }, { id: 'muenze', name: 'Probemünze werfen', def: ['KeyT'], pad: 3 }, { id: 'weg', name: 'Letztes Bauteil zurücknehmen', def: ['KeyZ', 'Backspace'], pad: 13 },
  { id: 'hupe', name: 'Hupe', def: ['KeyH'], pad: 1 }, { id: 'sauger', name: 'Sauger auf der Fahrt', def: ['Mouse0', 'KeyF'], pad: 5 }, { id: 'hinten', name: 'Blick nach hinten', def: ['KeyC'], pad: 3 }, { id: 'aufrichten', name: 'Fahrzeug aufrichten', def: ['KeyR'], pad: 12 }, { id: 'markieren', name: 'Abzweigung markieren (Mitfahrende)', def: ['KeyM', 'KeyE'], pad: 4 }, { id: 'pause', name: 'Pause', def: ['Escape', 'KeyP'], pad: 9 },
];
export type Binds = Partial<Record<Act, string[]>>;
const NAMES: Record<string, string> = { Space: 'Leertaste', Mouse0: 'Linke Maustaste', Mouse1: 'Mausrad', Mouse2: 'Rechte Maustaste', WheelUp: 'Rad hoch', WheelDown: 'Rad runter', Escape: 'Esc', Backspace: '⌫', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', ShiftLeft: 'Shift', ControlLeft: 'Ctrl', Enter: 'Enter', Tab: 'Tab' };
let layout: Map<string, string> | null = null;
void (navigator as unknown as { keyboard?: { getLayoutMap(): Promise<Map<string, string>> } }).keyboard?.getLayoutMap().then((m) => (layout = m)).catch(() => {});
export const keyName = (c: string) => NAMES[c] ?? layout?.get(c)?.toUpperCase() ?? c.replace(/^(Key|Digit)/, '');
const PAD = ['A', 'B', 'X', 'Y', 'LB', 'RB', 'LT', 'RT', 'View', 'Menü', 'L3', 'R3', '↑', '↓', '←', '→'];
export type Device = 'key' | 'pad' | 'touch';
export interface CtlOpts { sens: number; invert: boolean; assist: boolean; binds: Binds }

/** Sammelt Tastatur, Maus, Gamepad und Touch und übersetzt sie in Eingaben der Simulation. */
export class Controls {
  down = new Set<string>(); masked = new Set<string>(); touch: Partial<Record<Act, boolean>> = {}; stick = { x: 0, y: 0 }; yaw = 0; pitch = 0; look = 0; lookT = 9; device: Device = matchMedia('(pointer: coarse)').matches ? 'touch' : 'key'; steer = 0; pressed = new Set<Act>(); prev = new Set<Act>(); active = true; pad: Gamepad | null = null; ax = [0, 0, 0, 0]; drag: number | null = null; moved = false; onLost: (() => void) | null = null; locked = false; capture: ((c: string) => void) | null = null; touchMask = false;
  constructor(readonly el: HTMLElement, public o: CtlOpts) {
    const press = (c: string) => { if (this.capture) { const f = this.capture; this.capture = null; f(c); return true; } this.down.add(c); this.fresh.add(c); this.device = 'key'; return false; };
    addEventListener('keydown', (e) => { if (e.repeat && !this.capture) { if (this.active && /Arrow|Space|Backspace/.test(e.code)) e.preventDefault(); return; } const t = e.target as HTMLElement; if (t.matches?.('input, textarea, select')) return; if (press(e.code) || (this.active && /Arrow|Space|Backspace|Tab/.test(e.code) && !t.matches?.('button, a, [tabindex]'))) e.preventDefault(); });
    addEventListener('keyup', (e) => { this.down.delete(e.code); this.masked.delete(e.code); });
    addEventListener('blur', () => this.clear()); document.addEventListener('visibilitychange', () => { if (document.hidden) this.clear(); }); addEventListener('contextmenu', (e) => { if (this.active || (e.target as HTMLElement).tagName === 'CANVAS') e.preventDefault(); });
    el.addEventListener('pointerdown', (e) => { if (e.pointerType !== 'mouse') return; if (this.active && !this.locked && document.pointerLockElement !== el) { const r = el.requestPointerLock?.() as unknown as Promise<void> | undefined; r?.catch?.(() => {}); } press(`Mouse${e.button}`); });
    addEventListener('pointerup', (e) => { if (e.pointerType === 'mouse') { this.down.delete(`Mouse${e.button}`); this.masked.delete(`Mouse${e.button}`); } });
    addEventListener('pointercancel', () => this.clear());
    document.addEventListener('pointerlockchange', () => { const on = document.pointerLockElement === el, was = this.locked; this.locked = on; if (!on) { for (const c of [...this.down]) if (c.startsWith('Mouse')) this.down.delete(c); if (was && !this.letGo) { this.clear(); this.onLost?.(); } this.letGo = false; } });
    addEventListener('mousemove', (e) => { if (!this.active || (!this.locked && !(e.buttons & 3))) return; const k = 0.0023 * this.o.sens; this.turn(-e.movementX * k, -e.movementY * k); });
    addEventListener('wheel', (e) => { if (!this.active) return; const c = e.deltaY > 0 ? 'WheelDown' : 'WheelUp'; if (this.capture) { press(c); return; } this.wheel = c; }, { passive: true });
  }
  wheel = ''; private letGo = false;
  /** Antipper, die kürzer sind als ein Bild: gelten trotzdem für genau ein Bild, auch bei niedriger Bildrate */
  private fresh = new Set<string>(); private brief = new Set<string>();
  tap(a: Act) { this.touch[a] = true; this.fresh.add(`touch:${a}`); }
  /** Zeiger absichtlich freigeben, ohne dass daraus eine Pause wird */
  release() { if (document.pointerLockElement) { this.letGo = true; document.exitPointerLock(); } }
  grab() { if (this.device === 'key' && !document.pointerLockElement) { const r = this.el.requestPointerLock?.() as unknown as Promise<void> | undefined; r?.catch?.(() => {}); } }
  turn(x: number, y: number) { this.yaw += x; this.pitch = clamp(this.pitch + (this.o.invert ? -y : y), -0.85, 0.75); this.look = clamp(this.look + x, -2.4, 2.4); this.lookT = 0; }
  /** alles loslassen: Fokusverlust, Pause, unterbrochene Berührung */
  clear() { this.down.clear(); this.fresh.clear(); this.brief.clear(); this.touch = {}; this.stick = { x: 0, y: 0 }; this.steer = 0; }
  /** Beim Phasenwechsel gilt eine gehaltene Taste erst nach dem Loslassen wieder */
  latch() { for (const c of this.down) if (!/Key[WASD]|Arrow/.test(c)) this.masked.add(c); this.fresh.clear(); this.brief.clear(); this.touchMask = Object.values(this.touch).some(Boolean); this.padMask = this.pad ? this.pad.buttons.map((b) => b.pressed) : []; this.look = 0; }
  private padMask: boolean[] = [];
  codes(a: Act) { return this.o.binds[a] ?? ACTS.find((x) => x.id === a)!.def; }
  is(a: Act): boolean {
    if ((this.touch[a] || this.brief.has(`touch:${a}`)) && !this.touchMask) return true; for (const c of this.codes(a)) if (((this.down.has(c) || this.brief.has(c)) && !this.masked.has(c)) || this.wheel === c) return true;
    const p = ACTS.find((x) => x.id === a)!.pad; return p !== undefined && !!this.pad?.buttons[p]?.pressed && !this.padMask[p];
  }
  label(a: Act): string { if (this.device === 'pad') { const p = ACTS.find((x) => x.id === a)!.pad; return p === undefined ? '' : PAD[p]; } if (this.device === 'touch') return ''; return keyName(this.codes(a)[0]); }
  /** einmal je Bild */
  poll(dt: number) {
    const g = [...(navigator.getGamepads?.() ?? [])].find((x) => x?.connected && x.mapping === 'standard') ?? null; this.pad = g;
    if (g) { const dz = (v: number) => (Math.abs(v) < 0.16 ? 0 : (v - Math.sign(v) * 0.16) / 0.84); this.ax = g.axes.map(dz); if (g.buttons.some((b) => b.pressed) || this.ax.some((v) => Math.abs(v) > 0.2)) this.device = 'pad'; this.padMask = this.padMask.map((m, i) => m && g.buttons[i]?.pressed); if (this.active && (this.ax[2] || this.ax[3])) this.turn(-this.ax[2] * Math.abs(this.ax[2]) * dt * 3.2 * this.o.sens, -this.ax[3] * Math.abs(this.ax[3]) * dt * 2.2 * this.o.sens); } else this.ax = [0, 0, 0, 0];
    this.brief = this.fresh; this.fresh = new Set(); if (this.touchMask && !Object.values(this.touch).some(Boolean)) this.touchMask = false; const now = new Set<Act>(); for (const a of ACTS) if (this.is(a.id)) now.add(a.id); this.pressed = new Set([...now].filter((a) => !this.prev.has(a))); this.prev = now; this.wheel = ''; this.lookT += dt;
  }
  hit(a: Act) { return this.pressed.has(a); }
  /** Eingabe für die Simulation. seat: -1 zu Fuss, 0 am Steuer, ab 1 Mitfahrt */
  input(seat: number, dt: number, assist = 0): Input {
    const i = idle(); i.yaw = this.yaw; i.pitch = this.pitch; if (!this.active) return i; const x = (this.is('rechts') ? 1 : 0) - (this.is('links') ? 1 : 0), z = (this.is('vor') ? 1 : 0) - (this.is('zurueck') ? 1 : 0), lx = this.ax[0] || this.stick.x, ly = this.ax[1] || this.stick.y;
    if (seat < 0) { i.mx = clamp(x + lx, -1, 1); i.mz = clamp(z - ly, -1, 1); i.use = this.is('werkzeug'); i.kelle = this.is('kelle'); i.jump = this.is('sprung'); this.steer = 0; if (i.mx || i.mz) this.moved = true; return i; }
    if (this.lookT > 0.7 || this.device !== 'key') this.look += (0 - this.look) * Math.min(1, dt * 4); const pad = this.device === 'pad' && this.pad;
    if (seat === 0) {
      const an = Math.abs(lx) > 0.02 ? Math.sign(lx) * Math.pow(Math.abs(lx), 1.35) : 0, want = clamp(x + an, -1, 1), rate = an ? 14 : Math.sign(want) !== Math.sign(this.steer) || !want ? 9 : 5.5; this.steer += clamp(want - this.steer, -rate * dt, rate * dt);
      i.steer = clamp(this.steer + (this.o.assist ? assist * (1 - Math.abs(this.steer) * 0.75) : 0), -1, 1); i.gas = pad ? this.pad!.buttons[7].value : this.is('vor') ? 1 : 0; i.brake = pad ? this.pad!.buttons[6].value : this.is('zurueck') ? 1 : 0; i.hand = pad ? !!this.pad!.buttons[0].pressed && !this.padMask[0] : this.is('sprung'); i.horn = this.is('hupe'); i.suck = this.is('sauger'); return i;
    }
    i.brace = Math.abs(lx) > 0.5 ? Math.sign(lx) : x; i.suck = this.is('sauger'); i.aim = Math.abs(this.look) > 0.25 ? -Math.sign(this.look) : 0; i.horn = this.is('hupe'); return i;
  }
}
