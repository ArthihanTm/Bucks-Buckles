import { describe, expect, it } from 'vitest';
import { UPGRADES } from '../src/config';
import { book, buy, newCareer } from '../src/sim/career';
import { ContactTracker, split, tierFor } from '../src/sim/damage';
import { Ledger } from '../src/sim/ledger';
import type { Result } from '../src/sim/types';

const paid = (n: number, run: string, map: 'smalltown' | 'downtown' = 'smalltown'): Result => ({ kind: 'paid', loaded: n, thrown: 0, back: 0, paid: n, worst: 0, worstBy: '', seconds: 60, hits: 0, run, clean: true, map, bonus: false });

describe('Verbindlicher Rechentest', () => {
  it('30 000 $ an Bord, 30 km/h am Pfosten, ein Haufen gerettet: 28 400 $ genau einmal', () => {
    const l = new Ledger(), t = new ContactTracker(), c = newCareer('x');
    l.release(30000); l.move('flow', 'loose', 30000); l.move('loose', 'strapped', 6000);
    const hit = t.touch('warnpfosten', 30, 10, l.b.loose)!;
    expect(hit.loss).toBe(2400); l.move('loose', 'road', hit.loss); expect(l.aboard).toBe(27600);
    const piles = split(hit.loss, 3); expect(piles).toEqual([800, 800, 800]);
    l.move('road', 'loose', piles[0]); l.move('road', 'lost', piles[1]); l.move('road', 'lost', piles[2]);
    expect(l.aboard).toBe(28400); l.check();
    const r = paid(l.aboard, 'fahrt-1'); expect(book(c, r)).toBe(true); expect(book(c, r)).toBe(false); expect(c.balance).toBe(28400);
  });
});
describe('Schaden', () => {
  it('18 000 $ mit Startgurt: 120 $, Schrammen kostenlos, nach Trennung 119 $', () => {
    const t = new ContactTracker(); let loose = 12000;
    const a = t.touch('leitplanke', 6, 0, loose)!; expect(a.loss).toBe(120); loose -= a.loss;
    for (let i = 1; i <= 120; i++) expect(t.touch('leitplanke', 5, i / 60, loose)).toBeNull();
    expect(t.touch('leitplanke', 5, 2 + 0.2, loose)).toBeNull();
    const b = t.touch('leitplanke', 5, 2.2 + 0.25, loose)!; expect(b.fresh).toBe(true); expect(b.loss).toBe(119);
  });
  it('Grenzen bei 10, 25 und 45 km/h', () => {
    expect([9.99, 10, 24.99, 25, 44.99, 45].map((v) => tierFor(v).pct)).toEqual([1, 4, 4, 10, 10, 20]);
  });
  it('Volltreffer und Überschlag: 2 000 $ und weitere 2 000 $', () => {
    const t = new ContactTracker(); expect(t.touch('a', 50, 0, 10000)!.loss).toBe(2000); expect(t.rollover(0.8, 8000)!.loss).toBe(2000); expect(t.rollover(0.9, 6000)).toBeNull();
  });
  it('steigert sich ein Kontakt, wird nur die Differenz fällig', () => {
    const t = new ContactTracker(); expect(t.touch('a', 8, 0, 10000)!.loss).toBe(100); expect(t.touch('a', 30, 0.1, 9900)!.loss).toBe(900);
  });
  it('zwei getrennte Autos zählen einzeln', () => {
    const t = new ContactTracker(); expect(t.touch('auto-1', 5, 0, 1000)!.loss).toBe(10); expect(t.touch('auto-2', 5, 0, 990)!.loss).toBe(10);
  });
  it('leer und voll verzurrt kostet nichts, der letzte Dollar genau einen', () => {
    const t = new ContactTracker(); expect(t.touch('a', 60, 0, 0)!.loss).toBe(0); expect(t.touch('b', 5, 0, 1)!.loss).toBe(1);
  });
  it('Abstützen spart ein Viertel, mindestens 1 $ bleibt', () => {
    expect(new ContactTracker().touch('a', 30, 0, 24000, true)!.loss).toBe(1800); expect(new ContactTracker().touch('a', 5, 0, 60, true)!.loss).toBe(1);
  });
  it('verteilt Reste exakt', () => { for (const n of [1, 2, 3, 7, 2401]) expect(split(n, 3).reduce((a, b) => a + b, 0)).toBe(n); expect(split(1, 3)).toEqual([1]); });
});
describe('Karriere', () => {
  it('erste Fahrt mit 18 000 $ bezahlt Schnalle und Mühle, 4 000 $ bleiben', () => {
    const c = newCareer('x'); expect(buy(c, 'buckle2')).toBe('Werkstatt geschlossen'); book(c, paid(18000, 'r1'));
    expect(buy(c, 'buckle2')).toBe('ok'); expect(buy(c, 'buckle2')).toBe('schon gekauft'); expect(buy(c, 'mill')).toBe('ok'); expect(c.balance).toBe(4000); expect(buy(c, 'sucker')).toBe('zu wenig Geld'); expect(c.balance).toBe(4000);
  });
  it('exakt ausreichendes Guthaben reicht', () => { const c = newCareer('x'); book(c, paid(UPGRADES.buckle2.price, 'r')); expect(buy(c, 'buckle2')).toBe('ok'); expect(c.balance).toBe(0); });
  it('Festnahme lässt das Vermögen unberührt', () => { const c = newCareer('x'); book(c, paid(5000, 'a')); book(c, { ...paid(0, 'b'), kind: 'busted' }); expect(c.balance).toBe(5000); });
  it('der letzte Dollar wird ausgezahlt', () => { const c = newCareer('x'); book(c, paid(1, 'a')); expect(c.balance).toBe(1); expect(c.smallest).toBe(1); });
});
describe('Bilanz', () => { it('weist Überziehen und Bruchteile zurück', () => { const l = new Ledger(); l.release(100); expect(() => l.move('flow', 'loose', 101)).toThrow(); expect(() => l.move('flow', 'loose', 0.5)).toThrow(); }); });
