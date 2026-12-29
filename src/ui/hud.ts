import { HEIST } from '../config';
import { clamp } from '../core/math';
import { MAPS } from '../sim/maps';
import type { Hint } from '../game/guide';
import type { Controls } from '../input/controls';
import type { Stage } from '../render/stage';
import { TOOLS, type Ev, type View } from '../sim/types';
import { ICON, arrow } from './icons';
import { cause, money } from './texts';

export const el = <K extends keyof HTMLElementTagNameMap>(t: K, a: Record<string, string> = {}, ...c: (Node | string)[]) => { const e = document.createElement(t); for (const [k, v] of Object.entries(a)) k === 'html' ? (e.innerHTML = v) : e.setAttribute(k, v); e.append(...c); return e; };
const loot = `<div class="z a"><span class="ic">${ICON.coin}</span><span class="zahl"></span></div><div class="z s"><span class="ic">${ICON.buckle}</span><span class="zahl"></span><small></small></div><div class="gurt"><i class="r"></i><i class="g"></i><u></u></div><div class="f"><span></span><span></span></div>`;
const TCOL = ['#dfe45a', '#c98a55', '#8d8683', '#5a3a34'];

export class Hud {
  root: HTMLElement; q: Record<string, HTMLElement> = {}; txt = new Map<string, string>(); money = -1; tipT = 0; shown = ''; cops: HTMLElement[] = []; lastTurn = ''; live: HTMLElement;
  constructor(ui: HTMLElement, readonly pick: (c: 'flee' | 'bonus') => void, readonly menu: () => void) {
    this.root = el('div', { class: 'hud', html: `
<div id="titel" class="schild n weg"><h1>Bucks <em>&amp;</em><br>Buckles</h1><p>Steal the cash.<br>Survive the ride.</p></div><div id="ort" class="schild weg"><b></b><span></span></div><div id="kasse" class="schild weg"><span class="ic">${ICON.vault}</span><span class="zahl"></span></div>
<div id="ziel" class="schild n weg"><span></span><kbd></kbd></div><div id="pin" class="weg"><i></i><b></b></div><div id="griff" class="schild weg"><kbd></kbd><span class="ic"></span><span class="tx"></span></div>
<div id="werk" class="schild weg">${TOOLS.map((t) => `<span class="t" data-t="${t}">${ICON[t]}</span>`).join('')}<span class="br"><span class="ic">${ICON.plank}</span><span class="zahl"></span></span></div>
<div id="uhr" class="schild weg"><span>Ladestopp in</span><span class="zahl"></span></div><div id="fluss" class="beute schild n weg">${loot}</div>
<div id="wahl" class="schild n weg" role="group" aria-label="Entscheidung"><h2>Der zweite Tresor lächelt</h2><p></p><div class="gurt" style="margin:0 0 1.1em"><i class="r"></i><i class="g"></i><i class="h"></i><u></u></div><div class="kn"><button class="knopf rot" data-c="flee">Jetzt fliehen<small></small></button><button class="knopf" data-c="bonus">Zweiten Tresor öffnen<small></small></button></div></div>
<div id="pfeil" class="weg"></div><span id="weite" class="schild weg"></span><div id="tempo" class="schild n weg"><b class="zahl" style="font-weight:400"></b><span>km/h</span></div><div id="beute" class="beute schild n weg">${loot}</div>
<div class="rand l schild weg" id="randl"><span class="ic">${ICON.tilt}</span></div><div class="rand r schild weg" id="randr"><span class="ic">${ICON.tilt}</span></div>
<div id="haft" class="schild weg">Weiterfahren, sonst klicken die Handschellen<div class="gurt"><i></i></div></div><div id="sperre" class="schild weg"><span class="ic">${ICON.block}</span><span class="tx"></span></div>
<div id="tipp" class="schild weg"></div><div id="crew" class="schild weg"></div><div id="meld"></div><div id="post" aria-live="polite"></div><div id="netz" class="schild weg" role="status">Verbindung weg. Dein Platz bleibt reserviert, ich versuche es weiter.</div>` });
    this.live = el('div', { class: 'vh', 'aria-live': 'polite' }); const mk = el('button', { id: 'menuk', class: 'knopf', 'aria-label': 'Menü öffnen', html: ICON.menu }); mk.onclick = () => menu(); this.root.append(mk, this.live); ui.append(this.root);
    for (const e of this.root.querySelectorAll<HTMLElement>('[id]')) this.q[e.id] = e;
    for (let i = 0; i < 3; i++) { const c = el('div', { class: 'streife schild weg', html: `<span class="ic">${ICON.cap}</span><span class="tx"></span>` }); this.root.append(c); this.cops.push(c); }
    for (const b of this.q.wahl.querySelectorAll('button')) b.onclick = () => { if (b.getAttribute('aria-disabled') !== 'true') pick(b.dataset.c as 'flee'); };
  }
  set(e: HTMLElement, k: string, t: string) { if (this.txt.get(k) === t) return; this.txt.set(k, t); e.textContent = t; }
  html(e: HTMLElement, k: string, t: string) { if (this.txt.get(k) === t) return; this.txt.set(k, t); e.innerHTML = t; }
  on(id: string, v: boolean) { this.q[id].classList.toggle('weg', !v); }
  say(t: string) { if (this.live.textContent !== t) this.live.textContent = t; }
  private loot(id: 'fluss' | 'beute', v: View, a: string, b: string) {
    const e = this.q[id], n = v.money.loose + v.money.strapped, z = e.querySelectorAll<HTMLElement>('.zahl'); this.set(z[0], id + 'n', money(n)); this.set(z[1], id + 's', money(v.money.strapped)); (e.querySelector('.s') as HTMLElement).style.display = v.money.strapped ? '' : 'none'; const [r, g] = e.querySelectorAll<HTMLElement>('.gurt i'), u = e.querySelector<HTMLElement>('.gurt u')!; r.style.width = `${(v.money.strapped / v.cap.max) * 100}%`; g.style.width = `${(v.money.loose / v.cap.max) * 100}%`; u.style.left = `${(v.cap.nominal / v.cap.max) * 100}%`;
    const f = e.querySelectorAll<HTMLElement>('.f span'); this.set(f[0], id + 'a', a); this.set(f[1], id + 'b', b); (e.querySelector('.f') as HTMLElement).style.display = a || b ? '' : 'none'; if (n > this.money && this.money >= 0 && v.phase === 'drive') { e.classList.remove('puls'); void e.offsetWidth; e.classList.add('puls'); } this.money = n;
  }
  private fades = 0; private fadeEl: HTMLElement | null = null;
  pop(t: string, sub: string, x: number, y: number, good = false) { const b = el('b', good ? { class: 'gut' } : {}, t); if (sub) b.append(el('small', {}, sub)); b.style.left = `${clamp(x, 90, innerWidth - 90)}px`; b.style.top = `${clamp(y, Math.max(120, innerHeight * 0.24), innerHeight - 120)}px`; const m = this.q.meld; while (m.children.length > 3) m.firstChild!.remove(); m.append(b); setTimeout(() => b.remove(), 1650); }
  /** Nachricht aus der Crew, bleibt ein paar Sekunden am Rand stehen */
  note(t: string, sub = '') { const b = el('div', { class: 'schild' }, el('b', {}, t), sub ? el('small', {}, sub) : ''), m = this.q.post; while (m.children.length > 2) m.firstChild!.remove(); m.append(b); setTimeout(() => { b.classList.add('weg'); setTimeout(() => b.remove(), 260); }, sub ? 5200 : 3400); }
  net(state: string, ping: number) { this.on('netz', state === 'weg'); void ping; }
  event(e: Ev, v: View, s: Stage) {
    const at = s.project(e.p && e.k !== 'hit' ? e.p : [v.truck.p[0], v.truck.p[1] + 3.2, v.truck.p[2]]), x = at.front ? at.x : innerWidth / 2, y = at.front ? at.y : innerHeight * 0.4;
    if (e.k === 'spill' && e.v) this.pop(`−${money(e.v)}`, cause(e.s ?? '').name, x, y - 40); else if (e.k === 'back' && e.v) this.pop(`+${money(e.v)}`, '', x, y - 60, true); else if (e.k === 'fade' && e.v && at.front) { // mehrere Haufen kurz nacheinander ergeben eine Zahl
      if (this.fadeEl?.isConnected) { this.fades += e.v; this.fadeEl.firstChild!.textContent = money(this.fades); } else { this.fades = e.v; this.pop(money(e.v), 'bleibt auf der Strasse', x, y - 30); this.fadeEl = this.q.meld.lastElementChild as HTMLElement; } }
    else if (e.k === 'strapheld') this.pop('Hält', 'Alles festgezurrt', x, y - 40, true); else if (e.k === 'braced') this.pop('Abgestützt', '', x, y - 60, true); else if (e.k === 'coinhit') { this.pop('Treffer', '', x, y - 40, true); this.say('Die Probemünze ist auf der Ladefläche gelandet.'); }
    else if (e.k === 'noboards') { const b = this.q.werk.querySelector('.br')!; b.classList.remove('knapp'); void (b as HTMLElement).offsetWidth; b.classList.add('knapp'); } else if (e.k === 'harvest') this.pop(`+${e.n} ${e.n === 1 ? 'Brett' : 'Bretter'}`, '', x, y - 40, true); else if (e.k === 'landing' && e.v) this.say('Harte Landung'); else if (e.k === 'lap') this.pop(`${Math.floor(e.v!)},${Math.round((e.v! % 1) * 10) % 10} s`, e.n ? `${money(e.n)} verloren` : 'Nichts verloren', innerWidth / 2, innerHeight * 0.4, !e.n); else if (e.k === 'escaped') this.pop('Entwischt', '', innerWidth / 2, innerHeight * 0.4, true);
    if (e.k === 'spill' && e.v) this.say(`${money(e.v)} verloren: ${cause(e.s ?? '').name}`);
  }
  tip(items: [string, string][], dur = 9) { this.tipT = dur; this.html(this.q.tipp, 'tipp', items.map(([k, t]) => `<span>${k.split('|').map((x) => `<kbd>${x}</kbd>`).join('')} ${t}</span>`).join('')); }
  update(v: View, me: string, hint: Hint | null, s: Stage, c: Controls, dt: number, o: { title: boolean; place?: boolean; busy: boolean; home?: { balance: number }; online: boolean; prompt: { id: string; text: string } | null }) {
    const p = v.players.find((x) => x.id === me), foot = (v.phase === 'prep' || v.phase === 'flow') && !o.busy, lap = v.phase === 'home' && p?.mode === 'seat', walk = foot || (v.phase === 'home' && !lap && !o.busy), drive = (v.phase === 'drive' || lap) && !o.busy, L = (a: Parameters<Controls['label']>[0]) => c.label(a);
    if (o.busy || v.phase === 'end') this.q.meld.classList.add('weg'); else this.q.meld.classList.remove('weg');
    this.on('titel', o.title); this.root.parentElement!.classList.toggle('ortsbild', !!o.place); this.root.parentElement!.classList.toggle('titelbild', o.title || !!o.place); this.on('ort', !!o.place); if (o.place && HEIST[v.map as 'smalltown']) { const h = HEIST[v.map as 'smalltown'], e = this.q.ort; this.set(e.querySelector('b')!, 'ort', MAPS[v.map].name); this.set(e.querySelector('span')!, 'ortwert', `Haupttresor ${money(h.main.value)}, Bonus ${money(h.bonus.value)}`); } this.on('kasse', !!o.home && !o.busy && !o.title); if (o.home) this.set(this.q.kasse.querySelector('.zahl')!, 'kasse', money(o.home.balance)); this.tipT -= dt; this.on('tipp', this.tipT > 0 && !o.busy && v.phase !== 'decide' && c.device !== 'touch');
    // Ziel und Handgriff
    this.on('ziel', walk && !!hint); if (hint) { this.set(this.q.ziel.firstElementChild as HTMLElement, 'ziel', hint.text); const k = this.q.ziel.lastElementChild as HTMLElement, l = hint.act ? L(hint.act) : ''; k.style.display = l ? '' : 'none'; this.set(k, 'zielk', l); if (this.shown !== hint.id) { this.shown = hint.id; this.say(hint.text); } }
    const pr = o.prompt; let pin = false; if (walk && hint?.p && !(pr && p && Math.hypot(hint.p[0] - p.p[0], hint.p[2] - p.p[2]) < 2.6)) { const q = s.project(hint.p); let { x, y } = q; const m = 56; if (!q.front) { x = innerWidth - x; y = innerHeight; } const cx = clamp(x, m, innerWidth - m), cy = clamp(y, 150, innerHeight - m); this.q.pin.style.transform = `translate(${cx.toFixed(0)}px,${cy.toFixed(0)}px)`; pin = true; } this.on('pin', pin); if (pin) this.q.pin.style.opacity = '1';
    this.on('griff', !!pr && !o.busy && v.phase !== 'decide'); if (pr) { const a = { interact: 'handeln', use: 'werkzeug', kelle: 'kelle', jump: 'sprung', upright: 'aufrichten' }[pr.id] as 'handeln', l = L(a); this.set(this.q.griff.querySelector('kbd')!, 'grk', l); this.q.griff.querySelector('kbd')!.style.display = l ? '' : 'none'; this.set(this.q.griff.querySelector('.tx')!, 'grt', pr.text); this.html(this.q.griff.querySelector('.ic')!, 'gri', { interact: ICON.hand, use: p ? ICON[p.tool] : ICON.hand, kelle: ICON.kelle, jump: ICON.jump, upright: ICON.rotate }[pr.id] ?? ICON.hand); }
    this.on('werk', foot && !o.title); if (p && this.txt.get('tool') !== p.tool) { this.txt.set('tool', p.tool); for (const t of this.q.werk.querySelectorAll<HTMLElement>('.t')) t.classList.toggle('an', t.dataset.t === p.tool); } this.set(this.q.werk.querySelector('.br .zahl')!, 'br', String(v.boards));
    // Fluss
    const flow = v.phase === 'flow' && !o.busy; this.on('fluss', flow); if (flow) this.loot('fluss', v, v.inflow > 0 ? `Im Tresor ${money(v.inflow)}` : 'Tresor leer', v.money.loose + v.money.strapped >= v.cap.max ? 'Voll' : v.money.loose + v.money.strapped > v.cap.nominal ? 'Überladen' : ''); this.on('uhr', flow && v.stop >= 0 && v.stop <= 6 && v.inflow <= 0); if (v.stop >= 0) this.set(this.q.uhr.querySelector('.zahl')!, 'uhr', String(Math.ceil(v.stop)));
    // Entscheidung
    const dec = v.phase === 'decide' && !o.busy; this.on('wahl', dec); if (dec) this.choice(v, me, o.online);
    // Fahrt
    this.on('tempo', drive); this.on('beute', drive); if (drive) { this.set(this.q.tempo.querySelector('.zahl')!, 'kmh', String(Math.round(Math.abs(v.truck.speed) * 3.6))); this.loot('beute', v, lap ? 'Übungsladung, zählt nicht' : '', ''); }
    const nav = drive ? v.nav : null, far = !nav || nav.d > 70, turn = far ? 0 : nav.turn; this.on('pfeil', !!nav); this.on('weite', !!nav && !far); if (nav) { const k = Math.abs(turn) < 0.35 ? '0' : `${Math.sign(turn)}${Math.abs(turn) < 1.05 ? 'a' : 'b'}`; if (k !== this.lastTurn) { this.lastTurn = k; this.q.pfeil.innerHTML = arrow(k === '0' ? 0 : turn); } this.q.pfeil.classList.toggle('nah', !far && nav.d < 22); this.set(this.q.weite, 'weite', `${Math.round(nav.d / 5) * 5} m`); }
    const risk = drive && v.cargo.edge > 0.8 && v.money.loose > 0; this.on('randl', risk && v.cargo.sx < -0.15); this.on('randr', risk && v.cargo.sx > 0.15);
    this.cops.forEach((e, i) => { const t = drive ? v.chase[i] : undefined, vis = !!t && t.d < 70; e.classList.toggle('weg', !vis); if (!t || !vis) return; const a = t.a, r = Math.sin(-a), b = Math.cos(a), inview = b > 0.75; const x = inview ? innerWidth / 2 + r * innerWidth * 0.5 : r * 1.4 > 1 ? innerWidth - 130 : r * 1.4 < -1 ? 14 : innerWidth / 2 + r * innerWidth * 0.42 - 60, y = b < -0.2 ? innerHeight - (c.device === 'touch' ? (x > innerWidth - 390 ? 262 : 190) : Math.abs(x - innerWidth / 2) > innerWidth * 0.24 ? 236 : 74) : innerHeight * 0.55 - b * innerHeight * 0.16; if (inview) { e.classList.add('weg'); return; } const tip = this.tipT > 0 && x < innerWidth * 0.3 ? this.q.tipp.offsetWidth + 24 : 0; e.style.transform = `translate(${clamp(x, 14 + tip, innerWidth - 130).toFixed(0)}px,${y.toFixed(0)}px)`; this.set(e.querySelector('.tx')!, `cop${i}`, `${t.d} m`); e.classList.toggle('nah', t.d < 16); });
    this.on('haft', drive && v.arrest > 0.06); (this.q.haft.querySelector('i') as HTMLElement).style.width = `${v.arrest * 100}%`; this.on('sperre', drive && v.block > 0 && v.block < 130); this.set(this.q.sperre.querySelector('.tx')!, 'sp', `Sperre in ${Math.round(v.block / 10) * 10} m`);
    this.on('crew', o.online && !o.busy); if (o.online) this.html(this.q.crew, 'crew', v.players.map((x) => `<span class="${x.on ? '' : 'aus'}"><i style="background:${TCOL[x.temper]}"></i>${x.name.replace(/[<&>]/g, '')}${v.driver === x.id ? ' <span class="ic" style="width:1.3em;height:1.3em">' + ICON.buckle + '</span>' : ''}${x.on ? '' : ' (weg)'}</span>`).join(''));
  }
  private choice(v: View, me: string, online: boolean) {
    const w = this.q.wahl, on = v.money.loose + v.money.strapped, over = on + v.bonusLeft > v.cap.nominal, [fl, bo] = w.querySelectorAll('button');
    this.html(w.querySelector('p')!, 'wahlp', v.bonus || v.bonusLeft <= 0 ? `An Bord sind ${money(on)} von höchstens ${money(v.cap.max)}. Mehr passt nicht auf die Pritsche.` : `An Bord sind ${money(on)}. Vom zweiten Tresor passen noch ${money(v.bonusLeft)} drauf${v.bonusLeft < 12000 ? ', der Rest bleibt am Hang' : ''}. <span class="risiko">Dafür rückt eine weitere Streife aus${over ? `, und über ${money(v.cap.nominal)} schwappt das Gold in Kurven über die Bordwand` : ''}.</span>`);
    const [r, g, h] = w.querySelectorAll<HTMLElement>('.gurt i'), st = Math.min(on, v.cap.strap); r.style.width = `${(st / v.cap.max) * 100}%`; g.style.width = `${((on - st) / v.cap.max) * 100}%`; h.style.width = `${(v.bonusLeft / v.cap.max) * 100}%`; w.querySelector<HTMLElement>('.gurt u')!.style.left = `${(v.cap.nominal / v.cap.max) * 100}%`;
    const n = v.players.filter((x) => x.on).length, f = v.votes.flee, b = v.votes.bonus; this.set(fl.querySelector('small')!, 'wf', online ? `${f.length} von ${n} dafür` : `${money(Math.min(on, v.cap.strap))} werden festgezurrt`); this.set(bo.querySelector('small')!, 'wb', v.bonus ? 'Schon geleert' : v.bonusLeft <= 0 ? 'Kein Platz mehr' : online ? `${b.length} von ${n} dafür, alle nötig` : 'Gleiche Rinne, acht Sekunden Gold');
    bo.setAttribute('aria-disabled', String(v.bonus || v.bonusLeft <= 0)); fl.classList.toggle('wahlf', f.includes(me)); if (this.shown !== 'wahl') { this.shown = 'wahl'; fl.focus({ preventScroll: true }); this.say('Entscheidung: jetzt fliehen oder zweiten Tresor öffnen.'); }
  }
}
