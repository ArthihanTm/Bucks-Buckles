/**
 * Geldbuchhaltung einer Fahrt. Jeder freigesetzte Dollar liegt in genau einem Fach.
 * Verlaufszahlen (stats) zählen in der Bilanz nicht mit.
 */
export const BUCKETS = ['flow', 'loose', 'strapped', 'road', 'lost', 'paid'] as const;
export type Bucket = (typeof BUCKETS)[number];

export class Ledger {
  b: Record<Bucket, number> = { flow: 0, loose: 0, strapped: 0, road: 0, lost: 0, paid: 0 };
  released = 0;

  release(n: number) { this.whole(n); this.released += n; this.b.flow += n; }
  move(from: Bucket, to: Bucket, n: number) {
    this.whole(n);
    if (n > this.b[from]) throw new Error(`Buchung ${from}→${to}: ${n} $ verlangt, ${this.b[from]} $ vorhanden`);
    this.b[from] -= n; this.b[to] += n;
  }
  get aboard() { return this.b.loose + this.b.strapped; }
  sum() { return BUCKETS.reduce((s, k) => s + this.b[k], 0); }
  check() {
    if (this.sum() !== this.released) throw new Error(`Bilanz offen: ${this.sum()} $ statt ${this.released} $`);
    for (const k of BUCKETS) if (this.b[k] < 0) throw new Error(`Fach ${k} negativ`);
  }
  private whole(n: number) { if (!Number.isInteger(n) || n < 0) throw new Error(`Betrag ${n} ist kein ganzer Dollar`); }
  toJSON() { return { b: { ...this.b }, released: this.released }; }
  static from(j: { b: Record<Bucket, number>; released: number }) { const l = new Ledger(); l.b = { ...j.b }; l.released = j.released; return l; }
}
