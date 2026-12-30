import { HEIST, UPGRADES, type MapId, type UpgradeId } from '../config';
import { downtownOpen, workshopOpen, type Career } from '../sim/career';
import type { Result } from '../sim/types';
import { ACTS, keyName, type Act, type Controls } from '../input/controls';
import type { Options } from '../game/store';
import { el } from './hud';
import { ICON } from './icons';
import { plan } from './plan';
import { TEMPER, cause, money, secs, verdict } from './texts';

export type Btn = { t: string; sub?: string; red?: boolean; off?: string; ic?: string; cls?: string; go: () => void };
const WARE: Record<UpgradeId, string> = { buckle2: ICON.buckle, mill: ICON.muehle, sucker: ICON.suck, sideboards: ICON.bordwand, van: ICON.van };
/** Tafeln über dem Spiel. Immer höchstens eine, mit Rückweg. */
export class Screens {
  root: HTMLElement; stack: (() => void)[] = []; open = ''; back: HTMLElement | null = null; onClose: (() => void) | null = null;
  constructor(ui: HTMLElement, readonly ctl: Controls, readonly sound: (k: 'ok' | 'zu' | 'nein' | 'kauf') => void) {
    this.root = el('div', { class: 'tafeln' }); ui.append(this.root);
    addEventListener('keydown', (e) => { if (!this.open || this.ctl.capture) return; if (e.key === 'Tab') { const l = this.focusables(), i = l.indexOf(document.activeElement as HTMLElement); if (!l.length) return; e.preventDefault(); l[(i + (e.shiftKey ? -1 : 1) + l.length) % l.length].focus(); } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { if ((e.target as HTMLElement).matches('input[type=text], select')) return; e.preventDefault(); this.move(e.key === 'ArrowDown' ? 1 : -1); } });
  }
  focusables() { return [...this.root.querySelectorAll<HTMLElement>('button:not(:disabled), input, select')].filter((e) => e.offsetParent !== null); }
  move(d: number) { const l = this.focusables(), i = l.indexOf(document.activeElement as HTMLElement); if (l.length) l[(i + d + l.length) % l.length].focus(); }
  show(name: string, title: string, body: (Node | string)[], o: { free?: boolean; back?: () => void; first?: string; cls?: string } = {}) {
    this.root.replaceChildren(); this.open = name; const p = el('div', { class: `schild n ${o.cls ?? ''}`, role: 'dialog', 'aria-modal': 'true', 'aria-label': title }, el('h2', {}, title), ...body), t = el('div', { class: `tafel${o.free ? ' frei' : ''}` }, p); this.root.append(t);
    const more = el('div', { class: 'mehr', 'aria-hidden': 'true' }), peek = () => more.classList.toggle('weg', t.scrollHeight - t.clientHeight - t.scrollTop < 24); t.append(more); t.onscroll = peek; peek(); requestAnimationFrame(peek);
    this.backFn = o.back ?? null; const f = (o.first && p.querySelector<HTMLElement>(o.first)) || p.querySelector<HTMLElement>('.stapel .rot') || this.focusables()[0]; f?.focus({ preventScroll: true }); t.scrollTop = 0;
  }
  backFn: (() => void) | null = null;
  close() { if (!this.open) return; this.open = ''; this.root.replaceChildren(); this.backFn = null; const f = this.onClose; f?.(); }
  btn(b: Btn) { const e = el('button', { class: `knopf${b.red ? ' rot' : ''}${b.cls ? ' ' + b.cls : ''}` }, b.t); if (b.ic) e.prepend(el('span', { class: 'ic', html: b.ic })); if (b.sub) e.append(el('small', {}, b.sub)); if (b.off) { e.setAttribute('aria-disabled', 'true'); e.title = b.off; } let busy = false; e.onclick = () => { if (b.off) return this.sound('nein'); if (busy) return; busy = true; setTimeout(() => (busy = false), 350); this.sound('ok'); b.go(); }; return e; }
  row(...b: (Btn | false)[]) { return el('div', { class: 'reihe' }, ...b.filter((x): x is Btn => !!x).map((x) => this.btn(x))); }
  col(...b: (Btn | false)[]) { return el('div', { class: 'stapel' }, ...b.filter((x): x is Btn => !!x).map((x) => this.btn(x))); }

