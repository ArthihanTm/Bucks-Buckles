export type V3 = [number, number, number];
export type Q4 = [number, number, number, number];
export interface XYZ { x: number; y: number; z: number }

export const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const smooth = (a: number, b: number, v: number) => { const t = clamp((v - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
export const add = (a: V3, b: V3): V3 => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
export const sub = (a: V3, b: V3): V3 => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
export const mul = (a: V3, s: number): V3 => [a[0] * s, a[1] * s, a[2] * s];
export const dot = (a: V3, b: V3) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
export const cross = (a: V3, b: V3): V3 => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const len = (a: V3) => Math.sqrt(dot(a, a));
export const norm = (a: V3): V3 => { const l = len(a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };
export const dist2 = (ax: number, az: number, bx: number, bz: number) => Math.hypot(ax - bx, az - bz);
export const v3 = (o: XYZ): V3 => [o.x, o.y, o.z];
export const xyz = (a: V3): XYZ => ({ x: a[0], y: a[1], z: a[2] });
/** Vektor mit Quaternion drehen */
export function rot(q: Q4, v: V3): V3 {
  const [x, y, z, w] = q, [a, b, c] = v;
  const tx = 2 * (y * c - z * b), ty = 2 * (z * a - x * c), tz = 2 * (x * b - y * a);
  return [a + w * tx + y * tz - z * ty, b + w * ty + z * tx - x * tz, c + w * tz + x * ty - y * tx];
}
export const inv = (q: Q4): Q4 => [-q[0], -q[1], -q[2], q[3]];
export const qmul = (a: Q4, b: Q4): Q4 => [
  a[3] * b[0] + a[0] * b[3] + a[1] * b[2] - a[2] * b[1],
  a[3] * b[1] - a[0] * b[2] + a[1] * b[3] + a[2] * b[0],
  a[3] * b[2] + a[0] * b[1] - a[1] * b[0] + a[2] * b[3],
  a[3] * b[3] - a[0] * b[0] - a[1] * b[1] - a[2] * b[2],
];
export const axis = (ax: V3, ang: number): Q4 => { const s = Math.sin(ang / 2); return [ax[0] * s, ax[1] * s, ax[2] * s, Math.cos(ang / 2)]; };
/** Gieren um y: Blickrichtung ist -z, positive Winkel drehen nach links */
export const yawQ = (a: number): Q4 => axis([0, 1, 0], a);
export const fwd = (yaw: number): V3 => [-Math.sin(yaw), 0, -Math.cos(yaw)];
export const yawTo = (dx: number, dz: number) => Math.atan2(-dx, -dz);
export const angDiff = (a: number, b: number) => { let d = (a - b) % (2 * Math.PI); if (d > Math.PI) d -= 2 * Math.PI; if (d < -Math.PI) d += 2 * Math.PI; return d; };
/** Orientierung mit -z entlang d, y möglichst oben */
export function lookQ(d: V3): Q4 {
  const yaw = yawTo(d[0], d[2]), pitch = Math.atan2(d[1], Math.hypot(d[0], d[2]));
  return qmul(yawQ(yaw), axis([1, 0, 0], pitch));
}
export const r2 = (v: number) => Math.round(v * 100) / 100;
export const r3 = (v: number) => Math.round(v * 1000) / 1000;
