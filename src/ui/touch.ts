import type { Act, Controls } from '../input/controls';
import type { View } from '../sim/types';
import { el } from './hud';
import { ICON } from './icons';

interface B { a: Act; ic: string; l: string; x: string; y: string; big?: boolean; tap?: () => void }
/** Bedienung für Daumen: links bewegen oder lenken, rechts Blick und Tasten. Alle Ziele mindestens 64 px. */
export class Touch {
  root: HTMLElement; area: HTMLElement; mode = ''; stick: HTMLElement; id: number | null = null; o = { x: 0, y: 0 }; lookId: number | null = null; l = { x: 0, y: 0 };
  constructor(ui: HTMLElement, readonly c: Controls, readonly cmd: (a: Act) => void) {
    this.root = el('div', { class: 'touch' }); this.area = el('div', { class: 'flaeche' }); this.stick = el('div', { class: 'knueppel' }, el('i')); this.stick.style.display = 'none'; this.root.append(this.area, this.stick); ui.prepend(this.root); this.root.style.display = 'none';
    const A = this.area; A.addEventListener('pointerdown', (e) => { this.c.device = 'touch'; if (e.clientX < innerWidth * 0.46 && this.id === null) { this.id = e.pointerId; this.o = { x: e.clientX, y: e.clientY }; this.stick.style.display = ''; this.place(0, 0); } else if (this.lookId === null) { this.lookId = e.pointerId; this.l = { x: e.clientX, y: e.clientY }; } try { A.setPointerCapture(e.pointerId); } catch { /* Zeiger schon weg */ } });
    A.addEventListener('pointermove', (e) => { if (e.pointerId === this.id) { let dx = (e.clientX - this.o.x) / 52, dy = (e.clientY - this.o.y) / 52; const m = Math.hypot(dx, dy); if (m > 1) { dx /= m; dy /= m; } this.c.stick = { x: Math.abs(dx) < 0.08 ? 0 : dx, y: Math.abs(dy) < 0.08 ? 0 : dy }; this.place(dx, dy); } else if (e.pointerId === this.lookId) { this.c.turn(-(e.clientX - this.l.x) * 0.0062 * this.c.o.sens, -(e.clientY - this.l.y) * 0.005 * this.c.o.sens); this.l = { x: e.clientX, y: e.clientY }; } });
    const end = (e: PointerEvent) => { if (e.pointerId === this.id) { this.id = null; this.c.stick = { x: 0, y: 0 }; this.stick.style.display = 'none'; } if (e.pointerId === this.lookId) this.lookId = null; }; for (const k of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) A.addEventListener(k, end);
    // Das Schild «Zurück auf die Strasse» ist auf dem Handy selbst die Taste, sonst käme niemand mehr aus dem Graben
    const s = ui.querySelector<HTMLElement>('#griff'); if (s) this.press(s, 'aufrichten');
  }
  private place(x: number, y: number) { this.stick.style.left = `${this.o.x - 64}px`; this.stick.style.top = `${this.o.y - 64}px`; (this.stick.firstElementChild as HTMLElement).style.transform = `translate(${x * 42}px,${y * 42}px)`; }
  private btn(b: B) {
    const e = el('button', { 'aria-label': b.l, html: b.ic, ...(b.big ? { class: 'gross' } : {}) }); e.style.cssText = `${b.x};${b.y}`; return this.press(e, b.a, b.tap);
  }
  private press(e: HTMLElement, a: Act, tap?: () => void) {
    const off = () => { e.classList.remove('an'); this.c.touch[a] = false; };
    e.addEventListener('pointerdown', (ev) => { ev.preventDefault(); this.c.device = 'touch'; e.classList.add('an'); this.c.tap(a); tap?.(); try { e.setPointerCapture(ev.pointerId); } catch { /* Zeiger schon weg */ } }); for (const k of ['pointerup', 'pointercancel', 'lostpointercapture'] as const) e.addEventListener(k, off); e.addEventListener('contextmenu', (ev) => ev.preventDefault()); return e;
  }
  /** Tasten passend zur Lage. Anordnung über dem rechten Daumen, Lenken bleibt links frei. */
  update(v: View, me: string, busy: boolean) {
    const p = v.players.find((x) => x.id === me), on = this.c.device === 'touch' && !busy && v.phase !== 'decide' && v.phase !== 'end' && v.phase !== 'board'; const m = !on || !p ? 'aus' : p.mode === 'seat' ? (p.seat === 0 ? 'fahrt' : 'mit') : v.phase === 'home' ? 'hof' : v.phase === 'flow' ? 'fluss' : 'bau'; document.getElementById('ui')!.classList.toggle('finger', this.c.device === 'touch');
    if (m === this.mode) return; this.mode = m; this.root.style.display = m === 'aus' ? 'none' : ''; for (const b of [...this.root.querySelectorAll('button')]) b.remove(); this.c.touch = {}; this.c.stick = { x: 0, y: 0 }; this.id = this.lookId = null; this.stick.style.display = 'none'; if (m === 'aus') return;
    const R = (n: number) => `right:calc(${n}px + env(safe-area-inset-right))`, D = (n: number) => `bottom:calc(${n}px + env(safe-area-inset-bottom))`, L = (n: number) => `left:calc(${n}px + env(safe-area-inset-left))`; const l: B[] = [];
    if (m === 'fahrt') l.push({ a: 'vor', ic: ICON.jump, l: 'Gas', x: R(18), y: D(20), big: true }, { a: 'zurueck', ic: ICON.brake, l: 'Bremse und rückwärts', x: R(112), y: D(20), big: true }, { a: 'sprung', ic: ICON.block, l: 'Handbremse', x: R(28), y: D(114) }, { a: 'sauger', ic: ICON.suck, l: 'Sauger', x: R(102), y: D(114) }, { a: 'hupe', ic: ICON.horn, l: 'Hupe', x: R(206), y: D(20) }, { a: 'hinten', ic: ICON.back, l: 'Blick nach hinten', x: R(206), y: D(94) });
    else if (m === 'mit') l.push({ a: 'sauger', ic: ICON.suck, l: 'Sauger', x: R(18), y: D(20), big: true }, { a: 'markieren', ic: ICON.check, l: 'Abzweigung markieren', x: R(112), y: D(30) }, { a: 'links', ic: ICON.tilt, l: 'Links abstützen', x: L(18), y: D(20), big: true }, { a: 'rechts', ic: ICON.tilt, l: 'Rechts abstützen', x: L(112), y: D(20), big: true }, { a: 'hinten', ic: ICON.back, l: 'Blick nach hinten', x: R(28), y: D(114) });
    else { l.push({ a: 'handeln', ic: ICON.hand, l: 'Handeln', x: R(18), y: D(20), big: true }, { a: 'sprung', ic: ICON.jump, l: m === 'fluss' ? 'Springen und surfen' : 'Springen', x: R(112), y: D(20) }); if (m !== 'hof') l.push({ a: 'werkzeug', ic: ICON.plank, l: 'Werkzeug benutzen', x: R(24), y: D(114), big: true }, { a: 'kelle', ic: ICON.kelle, l: 'Kelle', x: R(116), y: D(94) }, { a: 'naechstes', ic: ICON.schaufel, l: 'Nächstes Werkzeug', x: R(186), y: D(20) }, { a: 'drehen', ic: ICON.rotate, l: 'Bauteil drehen', x: R(190), y: D(94) }); if (m === 'bau') l.push({ a: 'muenze', ic: ICON.coin, l: 'Probemünze werfen', x: R(28), y: D(208) }); }
    for (const b of l) this.root.append(this.btn(b));
  }
}
