import { clamp } from '../core/math';

/**
 * Die lose Schüttung als gedämpfte Masse in der Ladefläche.
 * sx: -1 an der linken, +1 an der rechten Bordwand. sz: -1 vorn, +1 hinten.
 */
export class Cargo {
  sx = 0; sz = 0; vx = 0; vz = 0;
  armed = true; calm = 0;
  /** Wie nah liegt die Goldkante an der Bordkante? ab 1 läuft es über */
  edge = 0;

  /** ax, az: Beschleunigung des Fahrzeugs nach rechts und nach hinten in m/s² */
  step(ax: number, az: number, fill: number, dt: number): 'left' | 'right' | null {
    const w = 5.2, z = 0.42;
    const tx = clamp(-ax / 6, -1.4, 1.4), tz = clamp(-az / 9, -1.2, 1.2);
    this.vx += (w * w * (tx - this.sx) - 2 * z * w * this.vx) * dt; this.sx += this.vx * dt;
    this.vz += (w * w * (tz - this.sz) - 2 * z * w * this.vz) * dt; this.sz += this.vz * dt;
    this.sx = clamp(this.sx, -1.5, 1.5); this.sz = clamp(this.sz, -1.3, 1.3);
    this.edge = fill * (0.62 + 0.52 * Math.abs(this.sx));
    if (!this.armed) {
      this.calm = Math.abs(this.sx) < 0.35 ? this.calm + dt : 0;
      if (this.calm > 0.5) { this.armed = true; this.calm = 0; }
      return null;
    }
    if (fill > 0 && this.edge > 1) { this.armed = false; this.calm = 0; return this.sx < 0 ? 'left' : 'right'; }
    return null;
  }
}
