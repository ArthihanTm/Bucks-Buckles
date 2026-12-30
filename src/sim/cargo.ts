import { clamp } from '../core/math';

/** Raster der Ladefläche: quer (0 = links) mal längs (0 = vorn) */
export const NX = 7, NZ = 9, CELLS = NX * NZ;
/** Mittlere Füllhöhe bei voller Zuladung, als Anteil der Bordhöhe */
export const FULL = 1.08;
/** Haft- und Gleitreibung der Schüttung (Böschung 32 und 23 Grad), dazu die Dicke der Schicht, die auf einmal rutscht */
const STICK = 0.62, SLIDE = 0.43, LAYER = 0.15, SPEED = 1.9, G = 9.81;
/** Böschung eines frisch geschütteten Haufens. Flacher als die Haftreibung, damit die Kuppe leichte Kurven übersteht. */
const HEAP = 0.36;
/** So hoch darf es an der Bordwand liegen, als Anteil der Bordhöhe: verkeilte Scheiben ragen etwas über die Kante, bevor sie kippen */
const BRIM = 1.3;
/** Jede Stelle verhakt sich etwas anders, darum rutscht nie die ganze Fläche gleichzeitig. Fest, damit alle Rechner dasselbe rechnen. */
const GRIP = Array.from({ length: CELLS * 2 }, (_, i) => { const q = Math.sin(i * 127.1 + 11.7) * 43758.5453; return 0.86 + (q - Math.floor(q)) * 0.34; });
export interface Bed { x: number; z0: number; z1: number; floor: number }

/**
 * Die lose Schüttung als körnige Masse aus festen Scheiben, nicht als Flüssigkeit.
 * Jede Zelle hat eine Füllhöhe. Zwischen zwei Zellen rutscht erst etwas, wenn Böschung und Fliehkraft zusammen die
 * Haftreibung überwinden, dann nur die obere Schicht, und sie bleibt liegen, wo die Gleitreibung sie anhält.
 * Es gibt keine Rückstellkraft: ein verrutschter Haufen bleibt verrutscht.
 * sx: -1 an der linken, +1 an der rechten Bordwand. sz: -1 vorn, +1 hinten.
 */
export class Cargo {
  sx = 0; sz = 0;
  /** Wie nah liegt das Gold an der Bordkante? ab 1 fällt es hinüber */
  edge = 0;
  armed = true; calm = 0;
  /** Füllhöhen in Metern und Rutschgeschwindigkeiten je Zellkante */
  h: number[] = new Array(CELLS).fill(0); u: number[] = new Array(CELLS).fill(0); w: number[] = new Array(CELLS).fill(0);
  /** Neigung der wirksamen Schwerkraft, quer und längs, und Erschütterung */
  tx = 0; tz = 0; shake = 0;
  /** Stelle, an der gerade geladen wird, und Seite des letzten Verlusts */
  at: [number, number] = [0, 1.3]; side = 0; sacks = 0;
  private bed: Bed = { x: 1.1, z0: 0.12, z1: 2.6, floor: 0.88 }; private rim = 0.56; private shut: boolean[] = new Array(CELLS).fill(false); private d: number[] = new Array(CELLS).fill(0);

