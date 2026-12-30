import * as THREE from 'three';
import { clamp } from '../core/math';
import { Rng } from '../core/rng';
import { MAT } from './uber';

// Bretter, Stämme und Bruchsteine, deren Länge erst die Karte bestimmt. Gebaut wie brett(), rundholz() und relief() in tools/blender/kit.py:
// plane Seiten mit Fase, Stirnholz an den Enden, Faserkoordinaten für die Maserung, Nagespuren nur, wo ein Biber zugebissen hat.
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
export interface Teil { g: THREE.BufferGeometry; m?: THREE.Matrix4 }
/** Flächen mit eigener Normale sammeln. Faser: Lage im Brett (quer, längs, dick) */
class Netz {
  P: number[] = []; N: number[] = []; A: number[] = []; T: number[] = []; I: number[] = [];
  punkt(p: THREE.Vector3, n: THREE.Vector3, f: number[], ao: number, m: number, ab: number, ton: number) { this.P.push(p.x, p.y, p.z); this.N.push(n.x, n.y, n.z); this.T.push(f[0] * 1024, f[1] * 1024, f[2] * 1024, 0); this.A.push(clamp(ao, 0, 1) * 255, m, clamp(ab, 0.01, 1) * 255, clamp(ton, 0.01, 1) * 255); return this.P.length / 3 - 1; }
  /** Vieleck, gegen den Uhrzeiger von aussen gesehen */
  flaeche(q: THREE.Vector3[], f: number[][], m: number, ton: number, ao: number[], ab: number[]) { const n = V(); for (let i = 1; i < q.length - 1; i++) n.add(q[i].clone().sub(q[0]).cross(q[i + 1].clone().sub(q[0]))); n.normalize(); const k = q.map((p, i) => this.punkt(p, n, f[i], ao[i], m, ab[i], ton)); for (let i = 1; i < k.length - 1; i++) this.I.push(k[0], k[i], k[i + 1]); }
  geo() { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(this.P), 3)); g.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(this.N), 3)); g.setAttribute('am', new THREE.BufferAttribute(new Uint8Array(this.A), 4)); g.setAttribute('tq', new THREE.BufferAttribute(new Int16Array(this.T.map((x) => clamp(x, -32000, 32000))), 4)); g.setIndex(this.I); return g; }
}
export interface BrettOpt {
  /** Durchhang in der Mitte in Metern */ sag?: number; /** Verzug in Bogenmass über die Länge */ dreh?: number; /** Versatz der Schnittkanten in Metern */ schief?: [number, number];
  /** Nagespuren: Lage 0…1, Seite ±1, Radius */ biss?: [number, number, number][]; /** Nägel oben, Lage längs in Metern ab Mitte */ nagel?: number[]; ao?: number; fase?: number; ton?: number;
}
/** Brett längs z, w breit (x), h dick (y) */
export function brett(w: number, h: number, l: number, mat: string, rnd: Rng, o: BrettOpt = {}): THREE.BufferGeometry {
  const nz = new Netz(), m = MAT[mat], ton = o.ton ?? rnd.next(), ao = o.ao ?? 1, f = o.fase ?? Math.min(0.014, h * 0.22, w * 0.2), hw = w / 2, hh = h / 2, sch = o.schief ?? [rnd.range(-0.012, 0.012), rnd.range(-0.012, 0.012)];
  const sec = [[-hw + f, -hh], [hw - f, -hh], [hw, -hh + f], [hw, hh - f], [hw - f, hh], [-hw + f, hh], [-hw, hh - f], [-hw, -hh + f]], st = new Set([0, f / l, 1 - f / l, 1]); if (o.sag || o.dreh) for (const q of [0.25, 0.5, 0.75]) st.add(q);
  for (const [p, , r] of o.biss ?? []) for (const q of [-1, -0.72, -0.38, 0, 0.38, 0.72, 1]) { const u = p + (r / l) * q; if (u > 0.004 && u < 0.996) st.add(u); }
  const S = [...st].sort((a, b) => a - b), pt = (u: number, i: number): [THREE.Vector3, number[]] => {
    const end = u === 0 || u === 1; let [x, y] = sec[i]; if (end) { x = Math.sign(x) * Math.max(0, Math.abs(x) - f * 0.8); y = Math.sign(y) * Math.max(0, Math.abs(y) - f * 0.8); }
    for (const [p, s, r] of o.biss ?? []) { const d = (Math.abs(u - p) * l) / r; if (d < 1 && x * s > 0) x -= s * r * 0.8 * Math.sqrt(1 - d * d) * (0.82 + 0.18 * Math.abs(Math.cos(d * 4.2))); }
    const a = (o.dreh ?? 0) * (u - 0.5), c = Math.cos(a), sn = Math.sin(a), z = (u - 0.5) * l + (u < 0.06 ? sch[0] : u > 0.94 ? sch[1] : 0) * (x / hw), q = V(x * c - y * sn, x * sn + y * c - (o.sag ?? 0) * (1 - (2 * u - 1) ** 2), z); return [q, [x, z, y]];
  };
  const ab = (i: number, u: number) => (i % 2 ? 0.6 : 0.52) + (u < 0.02 || u > 0.98 ? 0.16 : 0) + (o.biss?.some(([p, , r]) => Math.abs(u - p) * l < r) ? 0.2 : 0), dk = (i: number) => ao * (i === 1 || i === 0 ? 0.72 : i === 2 || i === 7 ? 0.84 : 1);
  for (let k = 0; k < S.length - 1; k++) for (let i = 0; i < 8; i++) { const j = (i + 1) % 8, q = [pt(S[k], i), pt(S[k], j), pt(S[k + 1], j), pt(S[k + 1], i)]; nz.flaeche(q.map((x) => x[0]), q.map((x) => x[1]), m, ton, [dk(i), dk(j), dk(j), dk(i)], [ab(i, S[k]), ab(j, S[k]), ab(j, S[k + 1]), ab(i, S[k + 1])]); }
  for (const u of [0, 1]) { const q = sec.map((_, i) => pt(u, u ? i : 7 - i)); nz.flaeche(q.map((x) => x[0]), q.map((x) => x[1]), m, ton, q.map(() => ao * 0.9), q.map(() => 0.66)); }
  for (const z of o.nagel ?? []) { const x = rnd.range(-0.18, 0.18) * w, y = hh - (o.sag ?? 0) * (1 - (2 * (z / l)) ** 2), r = 0.016, c = V(x, y + 0.007, z), ri = Array.from({ length: 6 }, (_, i) => V(x + r * Math.cos(i * 1.047), y - 0.002, z + r * Math.sin(i * 1.047))); for (let i = 0; i < 6; i++) nz.flaeche([c, ri[(i + 1) % 6], ri[i]], [[0, 0, 0], [0, 0, 0], [0, 0, 0]], MAT.iron, 0.4, [1, 0.8, 0.8], [0.6, 0.5, 0.5]); }
  return nz.geo();
}
/** Stamm von a nach b: verjüngt, leicht krumm, Rinde aussen, an den Enden Holz. spitz: unteres Ende abgenagt */
export function stamm(a: THREE.Vector3, b: THREE.Vector3, r0: number, r1: number, mat: string, rnd: Rng, seg = 8, spitz = false): Teil {
  const nz = new Netz(), d = b.clone().sub(a), L = d.length(), m = MAT[mat], ton = rnd.next(), hell = MAT.holzhell, bx = rnd.range(-1, 1) * L * 0.018, bz = rnd.range(-1, 1) * L * 0.018, nr = L > 1.6 ? 5 : 3, w = Array.from({ length: seg }, () => rnd.range(0.92, 1.07)), ph = rnd.range(0, 6);
  const ring = (u: number, k = 1) => Array.from({ length: seg }, (_, i) => { const t = (i / seg) * 6.28318, r = (r0 + (r1 - r0) * u) * w[i] * k * (1 + 0.05 * Math.sin(u * 9 + ph + i)); return V(Math.cos(t) * r + bx * Math.sin(u * Math.PI), u * L, Math.sin(t) * r + bz * Math.sin(u * Math.PI)); });
  const us = Array.from({ length: nr }, (_, i) => i / (nr - 1)); if (spitz) us[0] = Math.min(0.12, (r0 * 2.4) / L);
  const R = us.map((u) => ring(u)), mitte = (u: number) => V(bx * Math.sin(u * Math.PI), u * L, bz * Math.sin(u * Math.PI)), ix: number[][] = [];
  R.forEach((q, k) => ix.push(Array.from({ length: seg + 1 }, (_, i) => { const p = q[i % seg], n = p.clone().sub(mitte(us[k])).normalize(); return nz.punkt(p, n, [(i / seg) * 6.283 * r0, p.y, 0], 0.72 + 0.28 * us[k], m, 0.5 + (w[i % seg] - 1) * 1.2, ton); })));
  for (let k = 0; k < nr - 1; k++) for (let i = 0; i < seg; i++) nz.I.push(ix[k][i], ix[k + 1][i], ix[k + 1][i + 1], ix[k][i], ix[k + 1][i + 1], ix[k][i + 1]);
  const flach = (p: THREE.Vector3) => [p.x, p.y, p.z], einl = 0.93;
  for (const u of [0, 1] as const) { const q = R[u ? nr - 1 : 0]; if (!u && spitz) { const t = V(rnd.range(-0.2, 0.2) * r0, 0, rnd.range(-0.2, 0.2) * r0); for (let i = 0; i < seg; i++) { const e = [t, q[i], q[(i + 1) % seg]]; nz.flaeche(e, e.map(flach), hell, ton, [0.7, 0.85, 0.85], [0.7, 0.6, 0.6]); } continue; }
    const c = mitte(u), z = q.map((p) => p.clone().lerp(c, 1 - einl)), e = u ? [...z].reverse() : z; for (let i = 0; i < seg; i++) { const j = (i + 1) % seg, s = u ? [q[j], q[i], z[i], z[j]] : [q[i], q[j], z[j], z[i]]; nz.flaeche(s, s.map(flach), m, ton, [0.9, 0.9, 0.8, 0.8], [0.7, 0.7, 0.6, 0.6]); } nz.flaeche(e, e.map(flach), hell, ton, e.map(() => 0.9), e.map(() => 0.55)); }
  return { g: nz.geo(), m: new THREE.Matrix4().compose(a.clone(), new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), d.normalize()), V(1, 1, 1)) };
}
/** Seil um einen Stoss: drei Windungen, eine sitzt schief */
export function bund(c: THREE.Vector3, axis: THREE.Vector3, r: number, rnd: Rng, mat = 'garn'): Teil {
  const nz = new Netz(), n = 9, d = 0.026, m = MAT[mat], ton = rnd.range(0.35, 0.65);
  for (let k = 0; k < 3; k++) { const y = (k - 1) * d * 1.7, sx = rnd.range(-0.2, 0.2), sz = rnd.range(-0.2, 0.2), ix: number[][] = []; for (let i = 0; i <= n; i++) { const t = (i / n) * 6.28318, c1 = Math.cos(t), s1 = Math.sin(t); ix.push([0, 1, 2, 3].map((j) => { const e = (j / 3) * 3.4 - 1.7, rr = r + d * Math.cos(e) * 0.9, p = V(c1 * rr, y + Math.sin(e) * d + (c1 * sx + s1 * sz) * r, s1 * rr); return nz.punkt(p, V(c1 * Math.cos(e), Math.sin(e), s1 * Math.cos(e)).normalize(), [t * r, y, 0], j === 0 || j === 3 ? 0.6 : 1, m, 0.52, ton); })); } for (let i = 0; i < n; i++) for (let j = 0; j < 3; j++) nz.I.push(ix[i][j], ix[i][j + 1], ix[i + 1][j + 1], ix[i][j], ix[i + 1][j + 1], ix[i + 1][j]); }
  return { g: nz.geo(), m: new THREE.Matrix4().compose(c.clone(), new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), axis.clone().normalize()), V(1, 1, 1)) };
}
/** Behauener Stein, jede Ecke sitzt etwas anders */
export function stein(w: number, h: number, l: number, mat: string, rnd: Rng, f = 0.05, ao = 1): THREE.BufferGeometry {
  const nz = new Netz(), m = MAT[mat], ton = rnd.range(0.2, 0.9), H = [w / 2, h / 2, l / 2], j = Math.min(w, h, l) * 0.05, off = [rnd.range(0, 9), rnd.range(0, 9), rnd.range(0, 9)], C = new Map<string, THREE.Vector3>(), P = (s: number[], ax: number) => { const k = s.join(), e = C.get(k) ?? C.set(k, V(rnd.range(-j, j), rnd.range(-j, j), rnd.range(-j, j))).get(k)!, q = H.map((x, i) => (i === ax ? x : x - f) * s[i]); return V(q[0], q[1], q[2]).add(e); };
  const put = (q: THREE.Vector3[], n: THREE.Vector3, ab: number) => { const c = V(); for (let i = 1; i < q.length - 1; i++) c.add(q[i].clone().sub(q[0]).cross(q[i + 1].clone().sub(q[0]))); if (c.dot(n) < 0) q.reverse(); nz.flaeche(q, q.map((p) => [p.x + off[0], p.y + off[1], p.z + off[2]]), m, ton, q.map((p) => ao * (0.78 + 0.22 * clamp(p.y / h + 0.5, 0, 1))), q.map(() => ab)); };
  for (let ax = 0; ax < 3; ax++) { const u = (ax + 1) % 3, v = (ax + 2) % 3; for (const sg of [-1, 1]) { const s = (a: number, b: number) => { const k = [0, 0, 0]; k[ax] = sg; k[u] = a; k[v] = b; return k; }, n = V(); n.setComponent(ax, sg); put([P(s(-1, -1), ax), P(s(1, -1), ax), P(s(1, 1), ax), P(s(-1, 1), ax)], n, 0.5); }
    for (const a of [-1, 1]) for (const b of [-1, 1]) { const s = (t: number) => { const k = [0, 0, 0]; k[ax] = t; k[u] = a; k[v] = b; return k; }, n = V(); n.setComponent(u, a); n.setComponent(v, b); put([P(s(-1), u), P(s(1), u), P(s(1), v), P(s(-1), v)], n, 0.62); } }
  for (const a of [-1, 1]) for (const b of [-1, 1]) for (const c of [-1, 1]) put([0, 1, 2].map((ax) => P([a, b, c], ax)), V(a, b, c), 0.68);
  return nz.geo();
}
/** Trockenmauer in Lagen, Mitte unten im Nullpunkt, w längs x */
export function mauer(w: number, h: number, l: number, mat: string, rnd: Rng, m4: THREE.Matrix4): Teil[] {
  const o: Teil[] = [], n = Math.max(2, Math.round(h / 0.42)), hh = h / n; for (let r = 0; r < n; r++) for (let x = -w / 2; x < w / 2 - 0.05; ) { let b = Math.min(rnd.range(0.55, 1.05), w / 2 - x); if (w / 2 - x - b < 0.3) b = w / 2 - x; const g = stein(b - 0.025, hh - 0.02, l * rnd.range(0.94, 1.08), mat, rnd, 0.05, 0.75 + (0.25 * (r + 1)) / n); o.push({ g, m: m4.clone().multiply(new THREE.Matrix4().makeTranslation(x + b / 2, hh * (r + 0.5), rnd.range(-0.03, 0.03))) }); x += b; } return o;
}
/** Aufgeworfene Erde längs z: unten breit, oben unruhig, mit ein paar Klumpen */
export function aufwurf(l: number, r: number, h: number, mat: string, rnd: Rng): THREE.BufferGeometry {
  const n = Math.max(3, Math.round(l / 0.28)), k = 8, P: number[] = [], I: number[] = [], T: number[] = [], A: number[] = [], ph = [rnd.range(0, 9), rnd.range(0, 9), rnd.range(0, 9)], H = Array.from({ length: n + 1 }, () => rnd.range(0.78, 1.14));
  for (let i = 0; i <= n; i++) for (let j = 0; j <= k; j++) { const z = (i / n - 0.5) * l, a = (j / k) * Math.PI, e = i === 0 || i === n ? 0.82 : 1, w = 1 + 0.13 * Math.sin(z * 5.1 + j * 1.7 + ph[0]) + 0.08 * Math.sin(z * 11 - j * 2.3 + ph[1]), y = Math.pow(Math.sin(a), 0.8) * h * H[i] * w * e; P.push(-Math.cos(a) * r * (1.25 - 0.25 * Math.sin(a)) * w, y, z); T.push(P[P.length - 3] * 1024, y * 1024, z * 1024, 0); A.push((0.6 + 0.4 * Math.sin(a)) * 255, MAT[mat], 128, 90 + 60 * Math.sin(z * 2 + ph[2])); if (i < n && j < k) { const q = i * (k + 1) + j; I.push(q, q + k + 1, q + k + 2, q, q + k + 2, q + 1); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(P), 3)); g.setAttribute('am', new THREE.BufferAttribute(new Uint8Array(A), 4)); g.setAttribute('tq', new THREE.BufferAttribute(new Int16Array(T), 4)); g.setIndex(I); g.computeVertexNormals(); return g;
}
