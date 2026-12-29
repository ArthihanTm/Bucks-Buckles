import { DT } from '../config';
/** Zerlegt Bildzeiten in feste Simulationsschritte. alpha dient nur der Darstellung. */
export class Clock {
  acc = 0;
  advance(dt: number, step: () => void, max = 8): number {
    this.acc += Math.min(dt, 0.25); let n = 0;
    while (this.acc >= DT - 1e-9 && n < max) { step(); this.acc -= DT; n++; }
    if (n === max) this.acc = Math.min(this.acc, DT);
    return Math.max(0, Math.min(1, this.acc / DT));
  }
}