  result(r: Result, c: Career, o: { home?: () => void; again: () => void; free: boolean; fresh: boolean; crew: boolean; wait?: string }) {
    const v = verdict(r), won = r.kind === 'paid', row = (a: string, b: string, cls = '', d = 0, sub = '') => { const li = el('li', { class: cls, style: `animation-delay:${d}s` }, el('span', {}, a)); if (sub) li.append(el('small', {}, sub)); li.append(el('b', {}, b)); return li; };
    const l = el('ul', { class: 'konto' }, row('Verladen', money(r.loaded), '', 0.1), row('Unterwegs verloren', r.thrown ? `− ${money(r.thrown)}` : money(0), r.thrown ? 'minus' : '', 0.25), ...(r.thrown ? [row('Zurückgeholt', `+ ${money(r.back)}`, '', 0.4)] : []), ...(won ? [] : [row(r.kind === 'busted' ? 'Beschlagnahmt' : 'Weg', `− ${money(Math.max(0, r.loaded - r.thrown + r.back))}`, 'minus', 0.5)]), row(o.crew ? 'Für die Crew-Kasse' : 'Ausgezahlt', money(r.paid), 'sum', 0.6));
    const body: Node[] = [el('p', {}, v.line), l]; if (r.worst > 0) body.push(el('p', { style: 'margin-top:1em' }, `Teuerster Fehler: ${cause(r.worstBy).name}, ${money(r.worst)}. Fahrzeit ${secs(r.seconds)}.`)); else if (won) body.push(el('p', { style: 'margin-top:1em' }, `Fahrzeit ${secs(r.seconds)}.`));
    if (o.fresh) body.push(el('p', {}, 'Die Werkstatt hat jetzt offen. Vorher hatte sie auch offen, aber wir kein Geld.')); if (o.wait) body.push(el('p', {}, o.wait));
    body.push(this.row(...(o.wait ? [] : won ? [o.home && { t: 'Weiter', red: true, go: o.home }, { t: 'Gleich nochmal', go: o.again }] : [{ t: 'Nochmal, kostenlos', red: true, go: o.again }, o.home && { t: 'Ins Versteck', go: o.home }]).filter(Boolean) as Btn[])); void c;
    this.show('abrechnung', v.title, body, { free: o.free });
  }
  pause(o: { phase: string; cont: () => void; restart: () => void; lead?: boolean; reset?: () => void; home?: () => void; coop?: () => void; settings: () => void; keys: () => void; leave?: () => void; code?: string; crew?: () => void }) {
    this.show('pause', o.code ? `Raum ${o.code}` : 'Pause', [o.code ? el('p', {}, 'Die anderen spielen weiter. Gib diesen Code nur Leuten, die mitfahren sollen.') : '', this.col({ t: 'Weiterspielen', red: true, go: o.cont }, !!o.crew && { t: 'Crew und Fahrersitz', go: o.crew }, !!o.reset && { t: 'Aufbau zurücksetzen', sub: 'Alle Bretter kommen zurück', go: o.reset }, o.phase !== 'home' && o.lead !== false && { t: 'Überfall neu beginnen', sub: 'Kostet nichts, die Beute dieser Runde ist weg', go: o.restart }, !!o.home && { t: 'Ins Versteck', go: o.home }, { t: 'Einstellungen', go: o.settings }, { t: 'Steuerung', go: o.keys }, !!o.coop && { t: 'Mit anderen spielen', sub: 'Privater Raum für zwei bis vier', go: o.coop }, !!o.leave && { t: 'Raum verlassen', sub: 'Dein Platz bleibt reserviert', go: o.leave })], { back: o.cont, cls: 'schmal' });
  }
  settings(o: Options, changed: (k: keyof Options) => void, back: () => void, solo?: { reset: () => void }) {
    const rng = (k: 'master' | 'sfx' | 'voice' | 'sens', n: string, lo: number, hi: number) => { const i = el('input', { type: 'range', min: String(lo), max: String(hi), step: '0.05', value: String(o[k]), id: `o-${k}` }), up = () => i.style.setProperty('--v', `${((o[k] - lo) / (hi - lo)) * 100}%`); up(); i.oninput = () => { o[k] = +i.value; up(); changed(k); }; return el('div', { class: 'feld' }, el('label', { for: `o-${k}` }, n), i); };
    const chk = (k: 'calm' | 'assist' | 'invert' | 'big', n: string, d: string) => { const i = el('input', { type: 'checkbox', id: `o-${k}` }); i.checked = o[k]; i.onchange = () => { o[k] = i.checked; this.sound('ok'); changed(k); }; return el('div', { class: 'feld' }, el('label', { for: `o-${k}` }, n, el('small', {}, d)), i); };
    const q = el('select', { id: 'o-q' }, ...([['auto', 'Automatisch'], ['0', 'Sparsam'], ['1', 'Mittel'], ['2', 'Hoch']] as const).map(([v, t]) => { const e = el('option', { value: v }, t); if (o.quality === v) e.selected = true; return e; })); q.onchange = () => { o.quality = q.value as Options['quality']; changed('quality'); };
    this.show('einstellungen', 'Einstellungen', [el('div', { class: 'spalten' }, el('div', {}, rng('master', 'Gesamtlautstärke', 0, 1), rng('sfx', 'Effekte', 0, 1), rng('voice', 'Biberstimmen', 0, 1), rng('sens', 'Blickempfindlichkeit', 0.3, 2.5), el('div', { class: 'feld' }, el('label', { for: 'o-q' }, 'Bildqualität', el('small', {}, 'Wirkt ab der nächsten Runde')), q)), el('div', {}, chk('assist', 'Lenkhilfe', 'Zieht sanft Richtung Strasse, du kannst jederzeit dagegenhalten'), chk('calm', 'Reduzierte Bewegung', 'Kein Kamerawackeln, weniger Neigung'), chk('big', 'Grosse Anzeige', 'Schilder und Texte grösser'), chk('invert', 'Blick umkehren', 'Hoch und runter getauscht'))), this.row({ t: 'Zurück', red: true, go: back }, !!solo && { t: 'Solo-Stand löschen', go: () => this.confirm('Solo-Stand löschen?', 'Kasse, Käufe und Rekorde sind danach weg. Die Crew-Kasse bleibt.', 'Endgültig löschen', solo.reset, () => this.settings(o, changed, back, solo)) })], { back, cls: 'breit' });
  }
  confirm(t: string, p: string, yes: string, go: () => void, no: () => void) { this.show('frage', t, [el('p', {}, p), this.row({ t: 'Behalten', red: true, go: no }, { t: yes, go })], { back: no }); }
  keys(o: Options, save: () => void, back: () => void) {
    const list = el('div', { class: 'tasten' }), draw = () => { list.replaceChildren(...ACTS.map((a) => { const b = el('button', { class: 'knopf' }, this.ctl.codes(a.id).map(keyName).join(' / ')); b.setAttribute('aria-label', `${a.name}: ${b.textContent}. Ändern`); b.onclick = () => { b.textContent = 'Taste drücken'; this.ctl.capture = (c) => { if (c !== 'Escape') { o.binds[a.id as Act] = [c]; save(); } draw(); }; }; return el('div', { class: 'feld' }, el('span', {}, a.name), b); })); }; draw();
    this.show('steuerung', 'Steuerung', [el('p', {}, 'Tippe auf ein Feld und drücke die neue Taste. Gamepads und Touch funktionieren ohne Einstellung.'), list, this.row({ t: 'Zurück', red: true, go: back }, { t: 'Alles auf Standard', go: () => { o.binds = {}; this.ctl.o.binds = o.binds; save(); draw(); } })], { back, first: '.reihe .knopf', cls: 'breit' });
  }
  workshop(c: Career, o: { buy: (u: UpgradeId) => string; test: (u: UpgradeId) => void; back: () => void; lead?: string; now?: () => Career }) {
    if (!workshopOpen(c)) return this.show('werkstatt', 'Werkstatt', [el('p', {}, 'Geschlossen. Die Inhaberin sagt, sie öffnet, sobald jemand mit Geld kommt. Bring die erste Beute nach Hause.'), this.row({ t: 'Zurück', red: true, go: o.back })], { back: o.back });
    const items = (Object.keys(UPGRADES) as UpgradeId[]).map((u) => {
      const d = UPGRADES[u], own = c.upgrades.includes(u), miss = d.price - c.balance, e = el('div', { class: `ware${own ? ' habe' : ''}` }, el('span', { class: 'ic', html: WARE[u] }), el('div', { class: 'was' }, el('h3', {}, d.name), el('p', {}, d.effect))), f = el('div', { class: 'tun' });
      if (own) { e.append(el('b', { class: 'stempel' }, 'Gekauft')); return e; }
      else {
        f.append(this.btn({ t: money(d.price), sub: miss > 0 ? `${money(miss)} fehlen` : 'Kaufen', red: miss <= 0 && !o.lead, cls: 'preis', off: miss > 0 ? `Es fehlen ${money(miss)}` : o.lead, go: () => { const r = o.buy(u); if (r === 'ok') { this.sound('kauf'); this.workshop(o.now?.() ?? c, o); } else this.sound('nein'); } }));
        if (u !== 'mill') { const b = this.btn({ t: 'Vorher Proberunde fahren', cls: 'leise', go: () => o.test(u) }); f.append(b); }
      }
      e.append(f); return e;
    });
    this.show('werkstatt', 'Werkstatt', [el('p', {}, `In der Kasse: ${money(c.balance)}. Jeder Kauf gilt für immer.${o.lead ? ' ' + o.lead : ''}`), el('div', { class: 'regal' }, ...items), this.row({ t: 'Zurück zum Hof', red: false, go: o.back })], { back: o.back, cls: 'breit' });
  }
  board(c: Career, o: { go: (m: MapId) => void; vehicle: (v: 'pickup' | 'van') => void; back: () => void; ready: MapId[]; lead?: string }) {
    const rec = (m: MapId) => { const r = c.records[m]; return r && r.wins ? `Beste Auszahlung ${money(r.best)} in ${secs(r.fastest)}` : 'Noch keine erfolgreiche Flucht'; }, two = downtownOpen(c);
    const sheet = (m: 'smalltown' | 'downtown', name: string, shut = '') => { const h = HEIST[m], b = this.btn({ t: '', cls: 'plan', off: shut || o.lead, go: () => o.go(m) }); b.replaceChildren(el('span', { class: 'blatt', html: plan(m, c.upgrades) }), el('b', {}, name), el('small', {}, shut || `Haupttresor ${money(h.main.value)}, Bonus ${money(h.bonus.value)}`), el('small', {}, shut ? '' : rec(m))); if (shut) b.classList.add('zu'); if (m === (two ? 'downtown' : 'smalltown')) b.classList.add('jetzt'); return b; };
    const maps = [sheet('smalltown', 'Small Town Savings')]; if (o.ready.includes('downtown')) maps.push(sheet('downtown', 'Downtown', two ? '' : 'Die Mühlbrücke ist hochgeklappt. Mühle reparieren kostet 8\'000 $ in der Werkstatt.'));
    const pick = (v: 'pickup' | 'van', t: string, sub: string): Btn => ({ t, sub, ic: ICON[v], cls: c.vehicle === v ? 'wagen wahlf' : 'wagen', off: o.lead, go: () => { o.vehicle(v); this.board(c, o); } }), van: Node[] = c.upgrades.includes('van') ? [el('h3', {}, 'Fahrzeug'), this.row(pick('pickup', 'Rusty Pickup', 'Träger, liegt ruhig'), pick('van', 'Delivery Van', 'Lädt mehr, wendet enger, kippt früher'))] : [];
    this.show('karte', 'Nächster Überfall', [o.lead ? el('p', {}, o.lead) : '', el('div', { class: 'plaene' }, ...maps), ...van, this.row({ t: 'Zurück zum Hof', go: o.back })], { back: o.back, first: '.plan.jetzt', cls: 'breit' });
  }
  vault(c: Career, o: { back: () => void; crew?: string }) {
    const n = Object.values(c.records).reduce((a, r) => a + (r?.runs ?? 0), 0), w = Object.values(c.records).reduce((a, r) => a + (r?.wins ?? 0), 0), li = (a: string, b: string) => el('li', {}, el('span', {}, a), el('b', {}, b));
    this.show('kasse', o.crew ? 'Crew-Kasse' : 'Kasse', [el('p', {}, c.balance ? 'Der Tresor ist zu gross. Das ist Absicht.' : 'Ein sehr grosser Tresor für sehr wenig Geld.'), el('ul', { class: 'konto' }, li('Guthaben', money(c.balance)), li('Insgesamt heimgebracht', money(c.earned)), li('Höchste Auszahlung', money(Math.max(0, ...Object.values(c.records).map((r) => r?.best ?? 0)))), li('Sauberste Fahrt', money(Math.max(0, ...Object.values(c.records).map((r) => r?.clean ?? 0)))), ...(c.smallest ? [li('Kleinster geretteter Betrag', money(c.smallest))] : []), li('Geglückte Überfälle', `${w} von ${n}`)), this.row({ t: 'Zurück zum Hof', red: true, go: o.back })], { back: o.back });
  }
  coop(o: Options, s: { msg?: string; busy?: boolean; make: () => void; join: (code: string) => void; back: () => void; career: string }) {
    const name = el('input', { type: 'text', id: 'c-name', maxlength: '14', value: o.name, placeholder: 'Biber', autocomplete: 'off' }), code = el('input', { type: 'text', id: 'c-code', class: 'code', maxlength: '5', value: o.room, placeholder: 'BIBER', autocomplete: 'off', autocapitalize: 'characters', spellcheck: 'false' }); name.oninput = () => (o.name = name.value.trim()); code.oninput = () => (code.value = code.value.toUpperCase().replace(/[^A-Z0-9]/g, '')); code.onkeydown = (e) => { if (e.key === 'Enter') s.join(code.value); };
    const t = el('div', { class: 'biber4', role: 'group', 'aria-label': 'Biber wählen' }), draw = () => t.replaceChildren(...TEMPER.map((x, i) => { const b = el('button', { class: `knopf${o.temper === i ? ' an wahlf' : ''}`, 'aria-pressed': String(o.temper === i) }, x.name, el('small', {}, x.about)); b.onclick = () => { o.temper = i; this.sound('ok'); draw(); }; return b; })); draw();
    this.show('koop', 'Mit anderen spielen', [el('p', {}, 'Ein privater Raum für zwei bis vier Biber. Die Crew-Kasse und ihre Käufe gehören allen im Raum und sind vom Solo getrennt.'), s.msg ? el('p', { class: 'risiko', role: 'alert', style: 'color:var(--rot2);font-weight:700' }, s.msg) : '', el('div', { class: 'feld' }, el('label', { for: 'c-name' }, 'Dein Name'), name), t, el('div', { class: 'feld', style: 'margin-top:1em' }, el('label', { for: 'c-code' }, 'Raumcode'), code), this.row({ t: s.busy ? 'Verbinde …' : 'Raum öffnen', red: true, off: s.busy ? 'Verbindung läuft' : undefined, go: s.make }, { t: 'Mit Code beitreten', off: s.busy ? 'Verbindung läuft' : undefined, go: () => s.join(code.value) }, { t: 'Zurück', go: s.back })], { back: s.back });
  }
  crew(l: { id: string; name: string; temper: number; on: boolean }[], o: { me: string; driver: string; phase: string; votes: Record<string, string>; vote: (id: string) => void; swap: (id: string) => void; back: () => void; still: boolean; asked?: boolean }) {
    const early = o.phase === 'prep' || o.phase === 'home', drive = o.phase === 'drive', rows = l.map((p) => { const n = Object.values(o.votes).filter((v) => v === p.id).length, is = p.id === o.driver; return el('div', { class: 'kauf' }, el('h3', {}, `${p.name}${p.id === o.me ? ' (du)' : ''}`), el('p', {}, `${TEMPER[p.temper].name}. ${!p.on ? 'Gerade weg, Platz ist reserviert.' : early ? '' : is ? 'Sitzt am Steuer.' : 'Fährt mit.'}${early && n ? ` ${n} ${n === 1 ? 'Stimme' : 'Stimmen'}.` : ''}`), early && p.on ? this.btn({ t: o.votes[o.me] === p.id ? 'Mein Vorschlag' : 'Soll fahren', red: o.votes[o.me] === p.id, go: () => o.vote(p.id) }) : drive && p.on && p.id !== o.me && (is || o.me === o.driver) ? this.btn({ t: 'Platz tauschen', off: o.still ? undefined : 'Nur im Stillstand', go: () => o.swap(p.id) }) : el('span')); });
    this.show('crew', o.asked ? 'Wer fährt?' : 'Crew', [el('p', {}, o.asked ? 'Der Tresor geht auf, sobald sich die Mehrheit auf jemanden am Steuer geeinigt hat.' : early ? 'Wählt, wer fährt. Es gilt die Mehrheit.' : drive ? 'Tauschen geht nur im Stillstand, und beide müssen zustimmen.' : 'Der Fahrersitz ist vergeben, bis die Fahrt beginnt.'), ...rows, this.row({ t: 'Zurück', red: true, go: o.back })], { back: o.back });
  }
  note(title: string, text: string, ...b: Btn[]) { this.show('hinweis', title, [el('p', {}, text), this.row(...b)], { back: b[0]?.go }); }
}