  /** Masse der Ladefläche und Orte der verzurrten Säcke in Fahrzeugkoordinaten */
  fit(bed: Bed, rim: number) { this.bed = bed; this.rim = rim - bed.floor; return this; }
  get dx() { return (this.bed.x * 2) / NX; }
  get dz() { return (this.bed.z1 - this.bed.z0) / NZ; }
  private cell(x: number, z: number) { return clamp(Math.floor((x + this.bed.x) / this.dx), 0, NX - 1) + NX * clamp(Math.floor((z - this.bed.z0) / this.dz), 0, NZ - 1); }
  /** Ladestelle merken: dort wächst der Schüttkegel */
  drop(x: number, z: number) { this.at = [clamp(x, -this.bed.x * 0.8, this.bed.x * 0.8), clamp(z, this.bed.z0 + 0.2, this.bed.z1 - 0.2)]; }
  /** Alles zurück auf Anfang, etwa nach dem Aufrichten: ein Haufen mit Kuppe in der Mitte */
  level() { this.heap(this.h.reduce((a, b) => a + b, 0)); this.u.fill(0); this.w.fill(0); this.tx = this.tz = this.shake = 0; this.armed = true; this.calm = 0; this.sum(); }
  /** Menge n (Summe der Höhen) als Haufen: in der Mitte am höchsten, zu den Bordwänden hin abfallend */
  private heap(n: number) {
    const drop = (i: number) => HEAP * Math.hypot(((i % NX) - (NX - 1) / 2) * this.dx, (Math.floor(i / NX) - (NZ - 1) / 2) * this.dz * 0.8); let lo = 0, hi = n + 2;
    for (let k = 0; k < 44; k++) { const c = (lo + hi) / 2; let s = 0; for (let i = 0; i < CELLS; i++) if (!this.shut[i]) s += Math.max(0, c - drop(i)); if (s < n) lo = c; else hi = c; }
    for (let i = 0; i < CELLS; i++) this.h[i] = this.shut[i] || n <= 0 ? 0 : Math.max(0, lo - drop(i));
  }
  /** Säcke brauchen Platz, dort liegen keine losen Münzen */
  private block(n: number) {
    if (n === this.sacks) return; this.sacks = n; const cx = this.bed.x > 1.08 ? 0.74 : 0.62; let over = 0; this.shut.fill(false);
    for (let k = 0; k < n; k++) for (let i = 0; i < CELLS; i++) { const x = -this.bed.x + ((i % NX) + 0.5) * this.dx, z = this.bed.z0 + (Math.floor(i / NX) + 0.5) * this.dz; if (Math.hypot(x - cx, z - SACK_Z(this.bed)[k]) < 0.36) this.shut[i] = true; }
    for (let i = 0; i < CELLS; i++) if (this.shut[i]) { over += this.h[i]; this.h[i] = 0; } if (over) this.pour(over, 0, 1);
  }
  /** Menge n (Summe der Höhen) rund um die Ladestelle zugeben */
  private pour(n: number, x: number, z: number) {
    const c = this.cell(x, z), cx = c % NX, cz = Math.floor(c / NX); let s = 0; const W: [number, number][] = [];
    for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) { const X = cx + i, Z = cz + j; if (X < 0 || Z < 0 || X >= NX || Z >= NZ || this.shut[X + Z * NX]) continue; const w = Math.exp(-(i * i + j * j) * 0.3); W.push([X + Z * NX, w]); s += w; }
    for (const [i, w] of W) this.h[i] += (n * w) / s;
  }
  /** Menge n von oben abtragen, zuerst an der Seite, über die sie gefallen ist */
  private scrape(n: number) {
    for (let k = 0; k < 40 && n > 1e-7; k++) {
      let top = 0, sum = 0; const near = (i: number) => !this.side || k > 20 || (this.side < 0 ? i % NX < 2 : i % NX > NX - 3); for (let i = 0; i < CELLS; i++) if (near(i)) top = Math.max(top, this.h[i]); if (top <= 0) { this.side = 0; continue; }
      const cut = Math.max(top * 0.85, top - 0.05); for (let i = 0; i < CELLS; i++) if (near(i)) sum += Math.max(0, this.h[i] - cut); const f = Math.min(1, n / sum); for (let i = 0; i < CELLS; i++) if (near(i) && this.h[i] > cut) this.h[i] -= (this.h[i] - cut) * f; n -= sum * f;
    }
    this.side = 0;
  }
  private sum() {
    let m = 0, mx = 0, mz = 0, l = 0, r = 0; for (let i = 0; i < CELLS; i++) { const h = this.h[i], ix = i % NX; m += h; mx += h * (ix - (NX - 1) / 2); mz += h * (Math.floor(i / NX) - (NZ - 1) / 2); if (ix === 0) l = Math.max(l, h + (i >= NX ? this.h[i - NX] : h)); if (ix === NX - 1) r = Math.max(r, h + (i >= NX ? this.h[i - NX] : h)); }
    this.sx = m > 1e-6 ? clamp((mx / m / (NX / 2)) * 4.2, -1.5, 1.5) : 0; this.sz = m > 1e-6 ? clamp((mz / m / (NZ / 2)) * 3.2, -1.3, 1.3) : 0; this.edge = Math.max(l, r) / 2 / (this.rim * BRIM); return m;
  }
  /** Liegt die Ladung gerade ruhig? */
  get still() { return Math.abs(this.tx) < 0.24 && Math.abs(this.tz) < 0.35; }

  /**
   * ax, ay, az: gemessene Beschleunigung minus Schwerkraft im Fahrzeugraum (rechts, oben, hinten) in m/s².
   * fill: lose Ladung als Anteil der Zuladung. Gibt die Seite zurück, über die gerade Münzen fallen.
   */
  step(ax: number, ay: number, az: number, fill: number, sacks: number, dt: number): 'left' | 'right' | null {
    this.block(sacks); const k = Math.min(1, dt * 14), down = Math.max(4, ay); this.tx += (clamp(-ax / down, -1.25, 1.25) - this.tx) * k; this.tz += (clamp(-az / down, -1.25, 1.25) - this.tz) * k;
    this.shake += (clamp(Math.abs(ay - G) / G, 0, 1) - this.shake) * Math.min(1, dt * 9);
    const h = this.h, want = fill * FULL * this.rim * CELLS; let have = 0; for (let i = 0; i < CELLS; i++) have += h[i];
    if (want - have > this.rim * CELLS * 0.2) this.heap(want); // auf einen Schlag gesetzt, nicht geschüttet
    else if (want > have + 1e-9) { this.pour(want - have, this.at[0], this.at[1]); this.shake = Math.max(this.shake, 0.55); } // fallende Münzen rütteln den Haufen flacher
    else if (want < have - 1e-9) { if (fill <= 0) h.fill(0); else this.scrape(have - want); }
    if (ay > 2.5) this.slide(dt);
    this.sum(); const s = this.sx < 0 ? -1 : 1;
    if (!this.armed) { this.calm = Math.abs(this.tx) < 0.3 ? this.calm + dt : 0; if (this.calm > 0.5) { this.armed = true; this.calm = 0; } return null; }
    if (fill > 0 && this.edge > 1 && this.tx * s > 0.34) { this.armed = false; this.calm = 0; this.side = s; return s < 0 ? 'left' : 'right'; }
    return null;
  }
  /** Eine Runde Rutschen über alle Zellkanten */
  private slide(dt: number) {
    const h = this.h, d = this.d, top = this.rim * BRIM * 1.1, loosen = 1 - this.shake * 0.38; d.fill(0);
    for (let a = 0; a < 2; a++) {
      const v = a ? this.w : this.u, step = a ? this.dz : this.dx, tilt = a ? this.tz : this.tx, off = a ? NX : 1;
      for (let i = 0; i < CELLS; i++) {
        if (a ? i >= CELLS - NX : i % NX === NX - 1) continue; const j = i + off; if (this.shut[i] || this.shut[j]) { v[i] = 0; continue; }
        const s = (h[i] - h[j]) / step + tilt; let q = v[i];
        if (q === 0) { if (Math.abs(s) < STICK * GRIP[i + a * CELLS] * loosen) continue; q = Math.sign(s) * 0.02; }
        const g = Math.sign(q); q += G * (s - g * SLIDE * loosen) * dt; if (q * g <= 0) { v[i] = 0; continue; } q = clamp(q, -SPEED, SPEED);
        const src = q > 0 ? i : j, dst = q > 0 ? j : i; if (h[src] < 0.012 || (h[dst] > top && (a ? dst < NX || dst >= CELLS - NX : dst % NX === 0 || dst % NX === NX - 1))) { v[i] = 0; continue; }
        v[i] = q; const m = Math.min((Math.abs(q) * dt * Math.min(LAYER, h[src] * 0.6)) / step, h[src] * 0.2); d[src] -= m; d[dst] += m;
      }
    }
    for (let i = 0; i < CELLS; i++) h[i] = Math.max(0, h[i] + d[i]);
  }
  /** Höhen als kurzer Text für den Netzverkehr, 1 Zeichen je Zelle in Stufen von 2 cm */
  pack() { let s = ''; for (let i = 0; i < CELLS; i++) s += String.fromCharCode(48 + Math.min(74, Math.round(this.h[i] * 50))); return s; }
  toJSON() { return { h: [...this.h], u: [...this.u], w: [...this.w], tx: this.tx, tz: this.tz, shake: this.shake, at: [...this.at] as [number, number], sacks: this.sacks, side: this.side, armed: this.armed, calm: this.calm }; }
  /** Ältere Spielstände kennen keine Zellen, dann liegt die Ladung eben */
  restore(j: Partial<ReturnType<Cargo['toJSON']>>) { const n = j.sacks ?? 0; if (Array.isArray(j.h) && j.h.length === CELLS) { this.block(n); this.h = [...j.h]; this.u = [...(j.u ?? this.u)]; this.w = [...(j.w ?? this.w)]; this.tx = j.tx ?? 0; this.tz = j.tz ?? 0; this.shake = j.shake ?? 0; this.at = j.at ?? this.at; this.side = j.side ?? 0; } this.armed = j.armed ?? true; this.calm = j.calm ?? 0; this.sum(); }
}
/** Lage der beiden Säcke längs, passend zu gurt1 und gurt2 im Modell */
export const SACK_Z = (b: Bed): [number, number] => (b.z0 > 0 ? [1.95, 0.75] : [1.95, 0.55]);
export const unpack = (s: string) => Array.from({ length: CELLS }, (_, i) => ((s.charCodeAt(i) || 48) - 48) / 50);
/** Sichtbare Säcke zu einem verzurrten Betrag */
export const sacksFor = (strapped: number) => (strapped > 6000 ? 2 : strapped > 0 ? 1 : 0);
