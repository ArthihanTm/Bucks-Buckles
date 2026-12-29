import * as THREE from 'three';
import { uber, type UberOpts } from './uber';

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
/** Verschmolzene Geometrie aller Teile, für Instanzen */
export function solid(name: string): THREE.BufferGeometry {
  const m = MODELS[name]; if (!m) throw new Error(`Modell ${name} fehlt`);
  if (m.length === 1 && m[0].pivot.lengthSq() === 0) return m[0].geo;
  return merge(m.map((p) => ({ g: p.geo, m: new THREE.Matrix4().makeTranslation(p.pivot) })));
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
