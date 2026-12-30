// Lässt 90 Münzen nacheinander fallen und schreibt ihre Ruhelage nach src/render/haufen.json. Aufruf: npx tsx tools/haufen.ts
// Eine Münze wird fest, sobald sie liegt. Darum trägt sich jeder Anfang der Liste selbst, egal wie viele Münzen das Bild zeigt.
import { writeFileSync } from 'node:fs';
import { Rng } from '../src/core/rng';
import { initPhysics, RAPIER } from '../src/sim/phys';

const N = 90, R = 0.153, H = 0.047;
(async () => {
  await initPhysics(); const w = new RAPIER.World({ x: 0, y: -9.81, z: 0 }), r = new Rng(41), out: number[][] = [];
  w.createCollider(RAPIER.ColliderDesc.cuboid(5, 0.5, 5).setTranslation(0, -0.5, 0).setFriction(0.8));
  for (let i = 0, tries = 0; i < N && tries < 4000; tries++) {
    const a = r.range(0, Math.PI * 2), far = i > 6 && i % 9 === 0, d = far ? r.range(0.62, 0.86) : 0.5 * Math.sqrt(r.next()) * Math.min(1, 0.8 + i / 60), t = r.range(0, Math.PI * 2), k = r.range(0.1, 0.75);
    const b = w.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(Math.cos(a) * d, 1, Math.sin(a) * d).setRotation({ x: Math.cos(t) * Math.sin(k / 2), y: 0, z: Math.sin(t) * Math.sin(k / 2), w: Math.cos(k / 2) }).setCcdEnabled(true).setAngularDamping(0.8));
    w.createCollider(RAPIER.ColliderDesc.cylinder(H, R).setFriction(0.55).setRestitution(0.05), b);
    for (let s = 0, calm = 0; s < 400 && calm < 20; s++) { w.step(); const v = b.linvel(), o = b.angvel(); calm = Math.hypot(v.x, v.y, v.z) < 0.03 && Math.hypot(o.x, o.y, o.z) < 0.15 ? calm + 1 : 0; }
    const p = b.translation(), q = b.rotation(); if (Math.hypot(p.x, p.z) > 0.92 || p.y > 0.4 || Math.abs(1 - 2 * (q.x * q.x + q.z * q.z)) < 0.5) { w.removeRigidBody(b); continue; } // weggerollt oder steht auf der Kante
    i++; b.setBodyType(RAPIER.RigidBodyType.Fixed, false); out.push([p.x, p.y, p.z, q.x, q.y, q.z, q.w].map((x) => Math.round(x * 1000) / 1000));
  }
  const far = Math.max(...out.map((o) => Math.hypot(o[0], o[2]))), top = Math.max(...out.map((o) => o[1])); console.log(`${N} Münzen, Halbmesser ${far.toFixed(2)} m, Höhe ${top.toFixed(2)} m`);
  writeFileSync('src/render/haufen.json', `[\n${out.map((o) => JSON.stringify(o)).join(',\n')}\n]\n`);
})();
