import * as THREE from 'three';
import { MAT, uber, type UberOpts } from './uber';

export interface Part { name: string; pivot: THREE.Vector3; parent: string; geo: THREE.BufferGeometry }
export type Model = Part[];
export const MODELS: Record<string, Model> = {};
interface H { n: string; p: number[]; up: string; s: number; vc: number; ic: number; pos: number; nor: number; am: number; idx: number; big: boolean; tq?: number; j?: number; w?: number }

/** Ein Feld aus der Datei: je Spalte Differenzen zum Vorgänger, Vorzeichen hinten, Byte für Byte in eigener Ebene (Gegenstück: push() in tools/blender/kit.py). `step` ist der Abstand der Ecken im Ziel, bei Bedarf mit Luft für vier Werte. */
function feld<T extends Int8Array | Uint8Array | Int16Array | Uint16Array | Uint32Array>(b: Uint8Array, at: number, n: number, cols: number, step: number, out: T): T {
  const by = out.BYTES_PER_ELEMENT; for (let c = 0; c < cols; c++, at += n * by) { let v = 0; for (let i = 0; i < n; i++) { let z = 0; for (let k = by - 1; k >= 0; k--) z = (z << 8) | b[at + k * n + i]; v += (z >>> 1) ^ -(z & 1); out[i * step + c] = v; } } return out;
}
/** Eigenes Binärformat aus tools/blender/kit.py */
export function parseModels(buf: ArrayBuffer) {
  const n = new DataView(buf).getUint32(0, true), head = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))) as Record<string, H[]>, b = new Uint8Array(buf, 4 + n);
  for (const [name, parts] of Object.entries(head)) MODELS[name] = parts.map((h) => {
    const g = new THREE.BufferGeometry(), q = feld(b, h.pos, h.vc, 3, 3, new Int16Array(h.vc * 3)), p = new Float32Array(h.vc * 3), s = h.s / 32767;
    for (let i = 0; i < p.length; i++) p[i] = q[i] * s;
    g.setAttribute('position', new THREE.BufferAttribute(p, 3));
    g.setAttribute('normal', new THREE.InterleavedBufferAttribute(new THREE.InterleavedBuffer(feld(b, h.nor, h.vc, 3, 4, new Int8Array(h.vc * 4)), 4), 3, 0, true));
    g.setAttribute('am', new THREE.BufferAttribute(feld(b, h.am, h.vc, 4, 4, new Uint8Array(h.vc * 4)), 4)); // Verdeckung, Material, Abrieb (128 neutral), Ton je Bauteil
    if (h.tq !== undefined) g.setAttribute('tq', new THREE.BufferAttribute(feld(b, h.tq, h.vc, 3, 4, new Int16Array(h.vc * 4)), 4)); // Faserkoordinaten in 1/1024 m, w = 0. Fehlt das Attribut, liefert WebGL w = 1 und der Shader nimmt die Lage.
    if (h.j !== undefined) { g.setAttribute('skinIndex', new THREE.BufferAttribute(feld(b, h.j, h.vc, 4, 4, new Uint8Array(h.vc * 4)), 4)); g.setAttribute('skinWeight', new THREE.BufferAttribute(feld(b, h.w!, h.vc, 4, 4, new Uint8Array(h.vc * 4)), 4, true)); }
    g.setIndex(new THREE.BufferAttribute(feld(b, h.idx, h.ic / 3, 3, 3, h.big ? new Uint32Array(h.ic) : new Uint16Array(h.ic)), 1));
    g.computeBoundingSphere(); g.computeBoundingBox();
    return { name: h.n, pivot: new THREE.Vector3(...h.p), parent: h.up, geo: g };
  });
}
/** Die Dateien liegen gepackt vor, weil .bbm von den meisten Servern unverdichtet ausgeliefert wird. */
export async function unpack(b: ArrayBuffer): Promise<ArrayBuffer> {
  const h = new Uint8Array(b, 0, 2); return h[0] === 0x1f && h[1] === 0x8b ? new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer() : b;
}
export async function loadModels(base: string, onProgress?: (f: number) => void) {
  let k = 0; const files = ['crew', 'cars', 'welt', 'stadt'];
  await Promise.all(files.map(async (f) => { const r = await fetch(`${base}models/${f}.bbm`); if (!r.ok) throw new Error(`Modelle ${f} fehlen (${r.status})`); parseModels(await unpack(await r.arrayBuffer())); onProgress?.(++k / files.length); })); linkFar();
}
const AT = new THREE.Vector3(), EYE = new THREE.Vector3(), SCHATTEN = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
export interface Inst extends THREE.Group { parts: Record<string, THREE.Object3D> }
/** Modell als Baum beweglicher Teile */
export function make(name: string, o: UberOpts = {}, shadow = true): Inst {
  const m = MODELS[name]; if (!m) throw new Error(`Modell ${name} fehlt`);
  const root = new THREE.Group() as Inst; root.name = name; root.parts = {};
  const weit = MODELS[`${name}_fern`], R = weit ? Math.max(...m.map((p) => p.geo.boundingSphere!.radius)) : 0;
  for (const p of m) {
    const g = new THREE.Group(), me = new THREE.Mesh(p.geo, uber(o)), f = weit?.find((x) => x.name === p.name); me.castShadow = me.receiveShadow = shadow; g.add(me); g.name = p.name; root.parts[p.name] = g; if (!f) continue;
    const d2 = (4 + Math.min(R * 6.5, 28)) ** 2; me.onBeforeRender = (_r, _s, cam) => { me.geometry = AT.setFromMatrixPosition(cam.matrixWorld).distanceToSquared(EYE.setFromMatrixPosition(me.matrixWorld)) < d2 ? p.geo : f.geo; }; // ab dem nächsten Bild
    if (shadow) { me.castShadow = false; const s = new THREE.Mesh(f.geo, SCHATTEN); s.castShadow = true; g.add(s); } // die Fernfassung genügt für den Schatten
  }
  for (const p of m) { const up = m.find((x) => x.name === p.parent), g = root.parts[p.name]; g.position.copy(p.pivot); if (up) { g.position.sub(up.pivot); root.parts[p.parent].add(g); } else root.add(g); }
  return root;
}
const COARSE = new WeakMap<THREE.BufferGeometry, { geo: THREE.BufferGeometry; cell: number }>();
/** Eigenes Fernmodell aus Blender (`name_fern`), sonst die gerasterte Fassung */
export function linkFar() { for (const n of Object.keys(MODELS)) if (MODELS[`${n}_fern`]) COARSE.set(solid(n), { geo: solid(`${n}_fern`), cell: 0.2 }); }
/** Grobe Fassung für die Ferne: Punkte im selben Rasterfeld fallen zusammen, Material und Formwirkung bleiben. am: x Verdeckung, y Material */
export function coarse(g: THREE.BufferGeometry, keep = 0.42): { geo: THREE.BufferGeometry; cell: number } {
  const old = COARSE.get(g); if (old) return old; let cell = 0.1, geo = g; for (; cell < 0.5; cell *= 1.25) { geo = cluster(g, cell); if (geo.index!.count < g.index!.count * keep) break; }
  const r = geo.index!.count < g.index!.count * 0.75 ? { geo, cell } : { geo: g, cell }; COARSE.set(g, r); return r;
}
/** Schrift bleibt lesbar */
const INK = new Set([MAT.ink, MAT.werbtinte]);
function cluster(g: THREE.BufferGeometry, cell: number): THREE.BufferGeometry {
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), a = g.getAttribute('am'), a4 = a.itemSize === 4, id = new Map<string, number>(), to = new Uint32Array(p.count), S: number[][] = [];
  // Heben sich die Normalen in einem Feld auf, liegt dort etwas Dünnes (Mast, Latte, Seil). Dann bleibt je Himmelsrichtung ein Punkt, sonst verschwände es.
  const key = new Array<string>(p.count), sum = new Map<string, number[]>(); for (let i = 0; i < p.count; i++) { const m = a.getY(i), c = INK.has(m) ? 0.06 : cell, k = (key[i] = `${Math.round(p.getX(i) / c)}|${Math.round(p.getY(i) / c)}|${Math.round(p.getZ(i) / c)}|${m}`), s = sum.get(k) ?? sum.set(k, [0, 0, 0, 0]).get(k)!; s[0] += n.getX(i); s[1] += n.getY(i); s[2] += n.getZ(i); s[3]++; }
  const side = (i: number) => { const v = [n.getX(i), n.getY(i), n.getZ(i)], q = v.map(Math.abs), j = q[0] >= q[1] && q[0] >= q[2] ? 0 : q[1] >= q[2] ? 1 : 2; return `${j}${v[j] > 0}`; };
  for (let i = 0; i < p.count; i++) { const q = sum.get(key[i])!, k = Math.hypot(q[0], q[1], q[2]) < q[3] * 0.85 ? key[i] + side(i) : key[i]; let c = id.get(k); if (c === undefined) { c = S.length; id.set(k, c); S.push([0, 0, 0, 0, 0, 0, 0, a.getY(i), 0, 0, 0]); } to[i] = c; const s = S[c]; s[0] += p.getX(i); s[1] += p.getY(i); s[2] += p.getZ(i); s[3] += n.getX(i); s[4] += n.getY(i); s[5] += n.getZ(i); s[6]++; s[8] += a.getX(i); s[9] += a4 ? a.getZ(i) : 128; s[10] += a4 ? a.getW(i) : 128; }
  const I: number[] = [], seen = new Set<string>(), x = g.index!; for (let i = 0; i < x.count; i += 3) { const u = to[x.getX(i)], v = to[x.getX(i + 1)], w = to[x.getX(i + 2)]; if (u === v || v === w || u === w) continue; const k = u < v && u < w ? `${u},${v},${w}` : v < w ? `${v},${w},${u}` : `${w},${u},${v}`; if (seen.has(k)) continue; seen.add(k); I.push(u, v, w); }
  const P = new Float32Array(S.length * 3), N = new Float32Array(S.length * 3), A = new Uint8Array(S.length * 4); S.forEach((s, i) => { const l = Math.hypot(s[3], s[4], s[5]) || 1; for (let k = 0; k < 3; k++) { P[i * 3 + k] = s[k] / s[6]; N[i * 3 + k] = s[3 + k] / l; } A[i * 4] = s[8] / s[6]; A[i * 4 + 1] = s[7]; A[i * 4 + 2] = Math.max(1, s[9] / s[6]); A[i * 4 + 3] = s[10] / s[6]; });
  const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(P, 3)); r.setAttribute('normal', new THREE.BufferAttribute(N, 3)); r.setAttribute('am', new THREE.BufferAttribute(A, 4)); r.setIndex(I); r.boundingSphere = g.boundingSphere; r.boundingBox = g.boundingBox;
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
  const P = new Float32Array(vc * 3), N = new Float32Array(vc * 3), A = new Uint8Array(vc * 4), Q = l.some((x) => x.g.getAttribute('tq')) ? new Float32Array(vc * 4) : null, I = new Uint32Array(ic), v = new THREE.Vector3(), nm = new THREE.Matrix3(); let o = 0, k = 0;
  for (const { g, m } of l) {
    const p = g.getAttribute('position'), n = g.getAttribute('normal'), a = g.getAttribute('am'), a4 = a.itemSize === 4, t = g.getAttribute('tq'); if (m) nm.getNormalMatrix(m);
    for (let i = 0; i < p.count; i++) {
      v.fromBufferAttribute(p, i); if (m) v.applyMatrix4(m); v.toArray(P, (o + i) * 3); v.fromBufferAttribute(n, i); if (m) v.applyMatrix3(nm).normalize(); v.toArray(N, (o + i) * 3);
      const k4 = (o + i) * 4; A[k4] = a.getX(i); A[k4 + 1] = a.getY(i); A[k4 + 2] = a4 ? a.getZ(i) : 128; A[k4 + 3] = a4 ? a.getW(i) : 128;
      if (Q) { if (t) { Q[k4] = t.getX(i); Q[k4 + 1] = t.getY(i); Q[k4 + 2] = t.getZ(i); } else { const j = (o + i) * 3; Q[k4] = P[j] * 1024; Q[k4 + 1] = P[j + 1] * 1024; Q[k4 + 2] = P[j + 2] * 1024; } }
    }
    if (g.index) for (let i = 0; i < g.index.count; i++) I[k++] = g.index.getX(i) + o; else for (let i = 0; i < p.count; i++) I[k++] = o + i;
    o += p.count;
  }
  const r = new THREE.BufferGeometry(); r.setAttribute('position', new THREE.BufferAttribute(P, 3)); r.setAttribute('normal', new THREE.BufferAttribute(N, 3)); r.setAttribute('am', new THREE.BufferAttribute(A, 4)); if (Q) r.setAttribute('tq', new THREE.BufferAttribute(Q, 4)); r.setIndex(new THREE.BufferAttribute(I, 1)); r.computeBoundingSphere(); r.computeBoundingBox(); return r;
}
