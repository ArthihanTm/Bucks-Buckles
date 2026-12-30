import { DAMAGE } from '../config';

/** Prozentbetrag, auf ganze Dollar aufgerundet, bei loser Ladung mindestens 1 $. */
export const pctOf = (base: number, pct: number) => (base <= 0 ? 0 : Math.max(1, Math.ceil((base * pct) / 100)));
export const tierFor = (kmh: number) => DAMAGE.tiers.find((t) => kmh < t.below)!;

export interface Phase { last: number; start: number; base: number; pct: number; taken: number;
  /** Standort des Fahrzeugs beim letzten Kontakt und wie weit es sich seither entfernt hat */
  at?: [number, number]; far?: number }
export interface HitResult { loss: number; pct: number; fresh: boolean; name: string }

/**
 * Ein Abzug je Hindernis und Kontaktphase. Eine neue Phase beginnt erst nach
 * echter Trennung. Steigt die Schwere im selben Unfall, wird nur die Differenz fällig.
 */
export class ContactTracker {
  phases = new Map<string, Phase>();
  /** letzter Unfall, Grundlage für einen anschliessenden Überschlag */
  accident: Phase | null = null;
  rolled = false;

  /** Kontakt melden. Wird in jedem Schritt gerufen, in dem das Hindernis berührt wird. */
  touch(id: string, kmh: number, now: number, loose: number, braced = false, at?: [number, number]): HitResult | null {
    const tier = tierFor(kmh);
    let p = this.phases.get(id);
    // Abprallen und wieder Anliegen ist derselbe Kontakt: getrennt ist erst, wer auch wirklich Abstand gewonnen hat
    const fresh = !p || (now - p.last >= DAMAGE.separation - 1e-9 && (p.far === undefined || p.far >= DAMAGE.clearance));
    if (fresh) {
      p = { last: now, start: now, base: loose, pct: 0, taken: 0 };
      this.phases.set(id, p);
    }
    p!.last = now; if (at) { p!.at = at; p!.far = 0; }
    if (tier.pct <= p!.pct) return null;
    p!.pct = tier.pct;
    let loss = Math.min(loose, pctOf(p!.base, tier.pct) - p!.taken);
    if (braced && loss > 1) loss -= Math.floor(loss / 4);
    p!.taken += loss;
    this.accident = p!;
    return { loss, pct: tier.pct, fresh, name: tier.name };
  }

  /** Fahrzeug liegt auf dem Dach. */
  rollover(now: number, loose: number): HitResult | null {
    if (this.rolled) return null;
    this.rolled = true;
    const a = this.accident && now - this.accident.last <= DAMAGE.accidentWindow ? this.accident : null;
    const base = a ? a.base : loose, taken = a ? a.taken : 0;
    const loss = Math.min(loose, Math.max(0, pctOf(base, DAMAGE.rollover) - taken));
    if (a) { a.pct = Math.max(a.pct, DAMAGE.rollover); a.taken += loss; }
    return { loss, pct: DAMAGE.rollover, fresh: !a, name: 'Überschlag' };
  }
  upright() { this.rolled = false; }
  /** Läuft noch ein Unfall, der einen Überlauf ohne Kollision sperrt? */
  recent(now: number, s = 1) { return !!this.accident && now - this.accident.last < s; }

  /** Weg seit dem letzten Kontakt mitschreiben */
  moved(x: number, z: number) { for (const p of this.phases.values()) if (p.at) p.far = Math.max(p.far ?? 0, Math.hypot(x - p.at[0], z - p.at[1])); }
  prune(now: number) { for (const [k, p] of this.phases) if (now - p.last > 5 && (p.far === undefined || p.far >= DAMAGE.clearance)) this.phases.delete(k); }
  toJSON() { return { phases: [...this.phases], accident: this.accident, rolled: this.rolled }; }
  static from(j: ReturnType<ContactTracker['toJSON']>) {
    const t = new ContactTracker(); t.phases = new Map(j.phases); t.accident = j.accident; t.rolled = j.rolled; return t;
  }
}

/** Betrag auf höchstens n ganze Haufen verteilen, Rest auf die ersten. */
export function split(total: number, n: number): number[] {
  if (total <= 0) return [];
  const k = Math.min(n, total), q = Math.floor(total / k), r = total - q * k;
  return Array.from({ length: k }, (_, i) => q + (i < r ? 1 : 0));
}
