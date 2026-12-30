import * as THREE from 'three';
import { MAT, uber, type UberOpts } from './uber';

export interface Part { name: string; pivot: THREE.Vector3; parent: string; geo: THREE.BufferGeometry }
export type Model = Part[];
export const MODELS: Record<string, Model> = {};
interface H { n: string; p: number[]; up: string; s: number; vc: number; ic: number; pos: number; nor: number; am: number; idx: number; big: boolean; j?: number; w?: number }

/** Eigenes Binärformat aus tools/blender/kit.py */
export function parseModels(buf: ArrayBuffer) {
  const n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as Record<string, H[]>, o = 4 + n;
  for (const [name, parts] of Object.entries(head)) MODELS[name] = parts.map((h) => {
    const g = new THREE.BufferGeometry(), q = new Int16Array(buf, o + h.pos, h.vc * 4), p = new Float32Array(h.vc * 3), s = h.s / 32767;
    for (let i = 0; i < h.vc; i++) { p[i * 3] = q[i * 4] * s; p[i * 3 + 1] = q[i * 4 + 1] * s; p[i * 3 + 2] = q[i * 4 + 2] * s; }
    g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    const nb = new THREE.InterleavedBuffer(new Int8Array(buf, o + h.nor, h.vc * 4), 4); g.setAttribute('normal', new THREE.InterleavedBufferAttribute(nb, 3, 0, true));
    g.setAttribute('am', new THREE.BufferAttribute(new Uint8Array(buf, o + h.am, h.vc * 2), 2));
    if (h.j !== undefined) { g.setAttribute('skinIndex', new THREE.BufferAttribute(new Uint8Array(buf, o + h.j, h.vc * 4), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(new Uint8Array(buf, o + h.w!, h.vc * 4), 4, true)); }
    g.setIndex(new THREE.BufferAttribute(h.big ? new Uint32Array(buf, o + h.idx, h.ic) : new Uint16Array(buf, o + h.idx, h.ic), 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    return { name: h.n, pivot: new THREE.Vector3(...h.p), parent: h.up, geo: g };
  });
}
export async function loadModels(base: string, onProgress?: (f: number) => void) {
  let k = 0; const files = ['crew', 'cars', 'welt', 'stadt'];
  await Promise.all(files.map(async (f) => { const r = await fetch(`${base}models/${f}.bbm`); if (!r.ok) throw new Error(`Modelle ${f} fehlen (${r.status})`); parseModels(await r.arrayBuffer()); onProgress?.(++k / files.length); }));
}
export interface Inst extends THREE.Group { parts: Record<string, THREE.Object3D> }
/** Modell als Baum beweglicher Teile */
export function make(name: string, o: UberOpts = {}, shadow = true): Inst {
  const m = MODELS[name]; if (!m) throw new Error(`Modell ${name} fehlt`);
  const root = new THREE.Group() as Inst; root.name = name; root.parts = {};
  for (const p of m) { const g = new THREE.Group(), me = new THREE.Mesh(p.geo, uber(o)); me.castShadow = me.receiveShadow = shadow; g.add(me); g.name = p.name; root.parts[p.name] = g; }
  for (const p of m) { const up = m.find((x) => x.name === p.parent), g = root.parts[p.name]; g.position.copy(p.pivot); if (up) { g.position.sub(up.pivot); root.parts[p.parent].add(g); } else root.add(g); }
  return root;
}
const COARSE = new WeakMap<THREE.BufferGeometry, { geo: THREE.BufferGeometry; cell: number }>();
/** Grobe Fassung für die Ferne: Punkte im selben Rasterfeld fallen zusammen, Material und Formwirkung bleiben. am: x Verdeckung, y Material */
export function coarse(g: THREE.BufferGeometry, keep = 0.42): { geo: THREE.BufferGeometry; cell: number } {
  const old = COARSE.get(g); if (old) return old; let cell = 0.1, geo = g; for (; cell < 0.5; cell *= 1.25) { geo = cluster(g, cell); if (geo.index!.count < g.index!.count * keep) break; }
  const r = geo.index!.count < g.index!.count * 0.75 ? { geo, cell } : { geo: g, cell }; COARSE.set(g, r); return r;
}
/** Schrift bleibt lesbar */
const INK = new Set([MAT.ink, MAT.werbtinte]);
function cluster(g: THREE.BufferGeometry, cell: number): THREE.BufferGeometry {
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), a = g.getAttribute('am'), id = new Map<string, number>(), to = new Uint32Array(p.count), S: number[][] = [];
  // Heben sich die Normalen in einem Feld auf, liegt dort etwas Dünnes (Mast, Latte, Seil). Dann bleibt je Himmelsrichtung ein Punkt, sonst verschwände es.
  const key = new Array<string>(p.count), sum = new Map<string, number[]>(); for (let i = 0; i < p.count; i++) { const m = a.getY(i), c = INK.has(m) ? 0.06 : cell, k = (key[i] = `${Math.round(p.getX(i) / c)}|${Math.round(p.getY(i) / c)}|${Math.round(p.getZ(i) / c)}|${m}`), s = sum.get(k) ?? sum.set(k, [0, 0, 0, 0]).get(k)!; s[0] += n.getX(i); s[1] += n.getY(i); s[2] += n.getZ(i); s[3]++; }
  const side = (i: number) => { const v = [n.getX(i), n.getY(i), n.getZ(i)], q = v.map(Math.abs), j = q[0] >= q[1] && q[0] >= q[2] ? 0 : q[1] >= q[2] ? 1 : 2; return `${j}${v[j] > 0}`; };
  for (let i = 0; i < p.count; i++) { const q = sum.get(key[i])!, k = Math.hypot(q[0], q[1], q[2]) < q[3] * 0.85 ? key[i] + side(i) : key[i]; let c = id.get(k); if (c === undefined) { c = S.length; id.set(k, c); S.push([0, 0, 0, 0, 0, 0, 0, a.getY(i), 0]); } to[i] = c; const s = S[c]; s[0] += p.getX(i); s[1] += p.getY(i); s[2] += p.getZ(i); s[3] += n.getX(i); s[4] += n.getY(i); s[5] += n.getZ(i); s[6]++; s[8] += a.getX(i); }
  const I: number[] = [], seen = new Set<string>(), x = g.index!; for (let i = 0; i < x.count; i += 3) { const u = to[x.getX(i)], v = to[x.getX(i + 1)], w = to[x.getX(i + 2)]; if (u === v || v === w || u === w) continue; const k = u < v && u < w ? `${u},${v},${w}` : v < w ? `${v},${w},${u}` : `${w},${u},${v}`; if (seen.has(k)) continue; seen.add(k); I.push(u, v, w); }
  const P = new Float32Array(S.length * 3), N = new Float32Array(S.length * 3), A = new Uint8Array(S.length * 2); S.forEach((s, i) => { const l = Math.hypot(s[3], s[4], s[5]) || 1; for (let k = 0; k < 3; k++) { P[i * 3 + k] = s[k] / s[6]; N[i * 3 + k] = s[3 + k] / l; } A[i * 2] = s[8] / s[6]; A[i * 2 + 1] = s[7]; });
  const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(P, 3)); r.setAttribute('normal', new THREE.BufferAttribute(N, 3)); r.setAttribute('am', new THREE.BufferAttribute(A, 2)); r.setIndex(I); r.boundingSphere = g.boundingSphere; r.boundingBox = g.boundingBox;
  return r;
}
/** Verschmolzene Geometrie aller Teile, für Instanzen */
const SOLID = new WeakMap<Model, THREE.BufferGeometry>();
export function solid(name: string): THREE.BufferGeometry {
  const m = MODELS[name]; if (!m) throw new Error(`Modell ${name} fehlt`);
  if (m.length === 1 && m[0].pivot.lengthSq() === 0) return m[0].geo; const had = SOLID.get(m); if (had) return had; const all = merge(m.map((p) => ({ g: p.geo, m: new THREE.Matrix4().makeTranslation(p.pivot) }))); SOLID.set(m, all); return all;
}
export function merge(l: { g: THREE.BufferGeometry; m?: THREE.Matrix4 }[]): THREE.BufferGeometry {
  let vc = 0, ic = 0; for (const { g } of l) { vc += g.getAttribute('position').count; ic += g.index ? g.index.count : g.getAttribute('position').count; }
  const P = new Float32Array(vc * 3), N = new Float32Array(vc * 3), A = new Uint8Array(vc * 2), I = new Uint32Array(ic), v = new THREE.Vector3(), nm = new THREE.Matrix3(); let o = 0, k = 0;
  for (const { g, m } of l) {
    const p = g.getAttribute('position'), n = g.getAttribute('normal'), a = g.getAttribute('am'); if (m) nm.getNormalMatrix(m);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i); if (m) v.applyMatrix4(m); v.toArray(P, (o + i) * 3); v.fromBufferAttribute(n, i); if (m) v.applyMatrix3(nm).normalize(); v.toArray(N, (o + i) * 3);
      A[(o + i) * 2] = a.getX(i); A[(o + i) * 2 + 1] = a.getY(i);
    }
    if (g.index) for (let i = 0; i < g.index.count; i++) I[k++] = g.index.getX(i) + o; else for (let i = 0; i < p.count; i++) I[k++] = o + i;
    o += p.count;
  }
  const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(P, 3)); r.setAttribute('normal', new THREE.BufferAttribute(N, 3)); r.setAttribute('am', new THREE.BufferAttribute(A, 2)); r.setIndex(new THREE.BufferAttribute(I, 1)); r.computeBoundingSphere(); r.computeBoundingBox(); return r;
}
