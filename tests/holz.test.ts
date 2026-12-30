import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { Rng } from '../src/core/rng';
import { aufwurf, brett, bund, mauer, stamm, stein } from '../src/render/holz';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
/** Rauminhalt aus den Dreiecken: positiv, wenn die Vorderseiten nach aussen zeigen. Ein umgestülptes Brett sieht aus wie ein Trog. */
export const inhalt = (g: THREE.BufferGeometry) => {
  const p = g.getAttribute('position'), I = g.index!, a = V(0, 0, 0), b = V(0, 0, 0), c = V(0, 0, 0); let v = 0;
  for (let i = 0; i < I.count; i += 3) { a.fromBufferAttribute(p, I.getX(i)); b.fromBufferAttribute(p, I.getX(i + 1)); c.fromBufferAttribute(p, I.getX(i + 2)); v += a.dot(b.cross(c)) / 6; }
  return v;
};
/** Anteil der Dreiecke, deren Umlaufsinn der Normale widerspricht */
const verkehrt = (g: THREE.BufferGeometry) => {
  const p = g.getAttribute('position'), n = g.getAttribute('normal'), I = g.index!, a = V(0, 0, 0), b = V(0, 0, 0), c = V(0, 0, 0), m = V(0, 0, 0); let k = 0;
  for (let i = 0; i < I.count; i += 3) { a.fromBufferAttribute(p, I.getX(i)); b.fromBufferAttribute(p, I.getX(i + 1)).sub(a); c.fromBufferAttribute(p, I.getX(i + 2)).sub(a); if (b.cross(c).dot(m.fromBufferAttribute(n, I.getX(i))) < -1e-9) k++; }
  return k / (I.count / 3);
};
describe('Bretter, Stämme und Steine', () => {
  const r = new Rng(3);
  it('ein Brett ist ein voller Körper, keine umgestülpte Hülle', () => {
    for (const o of [{}, { nagel: [-1, 1] }, { biss: [[0.5, 1, 0.16]] as [number, number, number][] }, { sag: 0.02, dreh: 0.05 }]) { const g = brett(0.4, 0.12, 3, 'plank', r, o); expect(inhalt(g)).toBeGreaterThan(0.4 * 0.12 * 3 * 0.85); expect(inhalt(g)).toBeLessThan(0.4 * 0.12 * 3 * 1.02); expect(verkehrt(g)).toBe(0); }
  });
  it('Stamm, Seilbund, Bruchstein und Trockenmauer zeigen nach aussen', () => {
    const st = stamm(V(0, 0, 0), V(0, 3, 0), 0.2, 0.2, 'trunk', r).g; expect(inhalt(st)).toBeGreaterThan(0.28); expect(verkehrt(st)).toBeLessThan(0.02);
    expect(inhalt(stamm(V(0, 0, 0), V(0, 3, 0), 0.2, 0.2, 'trunk', r, 9, true).g)).toBeGreaterThan(0.25);
    expect(inhalt(bund(V(0, 0, 0), V(0, 1, 0), 0.2, r).g)).toBeGreaterThan(0); expect(inhalt(stein(0.5, 0.4, 0.5, 'feldstein', r))).toBeGreaterThan(0.07);
    for (const t of mauer(3, 1, 1, 'feldstein', r, new THREE.Matrix4())) { expect(inhalt(t.g)).toBeGreaterThan(0); expect(verkehrt(t.g)).toBe(0); }
    expect(verkehrt(aufwurf(2, 1, 0.5, 'soil', r))).toBe(0);
  });
});
